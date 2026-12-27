# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Windows desktop and web tool for a medical practice that turns a
list of patients into per-patient billing notes ("notes d'honoraires") rendered from a
Word template (output JPG or PDF), then emails each one via **Mailjet** and tracks
delivery/open status.

The app is a monorepo containing a **React (Vite + TS + Tailwind CSS v4) frontend** packaged in a **Tauri** desktop wrapper, communicating with a **FastAPI** backend sidecar. It sits on top of a **shared generation/mail engine** (`apps/api/src/`) that drives Word and Mailjet.

> A historical CLI front-end (batch tool driven by an Excel workbook) used to live
> alongside the CRM. It has been removed; only the CRM and its shared engine remain.

Most user-facing text, comments, and identifiers are in French. Match that when editing.

## Platform constraints (important)

- **Windows only.** Document generation drives **Microsoft Word via COM**
  (`win32com.client.DispatchEx("Word.Application")` in `src/doc_filler.py`). Word must be
  installed. Generation cannot run on Linux/macOS or in CI.
- Python is needed only for dev and for building the `.exe`s, not on the end-user's
  machine once built.

## Commands

Run from the project root. No test suite exists.

```powershell
python -m pip install -r requirements.txt   # install deps

# Run in dev (no build)
python crm_app.py         # CRM desktop window (Flet)
python crm_web.py         # CRM in browser (set CRM_WEB=1 internally)
python -m crm.reset       # wipe the SQLite DB + generated notes (asks confirmation)
python -m crm.import_actes actes.xlsx          # bulk-load the actes catalogue from Excel
python -m crm.import_actes --modele m.xlsx     # write a sample Excel to fill in

# Build Windows executables (PyInstaller, Windows + Word required)
.\build-crm.bat           # -> dist\Cabinet-CRM.exe + dist\Cabinet-CRM-Web.exe
```

Double-clickable `.bat` wrappers exist for non-technical use: `run-crm.bat` /
`run-crm-web.bat` (install deps + launch), `reset.bat` (confirmed wipe) and
`import-actes.bat` (load the actes catalogue from Excel). `reset.bat`
prefers the built `Cabinet-CRM.exe --reset --yes` if present, else falls back to
`python -m crm.reset --yes`. The frozen exe accepts `--reset` (optionally with `--yes`)
as an entry-point flag handled in `crm_app.py` before the GUI starts; `crm.reset` itself
takes `--yes` to skip the `SUPPRIMER` confirmation. `import-actes.bat` works the same way
(menu: generate a blank template / import; drag-and-drop an `.xlsx` onto it to import
directly): it prefers `Cabinet-CRM.exe --import-actes …` if present, else
`python -m crm.import_actes …` (both forwarded to `crm.import_actes`, whose `--import-actes`
entry-point flag is also handled in `crm_app.py`).

CRM web env vars (`crm_web.py`, `crm/app.py`): `CRM_PORT` (default 8550),
`CRM_HOST=0.0.0.0` to expose on the LAN.

## Configuration

`config.ini` (loaded by `src/config.py`, copied next to the `.exe` at build time) holds
Mailjet credentials, the sender address, output format (`jpg`/`pdf`), and the Mailjet
**transactional template id** used for email bodies. Paths in it resolve relative to the
app dir — which is the exe's folder when frozen (`sys.frozen`), else the project root
(see `_app_dir()` in `src/config.py` and `app_dir()` in `crm/db.py`).

**Dossier des documents** (Paramétrage › Fonctionnalités, clé `meta` `documents_dir`) :
`output/`, `templates/` et `exports/` peuvent vivre ailleurs, ex. sur Google Drive. Passer par
`documents_dir()` (`crm/db.py`) pour ces trois dossiers, par `app_dir()` pour tout le reste
(base, sauvegardes, `config.ini`). La dernière sauvegarde y est aussi copiée, dans `sauvegardes/`
(`backup.copy_latest_to_documents_dir`, best-effort). Dossier choisi mais absent ⇒ `DocumentsDirError` : ne jamais
le recréer ni se replier sur le dossier de l'application.

