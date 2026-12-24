// Empêche une console Windows de s'ouvrir en build release.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod updates;

use std::sync::Mutex;

use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

const HANDSHAKE_PREFIX: &str = "CRM_SERVER_READY ";

/// Conserve le process du sidecar pour l'arrêter à la fermeture de l'app.
struct SidecarChild(Mutex<Option<CommandChild>>);

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_updater::Builder::new().build())
        .manage(SidecarChild(Mutex::new(None)))
        .manage(updates::PendingUpdate::default())
        .invoke_handler(tauri::generate_handler![
            updates::pending_update,
            updates::install_update
        ])
        .setup(|app| {
            let handle = app.handle().clone();

            // Un second lancement s'arrête ici, avant le sidecar, et ramène la fenêtre
            // ouverte : deux backends se partageraient `cabinet.db`. Ignoré en dev, sinon
            // l'application installée empêcherait `tauri dev` de démarrer.
            if !tauri::is_dev() {
                handle.plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
                    // Absente tant que le sidecar démarre : elle va s'ouvrir d'elle-même.
                    if let Some(window) = app.get_webview_window("main") {
                        let _ = window.unminimize();
                        let _ = window.set_focus();
                    }
                }))?;
            }

            updates::start_background_check(handle.clone());

            // Démarre le sidecar Python sur un port éphémère ; on lit son stdout
            // pour récupérer le handshake (port effectif + jeton de session).
            // `CRM_PARENT_PID` = notre PID : le sidecar surveille ce process et se
            // termine si l'app meurt (même brutalement), évitant les sidecars
            // orphelins qui se disputent le `cabinet.db` (cf. crm/server.py).
            let spawned = handle.shell().sidecar("crm-server").and_then(|sidecar| {
                sidecar
                    .args(["--port", "0"])
                    .env("CRM_PARENT_PID", std::process::id().to_string())
                    .spawn()
            });
            let Ok((mut rx, child)) = spawned else {
                // Binaire absent ou bloqué (antivirus) : même remède qu'un crash.
                tauri::async_runtime::spawn(updates::repair_or_exit(handle));
                return Ok(());
            };

            // Mémorise l'enfant pour pouvoir le tuer à la sortie.
            app.state::<SidecarChild>().0.lock().unwrap().replace(child);

            tauri::async_runtime::spawn(async move {
                while let Some(event) = rx.recv().await {
                    if let CommandEvent::Stdout(bytes) = event {
                        let line = String::from_utf8_lossy(&bytes);
                        if let Some(json) = line.trim().strip_prefix(HANDSHAKE_PREFIX) {
                            // Injecte { host, port, token } AVANT le chargement de la
                            // page : `window.__CRM_BACKEND__` est lu par src/lib/bridge.ts.
                            let init = format!("window.__CRM_BACKEND__ = {};", json.trim());
                            let title = if let Ok(parsed) = serde_json::from_str::<serde_json::Value>(json.trim()) {
                                if let Some(v) = parsed.get("version").and_then(|v| v.as_str()) {
                                    format!("Cabinet CRM v{}", v)
                                } else {
                                    "Cabinet CRM".to_string()
                                }
                            } else {
                                "Cabinet CRM".to_string()
                            };

                            WebviewWindowBuilder::new(
                                &handle,
                                "main",
                                WebviewUrl::App("index.html".into()),
                            )
                            .title(title)
                            .inner_size(1280.0, 840.0)
                            .min_inner_size(960.0, 640.0)
                            .initialization_script(&init)
                            .build()
                            .expect("échec de création de la fenêtre");
                            return;
                        }
                    }
                }
                // Sidecar terminé sans handshake : aucune fenêtre ne s'ouvrira. On installe
                // un éventuel correctif, sinon on quitte au lieu de laisser un process
                // invisible (le sidecar a affiché l'erreur).
                updates::repair_or_exit(handle).await;
            });

            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("erreur au démarrage de l'application Tauri")
        .run(|app_handle, event| {
            // Arrêt propre du sidecar quand l'application se ferme.
            if let RunEvent::Exit = event {
                if let Some(child) = app_handle.state::<SidecarChild>().0.lock().unwrap().take() {
                    let _ = child.kill();
                }
            }
        });
}
