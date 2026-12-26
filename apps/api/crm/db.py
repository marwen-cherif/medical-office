"""Acces SQLite : connexion, schema et migrations legeres.

Base locale mono-fichier (data/cabinet.db par defaut). Aucune dependance
externe : uniquement le module standard sqlite3.
"""

from __future__ import annotations

import contextlib
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session, create_engine

SCHEMA_VERSION = 22



class SchemaTooNewError(RuntimeError):
    """La base vient d'une version plus recente de l'application.

    Ouvrir une base plus recente avec un schema plus ancien risquerait d'ecraser
    ou de perdre des donnees : on refuse de continuer plutot que de degrader la
    base. Voir la garde anti-downgrade dans `connect()`.
    """

    def __init__(self, disk_version: int, app_version: int) -> None:
        self.disk_version = disk_version
        self.app_version = app_version
        super().__init__(
            f"Base en version {disk_version}, application en version {app_version}."
        )


class SnapshotError(RuntimeError):
    """Copie pre-migration impossible : la migration est refusee, base intacte."""


class MigrationError(RuntimeError):
    """Migration annulee en entier : la base est restee telle qu'avant."""


class DatabaseMissingError(RuntimeError):
    """Base absente alors que des sauvegardes existent : ne pas en creer une vide."""


def app_dir() -> Path:
    """Dossier de l'application (a cote de l'exe une fois gele, sinon racine projet)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


class DocumentsDirError(OSError):
    """Le dossier des documents choisi (Paramétrage) est inaccessible."""


_documents_dir: Path | None = None


def set_documents_dir(path: str | None) -> None:
    """Applique le réglage `documents_dir` (vide = dossier de l'application)."""
    global _documents_dir
    _documents_dir = Path(path) if path else None


def documents_dir() -> Path:
    """Dossier parent de `output/`, `templates/` et `exports/`.

    Un dossier choisi mais absent (Google Drive arrêté...) lève au lieu d'être recréé
    ou remplacé : les documents partiraient sinon ailleurs sans que rien ne le dise.
    """
    if _documents_dir is None:
        return app_dir()
    if not _documents_dir.is_dir():
        raise DocumentsDirError(
            f"Le dossier des documents est inaccessible : {_documents_dir}. "
            "Vérifiez que Google Drive ou le disque est disponible, puis réessayez."
        )
    return _documents_dir


def default_db_path() -> Path:
    return app_dir() / "data" / "cabinet.db"


_SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom             TEXT NOT NULL,
    prenom          TEXT NOT NULL,
    slug_nom        TEXT NOT NULL,
    slug_prenom     TEXT NOT NULL,
    date_naissance  TEXT,
    email           TEXT,
    telephone       TEXT,
    adresse         TEXT,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_patients_slug ON patients(slug_nom, slug_prenom);

CREATE TABLE IF NOT EXISTS documents (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id           INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    type                 TEXT NOT NULL,
    template             TEXT,
    acte                 TEXT,
    montant              REAL,
    acte_date            TEXT,
    file_path            TEXT,
    output_format        TEXT NOT NULL DEFAULT 'jpg',
    statut               TEXT NOT NULL DEFAULT 'genere',
    date_generation      TEXT,
    date_envoi           TEXT,
    email                TEXT,
    mailjet_message_id   TEXT,
    mailjet_status       TEXT,
    date_refresh_status  TEXT,
    message_erreur       TEXT,
    whatsapp_message_id  TEXT,
    whatsapp_status      TEXT,
    whatsapp_date_envoi  TEXT,
    whatsapp_date_refresh TEXT,
    created_at           TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_documents_patient ON documents(patient_id);

-- Note d'honoraires / paiement : porte le DU (`montant`) et le PAIEMENT
-- (`montant_regle` cumul, `statut`, reste derive) — desormais reglable
-- PARTIELLEMENT, calque des actes (`prestations`). 'encaisse' = soldee.
CREATE TABLE IF NOT EXISTS paiements (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id          INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    document_id         INTEGER REFERENCES documents(id) ON DELETE SET NULL,
    montant             REAL NOT NULL DEFAULT 0,
    montant_regle       REAL NOT NULL DEFAULT 0,
    statut              TEXT NOT NULL DEFAULT 'en_attente',  -- en_attente | regle_partiellement | encaisse
    mode                TEXT,
    date_echeance       TEXT,
    date_encaissement   TEXT,
    notes               TEXT,
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_paiements_patient ON paiements(patient_id);

-- Historique des reglements d'une note (1 ligne par versement, datee) : calque de
-- `prestation_reglements`. `paiements.montant_regle` reste le cumul (source du solde).
CREATE TABLE IF NOT EXISTS paiement_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    paiement_id     INTEGER NOT NULL REFERENCES paiements(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_paiement_reglements_paiement ON paiement_reglements(paiement_id);
CREATE INDEX IF NOT EXISTS idx_paiement_reglements_date ON paiement_reglements(date_reglement);

CREATE TABLE IF NOT EXISTS mail_templates (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    name                 TEXT NOT NULL,
    mailjet_template_id  INTEGER NOT NULL,
    is_default           INTEGER NOT NULL DEFAULT 0,
    created_at           TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS template_fields (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name  TEXT NOT NULL,
    tag            TEXT NOT NULL,
    label          TEXT,
    type           TEXT NOT NULL DEFAULT 'text',
    default_value  TEXT,
    sort_order     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_template_fields_name ON template_fields(template_name);

CREATE TABLE IF NOT EXISTS jobs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    kind         TEXT NOT NULL,              -- 'generation' | 'envoi'
    doc_type     TEXT NOT NULL,             -- type de document cible
    statut       TEXT NOT NULL DEFAULT 'en_cours',  -- en_cours | termine | erreur
    total        INTEGER NOT NULL DEFAULT 0,
    done         INTEGER NOT NULL DEFAULT 0,
    ok           INTEGER NOT NULL DEFAULT 0,
    skipped      INTEGER NOT NULL DEFAULT 0,
    errors       INTEGER NOT NULL DEFAULT 0,
    params       TEXT,                       -- JSON (date_from/date_to/mail_template_id)
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at  TEXT
);

CREATE TABLE IF NOT EXISTS job_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id       INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    patient_id   INTEGER,
    document_id  INTEGER,
    statut       TEXT NOT NULL,              -- ok | skip | erreur
    message      TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_job_items_job ON job_items(job_id);

-- v11 : `patient_id` rattache un evenement a une fiche (NULL = evenement global,
-- ex. demarrage) et `detail` heberge desormais un JSON structure. Pas de FK sur
-- `patient_id` : log_audit reste best-effort et certaines lignes sont globales ou
-- anterieures (NULL). Voir openspec/changes/refonte-fiche-patient.
CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL DEFAULT (datetime('now')),
    action      TEXT NOT NULL,
    detail      TEXT,
    patient_id  INTEGER
);

CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts);
-- idx_audit_patient est cree dans _migrate(), APRES l'ajout de la colonne
-- patient_id : sur une base anterieure, audit_log existe deja sans cette colonne,
-- donc le CREATE INDEX ne peut pas s'executer ici (avant l'ALTER).

CREATE TABLE IF NOT EXISTS meta (
    key    TEXT PRIMARY KEY,
    value  TEXT
);

-- v6 : suivi des depenses fournisseurs (factures importees + reglements partiels).
-- Evolution PUREMENT ADDITIVE : ces tables n'existaient pas avant ; `documents`
-- (notes patients) n'est pas touchee. Voir prd_depenses.md / spec_technique_depenses.md.
CREATE TABLE IF NOT EXISTS prestataires (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    nom               TEXT NOT NULL,
    prenom            TEXT NOT NULL DEFAULT '',
    contact_firstname TEXT DEFAULT '',
    contact_lastname  TEXT DEFAULT '',
    type              TEXT,
    slug_nom          TEXT NOT NULL,
    slug_prenom       TEXT NOT NULL,
    email             TEXT,
    telephone         TEXT,
    adresse           TEXT,
    notes             TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_prestataires_slug ON prestataires(slug_nom, slug_prenom);

-- Facture fournisseur IMPORTEE (PDF/image archive). Pas de generation Word, pas d'envoi.
CREATE TABLE IF NOT EXISTS factures (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prestataire_id  INTEGER NOT NULL REFERENCES prestataires(id) ON DELETE CASCADE,
    fichier         TEXT NOT NULL,
    nom_original    TEXT,
    montant         REAL,
    libelle         TEXT,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_factures_prestataire ON factures(prestataire_id);

-- Depense (sortie d'argent) avec reglement partiel : montant du, cumul regle, reste derive.
CREATE TABLE IF NOT EXISTS depenses (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prestataire_id  INTEGER NOT NULL REFERENCES prestataires(id) ON DELETE CASCADE,
    facture_id      INTEGER REFERENCES factures(id) ON DELETE SET NULL,
    montant         REAL NOT NULL DEFAULT 0,
    montant_regle   REAL NOT NULL DEFAULT 0,
    statut          TEXT NOT NULL DEFAULT 'en_attente',  -- en_attente | regle_partiellement | regle
    mode            TEXT,
    motif           TEXT,
    date_echeance   TEXT,
    date_paiement   TEXT,
    libelle         TEXT,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_depenses_prestataire ON depenses(prestataire_id);

-- v7 : historique des reglements d'une depense (1 ligne par versement, datee).
-- Permet le vrai flux de tresorerie par date de transaction (date_reglement),
-- y compris pour les reglements partiels. `depenses.montant_regle` reste le cumul
-- (source de verite du solde) ; cette table est l'historique detaille.
CREATE TABLE IF NOT EXISTS depense_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    depense_id      INTEGER NOT NULL REFERENCES depenses(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    motif           TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_depense_reglements_depense ON depense_reglements(depense_id);
CREATE INDEX IF NOT EXISTS idx_depense_reglements_date ON depense_reglements(date_reglement);

-- v8 : categorisation des modeles de documents. La categorie est un attribut de
-- MODELE porte par l'application (pas dans le .docx). Evolution PUREMENT ADDITIVE :
-- ces tables n'existaient pas avant ; `documents` recoit en plus une colonne nullable
-- `categorie` (snapshot a la generation, cf. _migrate). Voir
-- openspec/changes/organize-documents-by-category.
-- Association modele -> categorie courante (cle naturelle = nom du modele).
-- Absence de ligne = modele sans categorie.
CREATE TABLE IF NOT EXISTS template_meta (
    template_name  TEXT PRIMARY KEY,
    categorie      TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Attributs visuels et ordre d'affichage par categorie (creee paresseusement
-- quand une nouvelle categorie apparait, couleur par defaut depuis une palette).
CREATE TABLE IF NOT EXISTS categories (
    nom              TEXT PRIMARY KEY,
    couleur          TEXT,
    icone            TEXT,
    sort_order       INTEGER NOT NULL DEFAULT 0,
    whatsapp_message TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- v9 : referentiel d'actes tarifes (libelle + prix). Source de prix reutilisable
-- pour pre-remplir des montants ailleurs (plans de traitement, facturation
-- multi-lignes). Evolution PUREMENT ADDITIVE : table neuve creee par _SCHEMA ;
-- aucune donnee existante (documents/paiements) touchee. Retrait NON destructif
-- via `actif` (l'acte disparait des listes de saisie mais reste en base, pour ne
-- pas casser un eventuel snapshot historique). `slug_libelle` = recherche
-- insensible aux accents (meme approche que patients/prestataires). La colonne
-- `categorie` (texte libre, classement des actes) est ajoutee en v13 via _migrate
-- (ALTER), pas ici — comme `documents.categorie`. Voir
-- openspec/changes/referentiel-actes.
CREATE TABLE IF NOT EXISTS actes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    libelle       TEXT NOT NULL,
    slug_libelle  TEXT NOT NULL,
    prix          REAL NOT NULL DEFAULT 0,
    code          TEXT,
    actif         INTEGER NOT NULL DEFAULT 1,
    sort_order    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_actes_slug ON actes(slug_libelle);
CREATE INDEX IF NOT EXISTS idx_actes_actif ON actes(actif);

-- v10 : plans de traitement (regroupement nomme d'actes d'un patient), actes
-- realises (`prestations` : du + reglement partiel, calque de `depenses`) et
-- historique des reglements d'actes. Evolution PUREMENT ADDITIVE : trois tables
-- neuves creees par _SCHEMA ; `paiements` / `documents` ne sont PAS touchees.
-- `prestations.plan_id` est nullable (acte ISOLE = sans plan) avec
-- `ON DELETE SET NULL` : supprimer un plan DETACHE ses actes (ils deviennent
-- isoles) au lieu de les detruire (D8). PAS de colonne `type` : un controle est
-- un acte a montant nul (D5, non facturable derive). Le prix est un SNAPSHOT
-- recopie depuis le referentiel d'actes (D3). Voir
-- openspec/changes/plans-de-traitement.
CREATE TABLE IF NOT EXISTS plans_traitement (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id  INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    titre       TEXT NOT NULL,
    notes       TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_plans_patient ON plans_traitement(patient_id);

-- Acte realise sur un patient : porte a la fois le DU (`montant`) et le PAIEMENT
-- (`montant_regle` cumul, `statut`, reste derive) — calque de `depenses`.
CREATE TABLE IF NOT EXISTS prestations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id     INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    plan_id        INTEGER REFERENCES plans_traitement(id) ON DELETE SET NULL,
    acte_id        INTEGER,
    libelle        TEXT NOT NULL,
    montant        REAL NOT NULL DEFAULT 0,
    montant_regle  REAL NOT NULL DEFAULT 0,
    statut         TEXT NOT NULL DEFAULT 'en_attente',  -- en_attente | regle_partiellement | regle
    date_acte      TEXT,
    dents          TEXT,
    note           TEXT,
    sort_order     INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_prestations_patient ON prestations(patient_id);
CREATE INDEX IF NOT EXISTS idx_prestations_plan ON prestations(plan_id);

-- Historique des reglements d'un acte (1 ligne par versement, datee) : calque de
-- `depense_reglements`. `prestations.montant_regle` reste le cumul (source du solde).
CREATE TABLE IF NOT EXISTS prestation_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prestation_id   INTEGER NOT NULL REFERENCES prestations(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_prestation_reglements_prestation ON prestation_reglements(prestation_id);
CREATE INDEX IF NOT EXISTS idx_prestation_reglements_date ON prestation_reglements(date_reglement);

-- Plusieurs numéros de téléphone pour un patient (contacts / proches)
CREATE TABLE IF NOT EXISTS patient_phones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id      INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    telephone       TEXT NOT NULL,
    relation        TEXT NOT NULL,
    is_whatsapp     INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_patient_phones_patient ON patient_phones(patient_id);

-- v17 : rappels datés (alertes internes et messages patients WhatsApp planifiés).
-- Table additive ; aucune donnée existante touchée. `type` : alerte_interne |
-- message_patient. `etat` : planifie | du | a_envoyer | envoye | traite | annule.
-- `lu` (INTEGER 0/1) : flag de lecture UI (distinct de `etat`, cf. design D1).
-- `patient_id` / `document_id` nullable : rattachement optionnel. `notified_at` /
-- `sent_at` : horodatages de transitions (best-effort, NULL avant la transition).
CREATE TABLE IF NOT EXISTS rappels (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    type         TEXT NOT NULL,                          -- alerte_interne | message_patient
    patient_id   INTEGER REFERENCES patients(id) ON DELETE SET NULL,
    document_id  INTEGER REFERENCES documents(id) ON DELETE SET NULL,
    titre        TEXT NOT NULL,
    message      TEXT,                                   -- texte libre destiné au patient (message_patient)
    echeance     TEXT NOT NULL,                          -- ISO datetime ou date
    etat         TEXT NOT NULL DEFAULT 'planifie',       -- planifie | du | a_envoyer | envoye | traite | annule
    lu           INTEGER NOT NULL DEFAULT 0,             -- 0 = non lu, 1 = lu (flag UI)
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    notified_at  TEXT,                                   -- horodatage de la mise en file/notification
    sent_at      TEXT                                    -- horodatage de l'envoi WhatsApp confirmé
);

CREATE INDEX IF NOT EXISTS idx_rappels_patient ON rappels(patient_id);
CREATE INDEX IF NOT EXISTS idx_rappels_etat ON rappels(etat, echeance);
CREATE INDEX IF NOT EXISTS idx_rappels_echeance ON rappels(echeance);

CREATE TABLE IF NOT EXISTS prosthetic_orders (
    id                             INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id                     INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    prestataire_id                 INTEGER NOT NULL REFERENCES prestataires(id) ON DELETE RESTRICT,
    depense_id                     INTEGER REFERENCES depenses(id) ON DELETE SET NULL,
    reference                      TEXT,
    type_workflow                  TEXT NOT NULL DEFAULT 'simple',
    statut                         TEXT NOT NULL DEFAULT 'ordered',
    date_empreinte                 TEXT NOT NULL,
    delai_jours                    INTEGER NOT NULL DEFAULT 7,
    date_livraison_estimee         TEXT NOT NULL,
    date_livraison_reelle          TEXT,
    date_pose                      TEXT,
    motif_retouche                 TEXT,
    date_renvoi_labo               TEXT,
    nature_travail                 TEXT NOT NULL,
    marque_implant                 TEXT,
    materiau                       TEXT,
    teinte                         TEXT,
    dents                          TEXT,
    prix_prestataire               REAL NOT NULL DEFAULT 0,
    lien_3shape                    TEXT,
    notes                          TEXT,
    created_at                     TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at                     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_prosthetic_orders_patient ON prosthetic_orders(patient_id);
CREATE INDEX IF NOT EXISTS idx_prosthetic_orders_prestataire ON prosthetic_orders(prestataire_id);
CREATE INDEX IF NOT EXISTS idx_prosthetic_orders_statut ON prosthetic_orders(statut);

CREATE TABLE IF NOT EXISTS prosthetic_order_prestations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL REFERENCES prosthetic_orders(id) ON DELETE CASCADE,
    prestation_id  INTEGER NOT NULL REFERENCES prestations(id) ON DELETE CASCADE,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_prosthetic_order_prestations_order ON prosthetic_order_prestations(order_id);
CREATE INDEX IF NOT EXISTS idx_prosthetic_order_prestations_prestation ON prosthetic_order_prestations(prestation_id);
"""


def _read_schema_version(path: Path) -> int | None:
    """Lit meta.schema_version d'une base existante SANS la modifier.

    Renvoie None si la base n'existe pas, n'a pas encore de table `meta`, ou ne
    contient pas la cle (anciennes bases anterieures au suivi de version).
    """
    if not path.exists():
        return None
    # Une base verrouillee ou illisible leve : la prendre pour une base sans version
    # contournerait la garde anti-downgrade.
    with contextlib.closing(sqlite3.connect(path)) as ro:
        if not _table_exists(ro, "meta"):
            return None
        row = ro.execute(
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone()
    try:
        return int(row[0]) if row else None
    except (TypeError, ValueError):
        return None


def is_blank(path: Path) -> bool:
    """Vrai si la base n'existe pas, ou n'est qu'un fichier vide cree par SQLite."""
    return not path.exists() or path.stat().st_size == 0


def copy_database(src: Path, dest: Path) -> None:
    """Copie coherente d'une base, meme en cours d'ecriture ou apres un arret brutal.

    Une copie de fichier oublierait le journal SQLite et bloquerait les ecritures des
    autres process.
    """
    if dest.exists():
        raise FileExistsError(f"Copie déjà présente : {dest}")
    try:
        with contextlib.closing(sqlite3.connect(src)) as conn:
            conn.execute("VACUUM INTO ?", (str(dest),))
    except BaseException:
        # Une copie tronquee (disque plein) passerait pour une sauvegarde valable.
        with contextlib.suppress(OSError):
            dest.unlink()
        raise


def _refuse_blank_database(path: Path) -> None:
    """Leve si la base de l'application a disparu alors qu'il en reste des copies.

    Une base vide passerait pour une perte de donnees, et ses sauvegardes
    chasseraient les bonnes au fil des demarrages.
    """
    backups = app_dir() / "backups"
    if path != default_db_path() or not is_blank(path):
        return
    if next(backups.rglob("cabinet-*.db"), None) is not None:
        raise DatabaseMissingError(
            f"La base de données est introuvable :\n{path}\n\n"
            f"Des sauvegardes existent dans :\n{backups}\n\n"
            "Remettez le fichier à sa place, ou copiez-y la sauvegarde la plus récente "
            "en la renommant cabinet.db, puis relancez l'application."
        )


def _snapshot_before_migration(path: Path, disk_version: int | None) -> None:
    """Copie etiquetee de la base AVANT migration, conservee hors purge.

    Filet de securite quand le schema evolue : si une migration tourne mal, on
    garde l'etat exact d'avant dans `backups/pre-migration/`. Ce dossier n'est
    PAS balaye par `backup._prune` (qui ne regarde que `backups/cabinet-*.db`),
    donc ces copies survivent a la rotation KEEP=10.

    Leve `SnapshotError` si la copie echoue : c'est le seul moyen de revenir a la
    version precedente de l'application, on ne migre donc jamais sans elle.
    """
    # Microsecondes : deux essais dans la meme seconde n'ont pas le meme nom.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    frm = disk_version if disk_version is not None else "x"
    dest_dir = app_dir() / "backups" / "pre-migration"
    # PID : deux lancements dans la meme seconde ne se disputent pas la meme copie.
    dest = dest_dir / f"cabinet-v{frm}-to-v{SCHEMA_VERSION}-{stamp}-{os.getpid()}.db"
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        copy_database(path, dest)
    except (OSError, sqlite3.Error) as exc:
        raise SnapshotError(
            "Copie de sécurité impossible avant la mise à jour de la base "
            f"({exc}). Vérifiez l'espace disque et l'accès au dossier "
            f"{dest_dir}, puis relancez. La base n'a pas été modifiée."
        ) from exc


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    """Ouvre (et cree si besoin) la base, applique le schema, renvoie la connexion.

    Avant toute migration : refuse une base plus recente que l'application
    (garde anti-downgrade, leve `SchemaTooNewError`) et, si la base est plus
    ancienne, en fait une copie etiquetee (filet de securite pre-migration ; leve
    `SnapshotError` sans rien migrer si cette copie echoue).

    La migration s'applique en entier ou pas du tout (leve `MigrationError`).
    """
    path = db_path or default_db_path()
    _refuse_blank_database(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    disk_version = _read_schema_version(path)
    if disk_version is not None and disk_version > SCHEMA_VERSION:
        raise SchemaTooNewError(disk_version, SCHEMA_VERSION)
    if path.exists() and (disk_version is None or disk_version < SCHEMA_VERSION):
        _snapshot_before_migration(path, disk_version)

    # check_same_thread=False : l'UI Flet execute les travaux bloquants (generation
    # Word/PDF, envoi email) dans un thread d'arriere-plan pour ne pas figer la
    # fenetre. L'acces concurrent est evite par la garde `_busy` cote app (un seul
    # travail a la fois) et par les dialogues modaux pendant ces operations.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    # Un job tourne en arriere-plan pendant que l'UI reste navigable : laisser
    # SQLite reessayer brievement en cas de verrou plutot que d'echouer aussitot.
    conn.execute("PRAGMA busy_timeout = 5000")
    if disk_version != SCHEMA_VERSION:
        try:
            _apply_schema(conn)
        except Exception as exc:
            conn.rollback()
            conn.close()
            raise MigrationError(
                "La mise à jour de la base a échoué et a été annulée. Vos données "
                f"n'ont pas été modifiées. Détail : {exc}"
            ) from exc
    # Apres la migration seulement : reconstruire une table viderait sinon, par
    # ON DELETE CASCADE, toutes celles qui en dependent. Sans effet en transaction.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _apply_schema(conn: sqlite3.Connection) -> None:
    """Schema, migrations et numero de version dans une seule transaction."""
    # BEGIN dans le script : `executescript` valide toute transaction deja ouverte.
    conn.executescript("BEGIN IMMEDIATE;" + _SCHEMA)
    before = _row_counts(conn)
    _migrate(conn)
    after = _row_counts(conn)
    lost = [table for table, rows in before.items() if after.get(table, 0) < rows]
    if lost:
        raise ValueError(f"des lignes auraient disparu ({', '.join(lost)}).")
    _set_version(conn)
    conn.commit()


def _row_counts(conn: sqlite3.Connection) -> dict[str, int]:
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {
        name: conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        for (name,) in tables
    }


def get_engine(db_path: Path | None = None) -> Engine:
    path = db_path or default_db_path()
    conn = connect(path)
    conn.close()
    url = f"sqlite:///{path.resolve()}"
    return create_engine(url, connect_args={"check_same_thread": False, "timeout": 5.0})


def get_session(db_path: Path | None = None) -> Session:
    return Session(get_engine(db_path))



def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(r["name"] == column for r in rows)


def _meta_get(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def _meta_set(conn: sqlite3.Connection, key: str, value: str = "1") -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def _migrate(conn: sqlite3.Connection) -> None:
    """Migrations idempotentes pour les bases existantes (executescript ne fait pas d'ALTER).

    Tourne dans la transaction de `_apply_schema` : ni `commit`, ni `executescript`
    (qui valide). `_SCHEMA` est deja passe : le nouveau nom d'une table renommee existe
    donc deja, vide.
    """
    # v2 : valeurs de variables saisies, stockees en JSON sur chaque document.
    if not _column_exists(conn, "documents", "variables"):
        conn.execute("ALTER TABLE documents ADD COLUMN variables TEXT")
    # v5 : suivi Mailjet detaille (horodatage premiere ouverture / premier clic).
    if not _column_exists(conn, "documents", "mailjet_opened_at"):
        conn.execute("ALTER TABLE documents ADD COLUMN mailjet_opened_at TEXT")
    if not _column_exists(conn, "documents", "mailjet_clicked_at"):
        conn.execute("ALTER TABLE documents ADD COLUMN mailjet_clicked_at TEXT")
    # v7 : backfill de l'historique des reglements pour les depenses deja (partiellement)
    # reglees AVANT l'introduction de la table (la table elle-meme est creee par _SCHEMA).
    # 1 ligne resumant le cumul, datee du dernier reglement (sinon de la creation).
    # Idempotent : sentinelle meta + garde NOT IN (ne duplique jamais).
    if _meta_get(conn, "reglements_backfill_v7") is None:
        conn.execute(
            "INSERT INTO depense_reglements (depense_id, montant, mode, motif, date_reglement) "
            "SELECT id, montant_regle, mode, motif, COALESCE(date_paiement, created_at) "
            "FROM depenses WHERE montant_regle > 0 "
            "AND id NOT IN (SELECT depense_id FROM depense_reglements)"
        )
        _meta_set(conn, "reglements_backfill_v7")
    # v8 : snapshot de la categorie du modele sur chaque document a la generation.
    # Colonne additive nullable : les documents existants gardent categorie NULL
    # (ranges a la racine du dossier patient). Aucun backfill destructif.
    if not _column_exists(conn, "documents", "categorie"):
        conn.execute("ALTER TABLE documents ADD COLUMN categorie TEXT")
    # v9 : referentiel d'actes. Aucune transformation ici : la table `actes` est
    # neuve et entierement creee par _SCHEMA (CREATE TABLE IF NOT EXISTS). Le bump
    # de SCHEMA_VERSION 8 -> 9 declenche a lui seul le snapshot pre-migration dans
    # connect() pour toute base ouverte en v8 (cf. _snapshot_before_migration).
    # v10 : plans de traitement / prestations / prestation_reglements. Aucune
    # transformation ici : les trois tables sont neuves et entierement creees par
    # _SCHEMA (CREATE TABLE IF NOT EXISTS) ; `paiements` / `documents` ne sont pas
    # touchees. Le bump SCHEMA_VERSION 9 -> 10 declenche a lui seul le snapshot
    # pre-migration dans connect() pour toute base ouverte en v9.
    # v11 : journal d'audit par patient. Colonne additive nullable `patient_id`
    # (sans FK) + index de lecture par patient. Idempotent (garde _column_exists,
    # index IF NOT EXISTS). Les anciennes lignes gardent patient_id NULL et un
    # `detail` texte libre (toleres a la lecture, cf. repo.parse_audit_detail). Le
    # bump SCHEMA_VERSION 10 -> 11 declenche le snapshot pre-migration dans connect().
    if not _column_exists(conn, "audit_log", "patient_id"):
        conn.execute("ALTER TABLE audit_log ADD COLUMN patient_id INTEGER")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_audit_patient ON audit_log(patient_id, id DESC)"
    )
    # v12 : reglement PARTIEL des notes (paiements). Colonne additive `montant_regle`
    # (cumul regle, source du solde) + table d'historique `paiement_reglements` (creee
    # par _SCHEMA). Backfill : toute note deja `encaisse` se voit attribuer
    # montant_regle = montant et 1 ligne d'historique resumant le versement, datee de
    # l'encaissement (sinon de la creation) — pour que la tresorerie/encaissements
    # restent coherents apres bascule sur l'historique. Idempotent : garde
    # _column_exists pour l'ALTER, sentinelle meta + garde NOT IN pour le backfill.
    if not _column_exists(conn, "paiements", "montant_regle"):
        conn.execute(
            "ALTER TABLE paiements ADD COLUMN montant_regle REAL NOT NULL DEFAULT 0"
        )
    if _meta_get(conn, "paiements_reglements_backfill_v12") is None:
        conn.execute(
            "UPDATE paiements SET montant_regle = montant "
            "WHERE statut = 'encaisse' AND montant_regle = 0"
        )
        conn.execute(
            "INSERT INTO paiement_reglements (paiement_id, montant, mode, date_reglement) "
            "SELECT id, montant, mode, COALESCE(date_encaissement, created_at) "
            "FROM paiements WHERE statut = 'encaisse' "
            "AND id NOT IN (SELECT paiement_id FROM paiement_reglements)"
        )
        _meta_set(conn, "paiements_reglements_backfill_v12")
    # v13 : categorisation du referentiel d'actes. Colonne additive nullable
    # `actes.categorie` (texte libre porte par l'application, comme la categorie des
    # modeles de documents — pas une balise du .docx). Aucun backfill : les actes
    # existants gardent categorie NULL (« Sans categorie »). Idempotent (garde
    # _column_exists). Le bump SCHEMA_VERSION 12 -> 13 declenche le snapshot
    # pre-migration dans connect() pour toute base ouverte en v12.
    if not _column_exists(conn, "actes", "categorie"):
        conn.execute("ALTER TABLE actes ADD COLUMN categorie TEXT")
    # v14 : suivi WhatsApp pour les documents. Colonnes additives nullables
    if not _column_exists(conn, "documents", "whatsapp_message_id"):
        conn.execute("ALTER TABLE documents ADD COLUMN whatsapp_message_id TEXT")
    if not _column_exists(conn, "documents", "whatsapp_status"):
        conn.execute("ALTER TABLE documents ADD COLUMN whatsapp_status TEXT")
    if not _column_exists(conn, "documents", "whatsapp_date_envoi"):
        conn.execute("ALTER TABLE documents ADD COLUMN whatsapp_date_envoi TEXT")
    if not _column_exists(conn, "documents", "whatsapp_date_refresh"):
        conn.execute("ALTER TABLE documents ADD COLUMN whatsapp_date_refresh TEXT")

    # v15 : gestion de plusieurs numéros de téléphone par patient
    if _meta_get(conn, "patient_phones_backfill_v15") is None:
        conn.execute("""
            INSERT INTO patient_phones (patient_id, telephone, relation, is_whatsapp)
            SELECT id, telephone, 'Lui-même', 1
            FROM patients
            WHERE telephone IS NOT NULL AND TRIM(telephone) != ''
        """)
        _meta_set(conn, "patient_phones_backfill_v15")

    # v16 : messages WhatsApp personnalisés par catégorie de document
    if not _column_exists(conn, "categories", "whatsapp_message"):
        conn.execute("ALTER TABLE categories ADD COLUMN whatsapp_message TEXT")

    if not _column_exists(conn, "prestataires", "type"):
        conn.execute("ALTER TABLE prestataires ADD COLUMN type TEXT")

    if not _column_exists(conn, "prestataires", "contact_firstname"):
        conn.execute("ALTER TABLE prestataires ADD COLUMN contact_firstname TEXT DEFAULT ''")

    if not _column_exists(conn, "prestataires", "contact_lastname"):
        conn.execute("ALTER TABLE prestataires ADD COLUMN contact_lastname TEXT DEFAULT ''")

    if _meta_get(conn, "prestataires_type_backfill_v19") is None:
        conn.execute("""
            UPDATE prestataires SET type = 'prothesiste'
            WHERE nom LIKE '%LABORATOIRE%'
               OR nom LIKE '%DIGITAL DENTAL%'
               OR nom LIKE '%PROSTHODONTIC%'
        """)
        conn.execute("""
            UPDATE prestataires SET type = 'fournisseur'
            WHERE nom LIKE '%OSSTEM%'
               OR nom LIKE '%PROMOSCIENCES%'
               OR nom LIKE '%AL HAYET%'
               OR nom LIKE '%OCG%'
               OR (nom LIKE '%DENTAL CONCEPT%' AND (nom LIKE '%implant%' OR nom LIKE '%OS%'))
        """)
        conn.execute("""
            UPDATE prestataires SET type = 'maintenance'
            WHERE nom LIKE '%DENTAL CONCEPT%' AND nom LIKE '%SAV%'
        """)
        conn.execute("""
            UPDATE prestataires SET type = 'autre'
            WHERE nom LIKE '%BANQUE%'
               OR nom LIKE '%INVESTISSEMENT%'
               OR nom LIKE '%ENDODONTISTE%'
               OR nom LIKE '%ASSISTANTE%'
               OR nom LIKE '%NETTOYAGE%'
               OR nom = 'M'
        """)
        _meta_set(conn, "prestataires_type_backfill_v19")

    # v17 : table des rappels datés (alertes internes + messages patients WhatsApp).
    # La table est entièrement créée par _SCHEMA (CREATE TABLE IF NOT EXISTS).
    # Le bump SCHEMA_VERSION 16 -> 17 déclenche le snapshot pré-migration dans
    # connect() pour toute base ouverte en v16.
    # Aucune colonne/table existante modifiée (migration purement additive).

    # v20 : renommage technique en anglais commandes_empreintes -> prosthetic_orders + référence lisible
    if _table_exists(conn, "commandes_empreintes") and not _table_exists(conn, "prosthetic_orders"):
        conn.execute("ALTER TABLE commandes_empreintes RENAME TO prosthetic_orders")

    if not _column_exists(conn, "prosthetic_orders", "reference"):
        conn.execute("ALTER TABLE prosthetic_orders ADD COLUMN reference TEXT")
        conn.execute("UPDATE prosthetic_orders SET reference = 'EMP-' || printf('%04d', id) WHERE reference IS NULL OR reference = ''")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_prosthetic_orders_reference ON prosthetic_orders(reference)")

    # v22 : passage des valeurs de statut en anglais (rule English naming DB)
    conn.execute("UPDATE prosthetic_orders SET statut = 'ordered' WHERE statut = 'commandee'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'armature_fitted' WHERE statut = 'essayage_armature'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'biscuit_fitted' WHERE statut = 'essayage_biscuit'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'in_retouch' WHERE statut = 'en_retouche'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'delivered' WHERE statut = 'livree'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'fitted' WHERE statut = 'posee'")
    conn.execute("UPDATE prosthetic_orders SET statut = 'cancelled' WHERE statut = 'annulee'")


def _set_version(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES ('schema_version', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (str(SCHEMA_VERSION),),
    )