> Note: `config.ini` holds live Mailjet API keys and is **git-ignored** (never committed —
> verified absent from history). Treat the keys as secrets — don't echo them, and flag if
> asked to share/commit them or to remove `config.ini` from `.gitignore`.

## Architecture

### Shared generation/mail engine (`src/`)

`src/` is the library the CRM builds on. It is intentionally kept independent of the UI:

- `src/doc_filler.py` — `WordSession` plus the tag-filling logic. Fills `<TAG>`
  placeholders in the `.docx` (handling tags split across Word runs, headers/footers, and
  text boxes), and exports a PDF via Word. Also exposes `extract_placeholders` and
  `format_montant` (French amount formatting: space thousands, comma decimal).
- `src/pdf_to_jpg.py` — PyMuPDF/`fitz`; rasterizes page 1 of the PDF to JPG when the
  output format is JPG.
- `src/mailer.py` — `MailjetClient` (Send API v3.1 with the note attached) plus status
  polling: each `MessageID` is polled for status (`opened`/`clicked`/`bounce`/…),
  skipping statuses already considered final (`MAILJET_FINAL_STATUSES`).
- `src/config.py` — loads `config.ini` into `Config` / `Mail` / `Mailjet`.
- `src/ui.py` — a small ANSI-colored terminal UI layer (banners, sections, colored log
  formatter), used by `crm/reset.py`. Keep its French, low-key styling when touching it.

### CRM state: SQLite (`crm/`)

The CRM keeps its state in **`data/cabinet.db`** and reuses the `src/` engine
(`src.doc_filler`, `src.mailer`, `src.pdf_to_jpg`, `src.config`):
- `crm/db.py` — connection, schema, and lightweight forward migrations. Each
  `_migrate()` step is idempotent, guarded by an existence check (`_column_exists`), so it
  is safe to re-run on any prior version. `SCHEMA_VERSION` is stored in `meta` and enforced
  on open: `connect()` refuses a DB newer than the app (anti-downgrade, raises
  `SchemaTooNewError`) and writes a labeled pre-migration snapshot when upgrading. Bump
  `SCHEMA_VERSION` and add a migration step when changing the schema.
- `crm/repo.py` — dataclasses + CRUD (patients, documents, paiements, template fields,
  catégories). Patients get a stable `id`; `slugify` + name matching detects likely
  duplicates so the user can reuse an existing record (homonym handling is user-confirmed).
- `crm/generator.py` — bridge to the `src/` engine: builds the replacement tags for a
  patient/template, renders a document, writes to `output/` (dans le sous-dossier de
  catégorie du modèle si présent, `output/<patient>/<slug(categorie)>/`, sinon à la racine
  du dossier patient), records the `documents` row, and sends email.
- `crm/templates.py` — manages the `templates/` folder (one `.docx` per document type),
  opening them in Word for editing. Template `<TAG>`s are auto-detected via
  `src.doc_filler.extract_placeholders`; tags in `AUTO_PATIENT_TAGS` (NOM, PRENOM, EMAIL,
  TELEPHONE, ADRESSE, DATE_NAISSANCE) are filled from the patient, the rest are prompted.
  `rename_template` ne déplace que le fichier ; l'appelant reporte la catégorie via
  `repo.rename_template_meta` (sinon elle serait orphelinée).
- **Catégories de modèles (v8)** — la catégorie est un **attribut de modèle porté par
  l'application** (texte libre saisi dans les dialogues « Nouveau / Renommer le modèle »
  avec suggestions), **pas une balise du `.docx`**. Trois points de persistance :
  `template_meta(template_name → categorie)` (catégorie courante d'un modèle, absence de
  ligne = sans catégorie), `categories(nom, couleur, icone, sort_order)` (créée
  paresseusement, couleur par défaut depuis une palette ; renommable globalement via
  `repo.rename_category`, qui répercute sur les modèles et, en option, sur les documents
  déjà générés), et `documents.categorie` (snapshot figé à la génération — stable même si
  la catégorie du modèle change). UI : modèles et documents de la fiche patient sont
  regroupés par catégorie (couleur/icône + compteur).
