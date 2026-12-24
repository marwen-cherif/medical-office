# Proposal

## Why

Chaque nouvelle version doit aujourd'hui être compilée sur le poste du développeur, transmise à la main, puis réinstallée au cabinet. Les correctifs arrivent tard et le cabinet reste sur d'anciennes versions. On veut le confort d'un client lourd moderne : l'application récupère elle-même la nouvelle version, et l'utilisateur l'installe en un clic.

Ce changement lève le Non-Goal « pas d'auto-update » posé par `2026-07-18-installation-worker-de-fond`.

## What Changes

- L'application cherche une nouvelle version au démarrage puis périodiquement, et la télécharge en arrière-plan sans gêner le travail.
- Une notification persistante annonce la version prête. Un clic installe la mise à jour et relance l'application. Rien ne s'installe sans ce clic tant que l'application fonctionne.
- L'installation est refusée tant qu'une génération, une impression ou un envoi est en cours.
- Si l'application ne parvient plus à démarrer, elle installe elle-même le correctif disponible.
- Une mise à jour dont la signature n'est pas valide est rejetée.
- Fusionner dans `main` une version de `apps/web/package.json` qui n'a pas encore de release déclenche sur GitHub Actions les tests, la compilation, la signature et la création d'une release **en brouillon**. La publication reste un geste manuel, après essai sur une copie de la base réelle ; c'est elle qui crée le tag.
- Seuls les secrets de **signature** sont injectés dans GitHub Actions. Aucun secret applicatif (Mailjet, WhatsApp, IA) n'entre dans l'installeur, qui est téléchargeable par tous.
- L'installeur n'affiche plus d'étape de confirmation du dossier lorsqu'il est lancé depuis l'application. Le lancement manuel est inchangé.

## Capabilities

### New Capabilities

- `publication-versions`: production d'une version distribuable à partir d'un tag (contrôles, compilation, signature, secrets, brouillon puis publication).

### Modified Capabilities

- `installation-mise-a-jour`: ajout de la mise à jour depuis l'application (recherche, téléchargement, notification, installation en un clic, blocage pendant une opération, réparation au démarrage, vérification de signature) ; la confirmation du dossier ne s'applique plus qu'au lancement manuel de l'installeur.

## Impact

- **Coquille Tauri** (`apps/web/src-tauri`) : dépendance `tauri-plugin-updater`, configuration de l'updater, logique de recherche, de téléchargement et d'installation dans `main.rs`.
- **Backend** (`apps/api/crm/server.py`) : `GET /api/health` indique si une opération longue est en cours. Aucun changement de schéma SQLite.
- **Frontend** (`apps/web/src`) : notification au niveau de `App`, types d'API régénérés. Aucune dépendance npm ajoutée.
- **CI** : nouveau `.github/workflows/release.yml`. Les scripts de `apps/api/package.json` n'utilisent plus le chemin Python propre au poste du développeur.
- **GitHub** : deux secrets de signature à créer dans le dépôt.
- **Déploiement** : une dernière installation manuelle au cabinet, car les versions actuelles n'ont pas l'updater.
- **Réseau** : le poste contacte GitHub pour chercher les versions. Aucune donnée du cabinet n'est transmise.
