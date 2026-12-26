BEGIN TRANSACTION;
CREATE TABLE actes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    libelle       TEXT NOT NULL,
    slug_libelle  TEXT NOT NULL,
    prix          REAL NOT NULL DEFAULT 0,
    code          TEXT,
    actif         INTEGER NOT NULL DEFAULT 1,
    sort_order    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
, categorie TEXT);
INSERT INTO "actes" VALUES(1,'libelle é''à 1','slug_libelle é''à 1',100.125,'code é''à 1',1,1,'created_at é''à 1','categorie é''à 1');
INSERT INTO "actes" VALUES(2,'libelle é''à 2','slug_libelle é''à 2',200.25,'code é''à 2',0,0,'created_at é''à 2','categorie é''à 2');
CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL DEFAULT (datetime('now')),
    action      TEXT NOT NULL,
    detail      TEXT,
    patient_id  INTEGER
);
INSERT INTO "audit_log" VALUES(1,'ts é''à 1','action é''à 1','detail é''à 1',1);
INSERT INTO "audit_log" VALUES(2,'ts é''à 2','action é''à 2','detail é''à 2',0);
CREATE TABLE categories (
    nom              TEXT PRIMARY KEY,
    couleur          TEXT,
    icone            TEXT,
    sort_order       INTEGER NOT NULL DEFAULT 0,
    whatsapp_message TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "categories" VALUES('nom é''à 1','couleur é''à 1','icone é''à 1',1,'whatsapp_message é''à 1','created_at é''à 1');
INSERT INTO "categories" VALUES('nom é''à 2','couleur é''à 2','icone é''à 2',0,'whatsapp_message é''à 2','created_at é''à 2');
CREATE TABLE depense_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    depense_id      INTEGER NOT NULL REFERENCES depenses(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    motif           TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "depense_reglements" VALUES(1,1,100.125,'mode é''à 1','motif é''à 1','date_reglement é''à 1','created_at é''à 1');
INSERT INTO "depense_reglements" VALUES(2,2,200.25,'mode é''à 2','motif é''à 2','date_reglement é''à 2','created_at é''à 2');
CREATE TABLE depenses (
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
INSERT INTO "depenses" VALUES(1,1,1,100.125,100.125,'statut é''à 1','mode é''à 1','motif é''à 1','date_echeance é''à 1','date_paiement é''à 1','libelle é''à 1','notes é''à 1','created_at é''à 1');
INSERT INTO "depenses" VALUES(2,2,2,200.25,200.25,'statut é''à 2','mode é''à 2','motif é''à 2','date_echeance é''à 2','date_paiement é''à 2','libelle é''à 2','notes é''à 2','created_at é''à 2');
CREATE TABLE documents (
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
, variables TEXT, mailjet_opened_at TEXT, mailjet_clicked_at TEXT, categorie TEXT);
INSERT INTO "documents" VALUES(1,1,'type é''à 1','template é''à 1','acte é''à 1',100.125,'acte_date é''à 1','file_path é''à 1','output_format é''à 1','statut é''à 1','date_generation é''à 1','date_envoi é''à 1','email é''à 1','mailjet_message_id é''à 1','mailjet_status é''à 1','date_refresh_status é''à 1','message_erreur é''à 1','whatsapp_message_id é''à 1','whatsapp_status é''à 1','whatsapp_date_envoi é''à 1','whatsapp_date_refresh é''à 1','created_at é''à 1','variables é''à 1','mailjet_opened_at é''à 1','mailjet_clicked_at é''à 1','categorie é''à 1');
INSERT INTO "documents" VALUES(2,2,'type é''à 2','template é''à 2','acte é''à 2',200.25,'acte_date é''à 2','file_path é''à 2','output_format é''à 2','statut é''à 2','date_generation é''à 2','date_envoi é''à 2','email é''à 2','mailjet_message_id é''à 2','mailjet_status é''à 2','date_refresh_status é''à 2','message_erreur é''à 2','whatsapp_message_id é''à 2','whatsapp_status é''à 2','whatsapp_date_envoi é''à 2','whatsapp_date_refresh é''à 2','created_at é''à 2','variables é''à 2','mailjet_opened_at é''à 2','mailjet_clicked_at é''à 2','categorie é''à 2');
CREATE TABLE factures (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prestataire_id  INTEGER NOT NULL REFERENCES prestataires(id) ON DELETE CASCADE,
    fichier         TEXT NOT NULL,
    nom_original    TEXT,
    montant         REAL,
    libelle         TEXT,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "factures" VALUES(1,1,'fichier é''à 1','nom_original é''à 1',100.125,'libelle é''à 1','notes é''à 1','created_at é''à 1');
INSERT INTO "factures" VALUES(2,2,'fichier é''à 2','nom_original é''à 2',200.25,'libelle é''à 2','notes é''à 2','created_at é''à 2');
CREATE TABLE job_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id       INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    patient_id   INTEGER,
    document_id  INTEGER,
    statut       TEXT NOT NULL,              -- ok | skip | erreur
    message      TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "job_items" VALUES(1,1,1,1,'statut é''à 1','message é''à 1','created_at é''à 1');
INSERT INTO "job_items" VALUES(2,2,0,0,'statut é''à 2','message é''à 2','created_at é''à 2');
CREATE TABLE jobs (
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
INSERT INTO "jobs" VALUES(1,'kind é''à 1','doc_type é''à 1','statut é''à 1',1,1,1,1,1,'params é''à 1','created_at é''à 1','finished_at é''à 1');
INSERT INTO "jobs" VALUES(2,'kind é''à 2','doc_type é''à 2','statut é''à 2',0,0,0,0,0,'params é''à 2','created_at é''à 2','finished_at é''à 2');
CREATE TABLE mail_templates (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    name                 TEXT NOT NULL,
    mailjet_template_id  INTEGER NOT NULL,
    is_default           INTEGER NOT NULL DEFAULT 0,
    created_at           TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "mail_templates" VALUES(1,'name é''à 1',1,1,'created_at é''à 1');
INSERT INTO "mail_templates" VALUES(2,'name é''à 2',0,0,'created_at é''à 2');
CREATE TABLE meta (
    key    TEXT PRIMARY KEY,
    value  TEXT
);
INSERT INTO "meta" VALUES('reglements_backfill_v7','1');
INSERT INTO "meta" VALUES('paiements_reglements_backfill_v12','1');
INSERT INTO "meta" VALUES('patient_phones_backfill_v15','1');
INSERT INTO "meta" VALUES('prestataires_type_backfill_v19','1');
INSERT INTO "meta" VALUES('schema_version','22');
INSERT INTO "meta" VALUES('printer_name','Imprimante é');
CREATE TABLE paiement_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    paiement_id     INTEGER NOT NULL REFERENCES paiements(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "paiement_reglements" VALUES(1,1,100.125,'mode é''à 1','date_reglement é''à 1','created_at é''à 1');
INSERT INTO "paiement_reglements" VALUES(2,2,200.25,'mode é''à 2','date_reglement é''à 2','created_at é''à 2');
CREATE TABLE paiements (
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
INSERT INTO "paiements" VALUES(1,1,1,100.125,100.125,'encaisse','mode é''à 1','date_echeance é''à 1','date_encaissement é''à 1','notes é''à 1','created_at é''à 1');
INSERT INTO "paiements" VALUES(2,2,2,200.25,200.25,'statut é''à 2','mode é''à 2','date_echeance é''à 2','date_encaissement é''à 2','notes é''à 2','created_at é''à 2');
CREATE TABLE patient_phones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id      INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    telephone       TEXT NOT NULL,
    relation        TEXT NOT NULL,
    is_whatsapp     INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "patient_phones" VALUES(1,1,'telephone é''à 1','relation é''à 1',1,'created_at é''à 1','updated_at é''à 1');
INSERT INTO "patient_phones" VALUES(2,2,'telephone é''à 2','relation é''à 2',0,'created_at é''à 2','updated_at é''à 2');
CREATE TABLE patients (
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
INSERT INTO "patients" VALUES(1,'nom é''à 1','prenom é''à 1','slug_nom é''à 1','slug_prenom é''à 1','date_naissance é''à 1','email é''à 1','telephone é''à 1','adresse é''à 1','notes é''à 1','created_at é''à 1','updated_at é''à 1');
INSERT INTO "patients" VALUES(2,'nom é''à 2','prenom é''à 2','slug_nom é''à 2','slug_prenom é''à 2','date_naissance é''à 2','email é''à 2','telephone é''à 2','adresse é''à 2','notes é''à 2','created_at é''à 2','updated_at é''à 2');
CREATE TABLE plans_traitement (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id  INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    titre       TEXT NOT NULL,
    notes       TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "plans_traitement" VALUES(1,1,'titre é''à 1','notes é''à 1','created_at é''à 1');
INSERT INTO "plans_traitement" VALUES(2,2,'titre é''à 2','notes é''à 2','created_at é''à 2');
CREATE TABLE prestataires (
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
INSERT INTO "prestataires" VALUES(1,'nom é''à 1','prenom é''à 1','contact_firstname é''à 1','contact_lastname é''à 1','type é''à 1','slug_nom é''à 1','slug_prenom é''à 1','email é''à 1','telephone é''à 1','adresse é''à 1','notes é''à 1','created_at é''à 1','updated_at é''à 1');
INSERT INTO "prestataires" VALUES(2,'nom é''à 2','prenom é''à 2','contact_firstname é''à 2','contact_lastname é''à 2','type é''à 2','slug_nom é''à 2','slug_prenom é''à 2','email é''à 2','telephone é''à 2','adresse é''à 2','notes é''à 2','created_at é''à 2','updated_at é''à 2');
CREATE TABLE prestation_reglements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prestation_id   INTEGER NOT NULL REFERENCES prestations(id) ON DELETE CASCADE,
    montant         REAL NOT NULL,
    mode            TEXT,
    date_reglement  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "prestation_reglements" VALUES(1,1,100.125,'mode é''à 1','date_reglement é''à 1','created_at é''à 1');
INSERT INTO "prestation_reglements" VALUES(2,2,200.25,'mode é''à 2','date_reglement é''à 2','created_at é''à 2');
CREATE TABLE prestations (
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
INSERT INTO "prestations" VALUES(1,1,1,1,'libelle é''à 1',100.125,100.125,'statut é''à 1','date_acte é''à 1','dents é''à 1','note é''à 1',1,'created_at é''à 1');
INSERT INTO "prestations" VALUES(2,2,2,0,'libelle é''à 2',200.25,200.25,'statut é''à 2','date_acte é''à 2','dents é''à 2','note é''à 2',0,'created_at é''à 2');
CREATE TABLE prosthetic_order_prestations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL REFERENCES prosthetic_orders(id) ON DELETE CASCADE,
    prestation_id  INTEGER NOT NULL REFERENCES prestations(id) ON DELETE CASCADE,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "prosthetic_order_prestations" VALUES(1,1,1,'created_at é''à 1');
INSERT INTO "prosthetic_order_prestations" VALUES(2,2,2,'created_at é''à 2');
CREATE TABLE prosthetic_orders (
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
INSERT INTO "prosthetic_orders" VALUES(1,1,1,1,'reference é''à 1','type_workflow é''à 1','statut é''à 1','date_empreinte é''à 1',1,'date_livraison_estimee é''à 1','date_livraison_reelle é''à 1','date_pose é''à 1','motif_retouche é''à 1','date_renvoi_labo é''à 1','nature_travail é''à 1','marque_implant é''à 1','materiau é''à 1','teinte é''à 1','dents é''à 1',100.125,'lien_3shape é''à 1','notes é''à 1','created_at é''à 1','updated_at é''à 1');
INSERT INTO "prosthetic_orders" VALUES(2,2,2,2,'reference é''à 2','type_workflow é''à 2','statut é''à 2','date_empreinte é''à 2',0,'date_livraison_estimee é''à 2','date_livraison_reelle é''à 2','date_pose é''à 2','motif_retouche é''à 2','date_renvoi_labo é''à 2','nature_travail é''à 2','marque_implant é''à 2','materiau é''à 2','teinte é''à 2','dents é''à 2',200.25,'lien_3shape é''à 2','notes é''à 2','created_at é''à 2','updated_at é''à 2');
CREATE TABLE rappels (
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
INSERT INTO "rappels" VALUES(1,'type é''à 1',1,1,'titre é''à 1','message é''à 1','echeance é''à 1','etat é''à 1',1,'created_at é''à 1','notified_at é''à 1','sent_at é''à 1');
INSERT INTO "rappels" VALUES(2,'type é''à 2',2,2,'titre é''à 2','message é''à 2','echeance é''à 2','etat é''à 2',0,'created_at é''à 2','notified_at é''à 2','sent_at é''à 2');
CREATE TABLE template_fields (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name  TEXT NOT NULL,
    tag            TEXT NOT NULL,
    label          TEXT,
    type           TEXT NOT NULL DEFAULT 'text',
    default_value  TEXT,
    sort_order     INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "template_fields" VALUES(1,'template_name é''à 1','tag é''à 1','label é''à 1','type é''à 1','default_value é''à 1',1);
INSERT INTO "template_fields" VALUES(2,'template_name é''à 2','tag é''à 2','label é''à 2','type é''à 2','default_value é''à 2',0);
CREATE TABLE template_meta (
    template_name  TEXT PRIMARY KEY,
    categorie      TEXT,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO "template_meta" VALUES('template_name é''à 1','categorie é''à 1','created_at é''à 1');
INSERT INTO "template_meta" VALUES('template_name é''à 2','categorie é''à 2','created_at é''à 2');
CREATE INDEX idx_patients_slug ON patients(slug_nom, slug_prenom);
CREATE INDEX idx_documents_patient ON documents(patient_id);
CREATE INDEX idx_paiements_patient ON paiements(patient_id);
CREATE INDEX idx_paiement_reglements_paiement ON paiement_reglements(paiement_id);
CREATE INDEX idx_paiement_reglements_date ON paiement_reglements(date_reglement);
CREATE INDEX idx_template_fields_name ON template_fields(template_name);
CREATE INDEX idx_job_items_job ON job_items(job_id);
CREATE INDEX idx_audit_ts ON audit_log(ts);
CREATE INDEX idx_prestataires_slug ON prestataires(slug_nom, slug_prenom);
CREATE INDEX idx_factures_prestataire ON factures(prestataire_id);
CREATE INDEX idx_depenses_prestataire ON depenses(prestataire_id);
CREATE INDEX idx_depense_reglements_depense ON depense_reglements(depense_id);
CREATE INDEX idx_depense_reglements_date ON depense_reglements(date_reglement);
CREATE INDEX idx_actes_slug ON actes(slug_libelle);
CREATE INDEX idx_actes_actif ON actes(actif);
CREATE INDEX idx_plans_patient ON plans_traitement(patient_id);
CREATE INDEX idx_prestations_patient ON prestations(patient_id);
CREATE INDEX idx_prestations_plan ON prestations(plan_id);
CREATE INDEX idx_prestation_reglements_prestation ON prestation_reglements(prestation_id);
CREATE INDEX idx_prestation_reglements_date ON prestation_reglements(date_reglement);
CREATE INDEX idx_patient_phones_patient ON patient_phones(patient_id);
CREATE INDEX idx_rappels_patient ON rappels(patient_id);
CREATE INDEX idx_rappels_etat ON rappels(etat, echeance);
CREATE INDEX idx_rappels_echeance ON rappels(echeance);
CREATE INDEX idx_prosthetic_orders_patient ON prosthetic_orders(patient_id);
CREATE INDEX idx_prosthetic_orders_prestataire ON prosthetic_orders(prestataire_id);
CREATE INDEX idx_prosthetic_orders_statut ON prosthetic_orders(statut);
CREATE INDEX idx_prosthetic_order_prestations_order ON prosthetic_order_prestations(order_id);
CREATE INDEX idx_prosthetic_order_prestations_prestation ON prosthetic_order_prestations(prestation_id);
CREATE INDEX idx_audit_patient ON audit_log(patient_id, id DESC);
CREATE INDEX idx_prosthetic_orders_reference ON prosthetic_orders(reference);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('depense_reglements',2);
INSERT INTO "sqlite_sequence" VALUES('paiement_reglements',2);
INSERT INTO "sqlite_sequence" VALUES('patient_phones',2);
INSERT INTO "sqlite_sequence" VALUES('patients',2);
INSERT INTO "sqlite_sequence" VALUES('documents',2);
INSERT INTO "sqlite_sequence" VALUES('paiements',2);
INSERT INTO "sqlite_sequence" VALUES('mail_templates',2);
INSERT INTO "sqlite_sequence" VALUES('template_fields',2);
INSERT INTO "sqlite_sequence" VALUES('jobs',2);
INSERT INTO "sqlite_sequence" VALUES('job_items',2);
INSERT INTO "sqlite_sequence" VALUES('audit_log',2);
INSERT INTO "sqlite_sequence" VALUES('prestataires',2);
INSERT INTO "sqlite_sequence" VALUES('factures',2);
INSERT INTO "sqlite_sequence" VALUES('depenses',2);
INSERT INTO "sqlite_sequence" VALUES('actes',2);
INSERT INTO "sqlite_sequence" VALUES('plans_traitement',2);
INSERT INTO "sqlite_sequence" VALUES('prestations',2);
INSERT INTO "sqlite_sequence" VALUES('prestation_reglements',2);
INSERT INTO "sqlite_sequence" VALUES('rappels',2);
INSERT INTO "sqlite_sequence" VALUES('prosthetic_orders',2);
INSERT INTO "sqlite_sequence" VALUES('prosthetic_order_prestations',2);
COMMIT;