- `crm/printing.py` — impression directe des documents générés (JPG/PDF) vers une
  imprimante Windows via GDI (pywin32 `win32print`/`win32ui`, déjà embarqué pour Word) :
  pixelise le PDF avec `fitz`, met l'image à l'échelle de la page avec Pillow
  (`ImageWin.Dib`) et l'envoie sans boîte de dialogue. L'imprimante cible est choisie
  une fois dans Paramétrage › Imprimante et mémorisée dans `meta` (clé `printer_name`,
  via `repo.get_setting`/`set_setting` — pas de migration). En mode web, l'impression
  s'exécute côté serveur (machine où tourne l'app), pas dans le navigateur.
- `crm/backup.py` — timestamped copy of `cabinet.db` into `backups/` on each startup,
  keeping the latest `KEEP` (10), then copied to `sauvegardes/` in the chosen documents
  folder, if any (latest `KEEP_REMOTE`, 30).
- `crm/app.py` — the entire Flet UI (large single file). Palette + status-label maps live
  at the top.
- `crm/reset.py` — wipes the DB tables and generated notes (`python -m crm.reset`).

### Rappels automatiques (capability `rappels`)

Rappels datés planifiés (alertes internes + messages patients WhatsApp) :

- `crm/rappels.py` — logique métier partagée (service + router) : transition atomique
  `planifie → du/a_envoyer`, normalisation E.164 des numéros, construction du lien
  `wa.me`, validation à la création (`message_patient` exige patient + numéro WhatsApp).
  `RappelValidationError` étend `ValueError`.
- `crm/service.py` — processus de fond **headless** (sans Flet, Uvicorn, Word ni
  Mailjet) : ouvre la DB, traite les rappels dus via `rappels.traiter_rappels_dus()`,
  émet une notification Windows 11 native (toast via `win32gui.Shell_NotifyIcon`) par
  rappel échu si `rappels_notifs_enabled != "false"` (défaut activé). Journalise dans
  `data/logs/service.log`. Point d'entrée : `python -m crm.service` (dev) ou
  `crm-server.exe --service` (exe gelé). Le flag `--service` est intercepté dans
  `crm/server.py::main()` **avant** tout démarrage Uvicorn.
- `crm/scheduler.py` — gestion de la tâche planifiée Windows (`schtasks`) :
  `install_scheduled_task(interval_minutes, force)`, `query_scheduled_task()` →
  `TaskStatus`, `uninstall_scheduled_task()`, `ensure_scheduled_task(conn)` (appelée au
  démarrage de l'app depuis `_init_db`, idempotent, best-effort). Tâche nommée
  `CabinetCRM-RappelsService`. Intervalle par défaut : 15 min (clé meta
  `rappels_scheduler_interval`).
- `crm/routers/rappels.py` — routeur FastAPI `/api/rappels` : CRUD, transitions d'état
  (`/ignorer`, `/envoye`, `/traite`, `/annuler`), badge cloche (`/count-actifs`), lien
  wa.me (`/{id}/whatsapp-link?phone_id=`).
- Routes Paramétrage ajoutées dans `crm/server.py` :
  `GET/PUT /api/settings/rappels` (notifs, intervalle, indicatif pays, état tâche),
  `POST /api/settings/rappels/install-task` (force réinstallation).

**Cycle de vie des états** (`etat`) :
`planifie` → (tâche planifiée) → `du` (alerte) ou `a_envoyer` (message patient)
→ (envoi confirmé) → `envoye` → (traitement manuel) → `traite`
→ (annulation) → `annule` (depuis `planifie` uniquement)

Colonne `lu` (INTEGER 0/1) : flag de lecture UI distinct de `etat`. Badge cloche =
`etat IN ('du','a_envoyer') AND lu = 0`.

**Clés `meta`** pour les réglages Rappels :

| Clé                          | Défaut  | Description                              |
|------------------------------|---------|------------------------------------------|
| `rappels_notifs_enabled`     | `true`  | Notifications Windows 11 activées        |
| `rappels_scheduler_interval` | `15`    | Intervalle tâche planifiée (minutes)     |
| `rappels_default_country`    | `+216`  | Indicatif pays pour normalisation numéro |

**Schéma (v17)** : table `rappels` ajoutée via `CREATE TABLE IF NOT EXISTS` (additive,
`SCHEMA_VERSION` 16 → 17). Snapshot pré-migration automatique dans `backups/pre-migration/`.

**Build PyInstaller** : `crm-server.spec` inclut `win32api` (toast) et les modules
`crm.rappels`, `crm.service`, `crm.scheduler`, `crm.routers.rappels` en `hiddenimports`.

**Idempotency is filename-based.** A document's filename (derived from name + date +
format) is the key: if a file / `documents` row already exists it's skipped. Forcing a
regeneration/resend means removing the file/row or resetting its status.

