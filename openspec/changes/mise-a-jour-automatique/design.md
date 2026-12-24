# Design

## Context

Voir `proposal.md` pour la motivation. L'état actuel qui contraint l'approche :

- L'application est une coquille Tauri 2.11 (`apps/web/src-tauri/src/main.rs`) qui lance un sidecar Python. **La fenêtre n'est créée qu'après le handshake du sidecar.** Si Python plante au démarrage, il n'y a pas d'interface.
- L'installeur NSIS personnalisé est en `currentUser` et gère déjà `/P` (passif), `/UPDATE` et `/R` (relance). Il arrête `crm-tray`, `crm-server` et l'application avant la copie, et relit `InstallPath`.
- `_init_db()` sauvegarde la base avant de la migrer. Une base migrée est refusée par une version plus ancienne (`SchemaTooNewError`).
- `pnpm build` se termine par `scripts/sign-installer.js`, qui signe l'installeur avec un certificat auto-signé local.
- Le dépôt est public. Les releases 1.3 et 1.4.2 n'ont aucun fichier joint, et il n'existe aucun workflow.

## Goals / Non-Goals

**Goals:**

- Réutiliser l'installeur existant sans le modifier.
- N'ajouter qu'une dépendance (le plugin officiel) et aucun serveur.
- Garder la compilation locale telle qu'elle est.

**Non-Goals:**

- Canal bêta, déploiement progressif, mises à jour différentielles.
- Retour automatique à une version antérieure.
- Certificat Windows payant. Le premier téléchargement manuel affichera toujours l'avertissement SmartScreen.
- Réglage pour désactiver les mises à jour, ou bouton de recherche manuelle.
- Récupération d'une version dont l'interface React est cassée alors que Python démarre (voir Risks).

## Decisions

### D1. `tauri-plugin-updater` et GitHub Releases

L'endpoint est `https://github.com/marwen-cherif/medical-office/releases/latest/download/latest.json`. `releases/latest` ignore les brouillons et les pre-releases, ce qui fournit la validation avant diffusion sans code.

*Alternatives écartées* : un serveur de versions (à héberger et à maintenir) ; un updater écrit en Python (il faudrait refaire la signature et le remplacement des exécutables).

### D2. Recherche, téléchargement et installation côté Rust

Une tâche Rust démarre avec l'application, indépendamment du sidecar. Elle cherche une version, la télécharge et garde le résultat en mémoire (environ 130 Mo), puis recommence toutes les 6 heures tant que rien n'est prêt. L'interface n'a besoin que de deux commandes :

- `pending_update`, interrogée au montage puis toutes les 5 minutes. Un événement en plus serait redondant : le téléchargement peut finir avant l'ouverture de la fenêtre, donc l'interrogation est nécessaire de toute façon ;
- `install_update`.

`withGlobalTauri` est déjà actif : le frontend passe par `window.__TAURI__`, sans dépendance npm. Son absence (navigateur, accès mobile) désactive la fonction. La tâche ne tourne pas en développement.

*Alternative écartée* : l'API JavaScript du plugin. Elle ne s'exécute que si l'interface s'ouvre, donc pas quand on a le plus besoin d'un correctif.

### D3. Réparation au démarrage

