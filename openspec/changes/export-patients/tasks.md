# Tasks

## 1. Définition des impayés

- [x] 1.1 Dans `crm/repo.py`, faire porter le filtre `impayes` sur `_creances_union` (notes et actes). Vérifier par des tests : patient avec acte seul, avec note seule, à jour, et acte à montant nul.
- [x] 1.2 Vérifier par un test que le compteur `nb_patients_impayes` du tableau de bord compte un patient qui ne doit qu'un acte.
- [x] 1.3 Ajouter `unpaid_by_patient(conn)` dans `crm/repo.py`. Vérifier par un test le cas 100 + (80 − 50) = 130, et que la somme de tous les patients est égale à `total_creances(conn)`.

## 2. Export côté backend

- [x] 2.1 Créer `crm/export_patients.py` (colonnes et types décrits dans design.md). Vérifier par un test qui relit le classeur : en-têtes, montant numérique, 0 pour un patient à jour, cellules vides, absence des notes de la fiche.
- [x] 2.2 Nettoyer les textes. Vérifier par un test qu'un nom commençant par « = » reste du texte et qu'un caractère de contrôle ne bloque pas l'export.
- [x] 2.3 Ajouter `POST /api/patients/export` dans `crm/routers/patients.py`. Vérifier par des tests d'API, avec `os.startfile` neutralisé et `app_dir` redirigé vers un dossier temporaire : plus de 20 patients (plusieurs pages), recherche et filtre combinés, nombre de lignes égal au `total` de `GET /api/patients`, dossier non inscriptible → erreur `XLSX_FAILED` avec message.

## 3. Écran Patients

- [x] 3.1 Ajouter la nouvelle route à `openapi.json` et à `schema.d.ts` à partir du contrat généré (voir design.md, décision 7), et ajouter le type d'export dans `api/types.ts`. Vérifier que le diff de `schema.d.ts` ne contient que la nouvelle route et que `pnpm typecheck` passe.
- [x] 3.2 Ajouter `useExportPatients` dans `hooks/patients.ts` et le bouton « Exporter » à côté du filtre dans `screens/Patients.tsx`, désactivé pendant l'export et quand la liste est vide, avec un message indiquant le nombre de patients et le chemin du fichier. Vérifier par `pnpm lint` et `pnpm typecheck`.

## 4. Vérification d'ensemble

- [x] 4.1 Lancer l'application sur une base fictive : filtrer « Avec impayés », exporter, ouvrir le fichier dans Excel et comparer les lignes et les montants avec l'écran et les fiches.
- [x] 4.2 Sur une copie d'une sauvegarde réelle migrée depuis la version 16 (1.4.3), vérifier par des comptages seulement que la liste filtrée contient tous les patients qui doivent de l'argent et que le total exporté est égal à celui de Finances. Supprimer la copie ensuite.
- [x] 4.3 Lancer toute la suite de tests backend et frontend et vérifier qu'elle passe.