### Mise à jour de l'application (capability `installation-mise-a-jour`)

- `apps/web/src-tauri/src/updates.rs` — recherche (démarrage puis toutes les 6 h), téléchargement
  et installation via `tauri-plugin-updater`, depuis la dernière release GitHub **publiée**. Côté
  Rust exprès : si le sidecar ne démarre pas, aucune fenêtre ne s'ouvre et `repair_or_exit`
  installe le correctif disponible. Échecs journalisés dans `data/logs/updater.log`.
- `apps/web/src/hooks/appUpdate.ts` — notification et clic. L'installation est refusée si
  `GET /api/health` renvoie `busy` (toute opération longue doit passer par `submit_job`).
- `.github/workflows/release.yml` — une version de `apps/web/package.json` sans release, poussée
  sur `main`, produit une release en brouillon ; la publier crée le tag `v<version>` (ne pas le
  pousser à la main). Procédure et clé de signature : `README.md`, « Publishing a Version ».
- **Changer la version** (quand, quel numéro, quels fichiers ne pas toucher) : suivre
  `.agents/AGENTS.md`, « Versioning & Releases ».
- **Jamais de secret applicatif en CI ni dans `config.default.ini`** : l'installeur est public.
- Ne rien modifier dans l'installeur après `tauri build` (signature invalidée, mise à jour rejetée).

### Placeholder convention

Templates use literal `<UPPERCASE_TAG>` markers (regex `<([A-Z0-9_]+)>` in
`src/doc_filler.py`). `crm/generator.py` builds the replacement map for a patient +
template, adding derived tags (e.g. ISO dates, gross amount). `format_montant`
(`src/doc_filler.py`) formats amounts in French style (space thousands, comma decimal).

### Notes d'honoraires multi-lignes (capability `facturation-multi-lignes`)

Une **note d'honoraires** peut regrouper **plusieurs actes** (isolés + plans), existants ou
**ajoutés à la volée**, dans un seul document, à partir d'un **contrat de variables standard
fixe** (« à la Mailjet ») — **aucune** configuration de colonnes par modèle. Un modèle est une
« note multi-lignes » dès qu'il contient **≥ 1 balise de ligne `<L_*>`** ; sinon il reste
« simple » (rendu mono-valeur inchangé). La détection se fait par
`src.doc_filler.classify_placeholders` → `(balises_document, balises_de_ligne)`.