Aujourd'hui, un sidecar terminé sans handshake mène à `handle.exit(1)`. Avant cette sortie, la coquille termine la recherche et le téléchargement, puis installe la version trouvée. Le même chemin couvre un sidecar impossible à lancer. L'attente est bornée : 15 secondes pour la recherche, 30 minutes pour le téléchargement (les mêmes limites qu'en arrière-plan).

Il n'y a pas de clic dans ce cas : aucune fenêtre n'existe et aucun travail ne peut être perdu. Il n'y a pas de boucle possible, puisqu'une version n'est installée que si elle est strictement supérieure.

### D4. Ne pas arrêter le sidecar avant l'installeur

Sous Windows, le plugin lance l'installeur puis appelle `std::process::exit(0)` : le gestionnaire `RunEvent::Exit` n'est pas exécuté. On n'ajoute pourtant pas d'arrêt dans `on_before_exit`. Ce hook s'exécute **avant** le lancement de l'installeur : si l'antivirus bloque celui-ci, l'application resterait ouverte sans backend. Le hook par défaut du plugin masque en plus la fenêtre ; il est remplacé par un hook vide, pour la même raison. L'arrêt est déjà assuré deux fois, par le `taskkill` de l'installeur et par la surveillance du processus parent dans `crm/server.py`.

### D5. `busy` calculé dans l'exécuteur, pas dans `JobManager`

`GET /api/health` reçoit un champ `busy: bool`. L'interface l'interroge au moment du clic.

`submit_job` conserve les opérations soumises jusqu'à leur fin réelle (`STATE.active_jobs`). On ne peut pas le déduire des files de `JobManager` : `stream()` supprime la file dès que l'écran se déconnecte, alors que Word travaille encore.

### D6. Notification `sonner` persistante

On réutilise le motif déjà présent dans `App.tsx` pour les rappels : un toast sans expiration, avec une action et « Plus tard ». Aucun composant nouveau. Le clic sur l'action ne ferme pas la notification si l'opération est refusée. Elle s'affiche en bas au centre : persistante, elle couvrirait sinon « Nouveau patient » (en haut à droite) ou le menu flottant (en bas à droite).

### D7. Artefacts de mise à jour activés seulement en CI

La clé **publique** et l'endpoint sont commités dans `tauri.conf.json`. `createUpdaterArtifacts` est dans `tauri.release.conf.json`, passé par `--config` dans le workflow uniquement. Tant que la clé publique est vide, le workflow s'arrête dès le premier contrôle et l'application rejette toute mise à jour. La compilation locale ne demande donc pas la clé privée.

Le workflow n'appelle pas `sign-installer.js`. Ce script modifie l'installeur après la signature de Tauri, ce qui ferait rejeter toutes les mises à jour, et son certificat auto-signé n'est reconnu que sur le poste du développeur. Le script reste en place pour les compilations locales.

*Alternative écartée* : `bundle.windows.signCommand`. Ce sera le bon emplacement si un vrai certificat est acheté ; avec un certificat auto-signé, il n'apporte rien.

### D8. Secrets : signature oui, application non

| Valeur | Emplacement |
|---|---|
| `TAURI_SIGNING_PRIVATE_KEY`, `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` | Secrets GitHub Actions, plus une copie hors ligne chez l'éditeur |
| Clé publique | `tauri.conf.json` |
| `VITE_DEVISE=TND` | En clair dans le workflow (ce n'est pas un secret) |
| Clés Mailjet, WhatsApp, IA | `config.ini` de chaque poste, **jamais en CI** |

Injecter les clés applicatives dans l'installeur les rendrait publiques, car il est téléchargeable par tous. Ce serait en plus sans effet sur le cabinet : son `config.ini` n'est jamais écrasé. Un test vérifie que `config.default.ini` a ses champs de secret vides.

### D9. Workflow sur `main`, avec `tauri-action`

`release.yml` se déclenche à chaque push sur `main`. Un premier job compare la version de `apps/web/package.json` aux releases existantes : déjà publiée, il s'arrête sans erreur ; encore en brouillon, il échoue plutôt que de remplacer un brouillon peut-être déjà essayé ; absente, il lance la production. Celle-ci tourne sur un runner Windows, avec `contents: write` pour seule permission. Word n'est pas nécessaire à la compilation. Points qui casseraient silencieusement la version :

- **`generate-build-info.js` avant les sidecars** : il n'est appelé que par `pnpm build`, que la CI ne lance pas. Sans lui, la version commitée (`1.4.4-60`) serait publiée telle quelle.
- **Historique complet** (`fetch-depth: 0`) : ce script tire le suffixe `-N` du nombre de commits.
- **`VITE_DEVISE`** : la valeur vient aujourd'hui d'un `.env` ignoré par Git. Sans elle, le repli est l'euro à deux décimales.
- **Chemin Python** : les scripts de `apps/api/package.json` pointent vers le profil Windows du développeur. Ils passent à `python`, avec la version 3.14 fixée en CI. Turbo filtre l'environnement : `LOCALAPPDATA` est ajouté à `globalPassThroughEnv`, sans quoi le lanceur Python de Windows ne retrouve pas l'installation existante et en télécharge une autre dans `apps/api`.
- **`tauriScript: pnpm tauri`** : `apps/web` contient aussi un `package-lock.json`, qui peut faire choisir npm.

`tauri-action` produit `latest.json`, la signature et le brouillon. Les actions tierces sont épinglées par SHA, car elles ont accès à la clé.

Le tag est `v` suivi de la version de `apps/web/package.json` (`v1.4.6`), et non plus la forme `v1.4.4.60`. GitHub le crée à la publication du brouillon, sur le commit compilé.

`latest.json` désigne l'installeur par son identifiant GitHub, et non par son nom : l'espace de « Cabinet CRM » est sans effet. Si la signature manque, l'action se contente d'un avertissement ; le workflow vérifie donc au début que le secret existe, et à la fin que le brouillon contient `latest.json`.

*Alternatives écartées* : un script maison avec `gh release create`, qui devrait générer lui-même `latest.json` ; un déclenchement par un tag poussé à la main, étape facile à oublier et ambiguë, car les branches du dépôt portent le même nom que les tags.

## Risks / Trade-offs

- [Clé privée perdue] → plus aucune mise à jour possible sur les postes installés. Copie hors ligne obligatoire ; en dernier recours, réinstallation manuelle avec une nouvelle clé.
- [Compte GitHub compromis] → un attaquant pourrait publier une version signée via le workflow. Double authentification sur les comptes ayant accès en écriture.
- [Version défectueuse publiée] → la base est peut-être déjà migrée, donc on ne revient pas en arrière. Essai obligatoire du brouillon sur une copie de la base réelle ; en cas d'incident, cocher « pre-release » pour stopper la diffusion, puis publier un correctif.
- [Interface React cassée, Python fonctionnel] → aucune notification ne s'affiche et la réparation D3 ne se déclenche pas. Installation manuelle du correctif.
- [Dépendances Python non figées (`>=`)] → la CI peut embarquer des versions différentes de celles du poste. Les tests et l'essai du brouillon servent de filet.
- [`busy` ne couvre que `submit_job`] → un import Excel synchrone n'est pas détecté. Accepté : c'est le même utilisateur qui clique.
- [Deux fenêtres ouvertes] → `busy` ne concerne que la fenêtre où l'on clique, alors que l'installeur arrête toutes les instances. Accepté : usage rare.
- [Réparation D3 alors qu'une autre fenêtre fonctionne] → un échec de démarrage peut venir d'une base verrouillée par une première instance ; l'installeur arrêterait celle-ci sans contrôle de `busy`. Accepté : il faut en plus qu'une version soit disponible à ce moment-là.
- [Installeur lancé puis bloqué] → l'application est déjà fermée. Elle reste installée dans son ancienne version si la copie n'a pas commencé ; il suffit de la rouvrir.
- [Saisie non enregistrée] → perdue au redémarrage. Le texte de la notification demande d'enregistrer avant.
- [Réparation sans indicateur de progression] → après le message d'erreur, rien n'est visible pendant le téléchargement. Accepté pour un cas rare.

## Migration Plan

1. Commiter et fusionner le travail en cours : la CI compile ce qui est poussé, pas le dossier local.
2. L'éditeur génère la paire de clés, la sauvegarde et crée les secrets GitHub.
3. Publier une version N, l'installer sur un poste d'essai, puis publier N+1 et vérifier la mise à jour en un clic. Le cabinet n'est pas concerné, car sa version actuelle n'a pas l'updater.
4. Installer manuellement la version validée au cabinet, une dernière fois.

**Retour arrière** : cocher « pre-release » sur la release fautive, puis publier un correctif de numéro supérieur. La copie d'avant migration reste dans `backups/pre-migration/`.
