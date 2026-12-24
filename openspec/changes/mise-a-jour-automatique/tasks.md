# Tasks

## 1. Compilation reproductible hors du poste du développeur

- [x] 1.1 Remplacer le chemin Python codé en dur par `python` dans les scripts de `apps/api/package.json` ; vérifier que `pnpm test` et `pnpm build` passent toujours en local
- [x] 1.2 Ajouter dans `apps/api/crm/tests/test_config.py` un test qui échoue si un champ de clé, de secret ou de jeton de `config.default.ini` est renseigné ; vérifier qu'il échoue avec une valeur factice puis passe une fois celle-ci retirée

## 2. État « occupé » du backend

- [x] 2.1 Ajouter `busy: bool` à `HealthOut`, alimenté par les opérations soumises à `submit_job` et non terminées (design D5) ; vérifier par des tests pytest : inactif, opération en cours, opération en erreur, client SSE déconnecté avant la fin
- [x] 2.2 Ajouter `busy` à `apps/web/openapi.json` et `schema.d.ts` (à la main : les deux fichiers ont déjà divergé du backend, et une régénération complète casse le typage de `PrestataireFormDialog`) ; vérifier que `pnpm --filter cabinet-crm-ui typecheck` passe

## 3. Clés de signature (action de l'éditeur)

- [ ] 3.1 Générer la paire de clés avec `tauri signer generate`, hors du dépôt et protégée par un mot de passe, en garder une copie hors ligne et copier la clé publique dans `tauri.conf.json` ; vérifier que `git status` ne montre aucun fichier de clé
- [x] 3.2 Créer les secrets `TAURI_SIGNING_PRIVATE_KEY` et `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` dans le dépôt GitHub ; vérifier leur présence avec `gh secret list`

## 4. Mise à jour dans la coquille Tauri

- [x] 4.1 Ajouter `tauri-plugin-updater` à `Cargo.toml`, l'enregistrer dans `main.rs`, et renseigner l'endpoint dans `tauri.conf.json` (la clé publique vient de la tâche 3.1) ; vérifier que `pnpm build` réussit en local sans clé privée
- [x] 4.2 Écrire la tâche de recherche et de téléchargement (au démarrage puis toutes les 6 heures, inactive en développement, erreurs journalisées sans message) et la commande `pending_update` ; vérifier que l'application s'ouvre normalement hors ligne et quand `latest.json` est absent
- [ ] 4.3 Écrire la commande `install_update`, qui rend une erreur si l'installeur ne se lance pas (design D4) ; vérifier que l'application et son backend restent utilisables dans ce cas — *code écrit ; vérification impossible sans version signée*
- [x] 4.4 Brancher la réparation avant `handle.exit(1)` et sur l'échec de lancement du sidecar, avec les délais du design D3 ; vérifier avec un sidecar volontairement défectueux que l'application se ferme sans boucle quand aucune version n'est disponible

## 5. Notification dans l'interface

- [x] 5.1 Afficher la notification persistante (`pending_update` au montage, puis toutes les 5 minutes), avec « Redémarrer pour mettre à jour », « Plus tard » et le rappel d'enregistrer sa saisie ; vérifier par des tests vitest : version prête, report, absence de `window.__TAURI__`
- [x] 5.2 Interroger `/api/health` au clic et refuser l'installation si `busy` ; afficher aussi l'échec de `install_update` ; vérifier par des tests vitest que la commande n'est pas appelée quand `busy` est vrai et que la notification reste affichée

## 6. Production des versions sur GitHub Actions

- [ ] 6.1 Créer `.github/workflows/release.yml` (push sur `main`, runner Windows, `contents: write`, `fetch-depth: 0`, Python 3.14, actions épinglées par SHA) avec le contrôle de la version de `apps/web/package.json` contre les releases existantes et de la présence des clés, puis les tests pytest et vitest ; vérifier qu'une version déjà publiée ne produit rien et qu'un brouillon existant n'est pas modifié — *workflow écrit et contrôles simulés en local ; reste à vérifier sur GitHub*
- [ ] 6.2 Ajouter, dans cet ordre, `node scripts/generate-build-info.js`, la compilation des sidecars et l'étape `tauri-action` (`releaseDraft`, `projectPath: apps/web`, `tauriScript: pnpm tauri`, `--config src-tauri/tauri.release.conf.json`, `VITE_DEVISE=TND`) ; vérifier que le brouillon contient l'installeur, sa signature et `latest.json` — *workflow écrit ; reste à vérifier sur GitHub*
- [ ] 6.3 Contrôler le brouillon produit : `latest.json` désigne bien l'installeur joint, la version porte le bon nombre de commits, les montants sont en dinars à trois décimales
- [ ] 6.4 Documenter la publication dans `README.md` et `CLAUDE.md` (changer la version, fusionner dans `main`, essayer le brouillon sur une copie de la base réelle, publier, retirer une version, sauvegarde de la clé, aucun secret applicatif en CI) ; vérifier en suivant la procédure pour la version de la tâche 7.1 — *documentation écrite ; reste à suivre pour de vrai*

## 7. Validation de bout en bout (Windows et Word requis)

- [ ] 7.1 Sur un poste d'essai avec une copie de la base réelle, installer une version N publiée puis publier N+1 ; vérifier la notification, l'installation en un clic sans UAC, la relance, le numéro affiché, le retour du service de fond et l'intégrité de `data/`, `output/`, `templates/` et `config.ini`
- [ ] 7.2 Vérifier sur ce poste le refus pendant une génération Word, y compris après avoir quitté l'écran
- [ ] 7.3 Vérifier la réparation : installer une version dont le sidecar échoue au démarrage alors qu'une version supérieure est publiée, et constater l'installation puis la relance
- [ ] 7.4 Vérifier le rejet d'un installeur dont le contenu ne correspond pas à la signature de `latest.json`
- [ ] 7.5 Installer manuellement la version validée au cabinet après sauvegarde de `data/` ; vérifier que patients, documents et paiements s'affichent
