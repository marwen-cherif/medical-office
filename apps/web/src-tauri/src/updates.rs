//! Mise à jour de l'application (cf. openspec `mise-a-jour-automatique`).
//!
//! Tout se passe côté Rust : si le sidecar ne démarre plus, aucune fenêtre ne
//! s'ouvre et l'interface ne pourrait pas récupérer le correctif.

use std::io::Write;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use tauri::async_runtime::{self, Mutex};
use tauri::{AppHandle, Manager};
use tauri_plugin_updater::{Update, UpdaterExt};

const CHECK_INTERVAL: Duration = Duration::from_secs(6 * 60 * 60);
const CHECK_TIMEOUT: Duration = Duration::from_secs(15);
const DOWNLOAD_TIMEOUT: Duration = Duration::from_secs(30 * 60);

/// Mise à jour téléchargée, signature vérifiée. Le verrou est tenu pendant le
/// téléchargement : la réparation et la recherche périodique n'en font qu'un.
#[derive(Default)]
pub struct PendingUpdate(Mutex<Option<(Update, Vec<u8>)>>);

/// Recherche au démarrage puis toutes les 6 heures, jusqu'à ce qu'une version soit prête.
pub fn start_background_check(app: AppHandle) {
    if tauri::is_dev() {
        return;
    }
    std::thread::spawn(move || loop {
        if async_runtime::block_on(fetch_update(&app)).is_some() {
            return;
        }
        std::thread::sleep(CHECK_INTERVAL);
    });
}

/// Le sidecar n'a pas démarré : installe le correctif s'il existe, sinon quitte.
/// Pas de boucle possible, seule une version strictement supérieure est installée.
pub async fn repair_or_exit(app: AppHandle) {
    if !tauri::is_dev() && fetch_update(&app).await.is_some() {
        let _ = install_update(app.clone()).await;
    }
    app.exit(1);
}

/// Version prête à installer, ou `None`.
#[tauri::command]
pub async fn pending_update(app: AppHandle) -> Option<String> {
    let state = app.state::<PendingUpdate>();
    let pending = state.0.lock().await;
    pending.as_ref().map(|(update, _)| update.version.clone())
}

/// Lance l'installeur et termine l'application. Ne rend la main qu'en cas d'échec.
#[tauri::command]
pub async fn install_update(app: AppHandle) -> Result<(), String> {
    let state = app.state::<PendingUpdate>();
    let pending = state.0.lock().await;
    let (update, bytes) = pending.as_ref().ok_or("Aucune mise à jour prête.")?;
    update.install(bytes).map_err(|error| {
        log(&format!("installation impossible : {error}"));
        error.to_string()
    })
}

/// Télécharge la dernière version si elle est plus récente. Un échec est journalisé
/// et traité comme « rien de disponible » : il ne doit jamais gêner l'utilisateur.
async fn fetch_update(app: &AppHandle) -> Option<String> {
    let state = app.state::<PendingUpdate>();
    let mut pending = state.0.lock().await;
    if pending.is_none() {
        match download_latest(app).await {
            Ok(downloaded) => *pending = downloaded,
            Err(error) => log(&format!("recherche ou téléchargement impossible : {error}")),
        }
    }
    pending.as_ref().map(|(update, _)| update.version.clone())
}

async fn download_latest(
    app: &AppHandle,
) -> tauri_plugin_updater::Result<Option<(Update, Vec<u8>)>> {
    let updater = app
        .updater_builder()
        .timeout(CHECK_TIMEOUT)
        // Par défaut, le plugin masque la fenêtre avant de lancer l'installeur : si
        // Windows le refuse, l'application resterait ouverte mais invisible.
        .on_before_exit(|| {})
        .build()?;
    let Some(mut update) = updater.check().await? else {
        return Ok(None);
    };
    update.timeout = Some(DOWNLOAD_TIMEOUT);
    let bytes = update.download(|_, _| {}, || {}).await?;
    log(&format!("version {} prête à installer", update.version));
    Ok(Some((update, bytes)))
}

/// Ajoute une ligne à `data/logs/updater.log`, à côté des journaux du backend.
/// shortcut: horodatage Unix brut et pas de rotation (quelques lignes par jour).
fn log(message: &str) {
    let write = || -> std::io::Result<()> {
        let exe = std::env::current_exe()?;
        let dir = exe.with_file_name("data").join("logs");
        std::fs::create_dir_all(&dir)?;
        let now = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
        std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(dir.join("updater.log"))
            .and_then(|mut file| writeln!(file, "{} {message}", now.as_secs()))
    };
    let _ = write();
}