**Contrat de balises** (toujours fourni au modèle ; l'auteur choisit lesquelles afficher) :

- **Balises document** (remplies une fois) : patient `<NOM> <PRENOM> <EMAIL> <TELEPHONE>
  <ADRESSE> <DATE_NAISSANCE>` ; émission `<DATE>` (défaut = aujourd'hui) ; totaux
  **calculés** `<TOTAL_DU> <TOTAL_REGLE> <RESTE_A_PAYER> <NB_ACTES>` (+ alias `<TOTAL>` =
  `<TOTAL_DU>`).
- **Balises de ligne** (préfixe `L_`, **répétées par ligne**) : `<L_DATE> <L_ACTE>
  <L_DENTS> <L_NOTE> <L_MONTANT> <L_REGLE> <L_RESTE>`.

**Convention d'écriture du `.docx`** : placer les `<L_*>` dans **une seule ligne de tableau**
(la « ligne-modèle ») ; les balises document vont ailleurs (paragraphes ou autres lignes du
tableau, ex. une ligne de totaux). À la génération, `expand_table_rows` (`src/doc_filler.py`)
**duplique** la ligne-modèle une fois par ligne retenue (clonage `w:tr` par `deepcopy` → mise
en forme préservée) et la remplit via le `_replace_in_para_elem` réutilisé ; la ligne-modèle
d'origine est retirée (0 ligne ⇒ tableau sans ligne de données). **Non supporté** : plusieurs
lignes-modèles, cellules fusionnées verticalement, tableau imbriqué dans la ligne-modèle
(erreur explicite). `extract_placeholders`/`_fill_docx` traversent désormais aussi les
**cellules de tableau** (indispensable pour les `<L_*>` et une ligne de totaux `<TOTAL_DU>`).

**Ajout d'actes depuis la note** : l'UI réutilise la carte d'acte (`_acte_card`, avec
odontogramme) pour saisir de **nouveaux actes** ; ils sont **créés comme actes isolés**
(`repo.create_prestation`, `plan_id=NULL`) à l'enregistrement (brouillon/génération) — donc
**suivis dans la dette** et **visibles dans l'onglet Actes**. Pas de « ligne libre » non
tracée. La création est idempotente (ré-essai ⇒ mise à jour via `pres_id`, pas de doublon).

**Côté données / règles** : `crm/generator.py` projette chaque acte (`repo.Prestation`) en
ligne **brute** `{ source, prestation_id?, date, acte, dents, note, montant, regle }`,
sérialisée sous la **clé réservée `__lignes__`** de `documents.variables` (JSON, **aucune
migration de schéma**) ; totaux et formats sont **recalculés au rendu**, jamais stockés. Le
`montant` d'une ligne adossée à un acte est un **montant de note éditable** (capability
`notes-honoraires-creance-et-actes`) : défaut = montant de l'acte, **affichage seul** — il
alimente `<L_MONTANT>` et les totaux **sans jamais modifier l'acte ni la dette** (l'acte reste
la source du dû ; le `montant_note` édité est restitué à la réouverture d'un brouillon depuis
`__lignes__`). L'override transite par `DraftIn.montants_notes` (map `prestation_id → montant`)
et ne déclenche **aucune** écriture sur `prestations`. `documents.acte_date` = 1re date des
lignes (nom de fichier stable) ; `documents.acte` = résumé court. Les documents sans
`__lignes__` se chargent/rendent comme avant (compat ascendante).

**Création de dette à la génération (règle conditionnelle)** : `documents.montant` reçoit le
total **uniquement** pour l'affichage/email. Conformément à « source unique du dû »
(`plans-de-traitement`), la génération d'une note applique une règle **conditionnelle** :
- une note **adossée à des actes** (multi-lignes : `__lignes__` présent) **ne crée aucun
  paiement** — le dû est porté par les actes ;
- une note **autonome** (mono-valeur, sans acte rattaché ⇒ `generator.is_note_autonome`) crée,
  **à la génération** (flux `generate`, pas au brouillon), une **créance « note »** : un
  `paiement` en_attente rattaché au document (`paiements.document_id`), du montant de la note.
  C'est `generator.create_note_creance` (gating `is_note` ∧ autonome ∧ `montant > 0` ∧ aucun
  paiement déjà lié au document — idempotent via `repo.get_paiement_by_document`). La créance
  est ensuite **indépendante** : régénérer/supprimer la note ne la touche pas (gérée à la main
  via Encaisser / Annuler). Un document d'un **autre type** ne crée jamais de paiement.

**Points d'entrée note depuis la page Actes/Plans** (`PlansActesTab`) : un **mode sélection**
(cases à cocher) + barre « Générer une note d'honoraires (N) », et une action « Générer une
note d'honoraires » dans le **menu ⋮** d'une ligne d'acte, ouvrent `GenerateDialog` (mode
`note`) **pré-rempli** avec les actes pré-cochés (prop `initialSelection`) — aucune route
backend dédiée, réutilise `selected_prestation_ids`.

> **Abandon vs conception initiale** : pas d'**évaluateur de formules** (`src/formula.py` non
> créé) — les totaux sont calculés en Python ; pas de migration `template_fields.scope/
> expression` ni de **configuration de colonnes par modèle** — le contrat de variables est fixe.

## Data preservation across releases (READ before any schema/DB change)

The app ships as a replaceable `.exe`; the user's real data lives **next to it** and must
survive every update: `data/cabinet.db` (source of truth), `output/` (generated notes),
`templates/` (user-edited `.docx`), and a user-edited `config.ini`. **Every evolution must
assume an existing, populated production DB — never a fresh one.** Rules:

1. **Additive / expand-only schema.** New columns must be nullable or have a `DEFAULT`; new
   tables via `CREATE TABLE IF NOT EXISTS`. Do **not** `DROP`/`RENAME` a column or table
   holding production data in a single release (SQLite's `ALTER` is limited and the data is
   lost). To remove something, use expand → backfill → switch reads/writes → (much later)
   contract, spread across several releases.
2. **Schema change ⇒ bump `SCHEMA_VERSION` + add an idempotent step in `_migrate()`**
   (`crm/db.py`), guarded by existence checks (`_column_exists`) so it is safe to re-run on
   any prior version. Guard data-transform migrations on a `meta` sentinel so they run
   exactly once. Then freeze the new schema with `python -m crm.tests.test_migrations`
   (from `apps/api`) and commit `crm/tests/bases/v<N>.sql`. `test_migrations.py` migrates
   each of these bases and blocks the release if a value is lost. They hold filler text: if
   the migration targets specific values, add rows that have them. Never remove any.
3. **All or nothing.** `connect()` runs `_SCHEMA`, `_migrate()` and the version bump in one
   transaction, and rolls back on any error or if a table loses rows. So never call
   `commit()` or `executescript()` in `_migrate()`. Before that, it writes a copy to
   `backups/pre-migration/` (never pruned) and refuses to migrate without it. Copy a live
   DB only with `db.copy_database`, never with `shutil`.
4. **Only the app creates or migrates the DB.** `connect()` refuses a DB newer than the app
   (`SchemaTooNewError`) and refuses to create an empty one when backups exist
   (`DatabaseMissingError`). The background worker (`crm/service.py`) skips its cycle until
   the app has done the migration.
5. **No destructive ops in the normal flow.** No `DROP`/`DELETE`/`TRUNCATE` in migrations or
   at startup. The only destructive path is the explicit, user-confirmed `crm.reset`.
6. **Filename idempotency is data-affecting.** Changing the output filename convention or
   `output_format` makes existing notes unrecognized and regenerated — treat such changes
   as data migrations, not cosmetics.
7. **Test on a real DB before shipping.** Copy a production `cabinet.db` (from `backups/`),
   run the new build against it, and confirm existing patients/documents/paiements still
   load and render. Generation needs Windows + Word, so this is a manual pre-release gate
   (no CI can catch it).

## Gotchas

- Touching the run-splitting logic in `_replace_in_para_elem` (`src/doc_filler.py`) is
  delicate: it redistributes replacement text back across Word runs to preserve
  formatting (bold, etc.) for tags spanning multiple runs. Verify rendered output, not
  just the string result.
- Word queries its printer when exporting a PDF: an unreachable default printer blocks it for up
  to a minute. `WordSession` therefore picks « Microsoft Print to PDF » for its own instance. Never
  set `ActivePrinter`: it changes the Windows default printer.
- `src/` is imported by `crm/` — changing its public functions/signatures affects the
  CRM. The engine is deliberately reused "without modifying it."
- Switching `output_format` changes the filename extension, so existing notes stop being
  recognized and get regenerated.
- There are two PyInstaller specs (`crm-desktop.spec`, `crm-web.spec`); `build-crm.bat`
  is the canonical build entry point.
