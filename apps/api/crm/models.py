from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Patient(SQLModel, table=True):
    __tablename__ = "patients"

    id: Optional[int] = Field(default=None, primary_key=True)
    nom: str
    prenom: str
    slug_nom: str
    slug_prenom: str
    date_naissance: Optional[str] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)
    updated_at: str = Field(default_factory=_now_str)


class Document(SQLModel, table=True):
    __tablename__ = "documents"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    type: str
    template: Optional[str] = None
    acte: Optional[str] = None
    montant: Optional[float] = None
    acte_date: Optional[str] = None
    file_path: Optional[str] = None
    output_format: str = Field(default="jpg")
    statut: str = Field(default="genere")
    date_generation: Optional[str] = None
    date_envoi: Optional[str] = None
    email: Optional[str] = None
    mailjet_message_id: Optional[str] = None
    mailjet_status: Optional[str] = None
    date_refresh_status: Optional[str] = None
    message_erreur: Optional[str] = None
    whatsapp_message_id: Optional[str] = None
    whatsapp_status: Optional[str] = None
    whatsapp_date_envoi: Optional[str] = None
    whatsapp_date_refresh: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)
    categorie: Optional[str] = None
    variables: Optional[str] = None
    mailjet_opened_at: Optional[str] = None
    mailjet_clicked_at: Optional[str] = None


class Paiement(SQLModel, table=True):
    __tablename__ = "paiements"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    document_id: Optional[int] = Field(default=None, foreign_key="documents.id")
    montant: float = Field(default=0.0)
    montant_regle: float = Field(default=0.0)
    statut: str = Field(default="en_attente")
    mode: Optional[str] = None
    date_echeance: Optional[str] = None
    date_encaissement: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class PaiementReglement(SQLModel, table=True):
    __tablename__ = "paiement_reglements"

    id: Optional[int] = Field(default=None, primary_key=True)
    paiement_id: int = Field(foreign_key="paiements.id")
    montant: float
    mode: Optional[str] = None
    date_reglement: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class MailTemplate(SQLModel, table=True):
    __tablename__ = "mail_templates"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    mailjet_template_id: int
    is_default: int = Field(default=0)
    created_at: str = Field(default_factory=_now_str)


class TemplateField(SQLModel, table=True):
    __tablename__ = "template_fields"

    id: Optional[int] = Field(default=None, primary_key=True)
    template_name: str
    tag: str
    label: Optional[str] = None
    type: str = Field(default="text")
    default_value: Optional[str] = None
    sort_order: int = Field(default=0)


class Job(SQLModel, table=True):
    __tablename__ = "jobs"

    id: Optional[int] = Field(default=None, primary_key=True)
    kind: str
    doc_type: str
    statut: str = Field(default="en_cours")
    total: int = Field(default=0)
    done: int = Field(default=0)
    ok: int = Field(default=0)
    skipped: int = Field(default=0)
    errors: int = Field(default=0)
    params: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)
    finished_at: Optional[str] = None


class JobItem(SQLModel, table=True):
    __tablename__ = "job_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="jobs.id")
    patient_id: Optional[int] = None
    document_id: Optional[int] = None
    statut: str
    message: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_log"

    id: Optional[int] = Field(default=None, primary_key=True)
    ts: str = Field(default_factory=_now_str)
    action: str
    detail: Optional[str] = None
    patient_id: Optional[int] = None


class Meta(SQLModel, table=True):
    __tablename__ = "meta"

    key: str = Field(primary_key=True)
    value: Optional[str] = None


class Prestataire(SQLModel, table=True):
    __tablename__ = "prestataires"

    id: Optional[int] = Field(default=None, primary_key=True)
    nom: str
    prenom: str = Field(default="")
    contact_firstname: Optional[str] = Field(default="")
    contact_lastname: Optional[str] = Field(default="")
    type: Optional[str] = None
    slug_nom: str
    slug_prenom: str
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)
    updated_at: str = Field(default_factory=_now_str)


class Facture(SQLModel, table=True):
    __tablename__ = "factures"

    id: Optional[int] = Field(default=None, primary_key=True)
    prestataire_id: int = Field(foreign_key="prestataires.id")
    fichier: str
    nom_original: Optional[str] = None
    montant: Optional[float] = None
    libelle: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class Depense(SQLModel, table=True):
    __tablename__ = "depenses"

    id: Optional[int] = Field(default=None, primary_key=True)
    prestataire_id: int = Field(foreign_key="prestataires.id")
    facture_id: Optional[int] = Field(default=None, foreign_key="factures.id")
    montant: float = Field(default=0.0)
    montant_regle: float = Field(default=0.0)
    statut: str = Field(default="en_attente")
    mode: Optional[str] = None
    motif: Optional[str] = None
    date_echeance: Optional[str] = None
    date_paiement: Optional[str] = None
    libelle: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class DepenseReglement(SQLModel, table=True):
    __tablename__ = "depense_reglements"

    id: Optional[int] = Field(default=None, primary_key=True)
    depense_id: int = Field(foreign_key="depenses.id")
    montant: float
    mode: Optional[str] = None
    motif: Optional[str] = None
    date_reglement: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class TemplateMeta(SQLModel, table=True):
    __tablename__ = "template_meta"

    template_name: str = Field(primary_key=True)
    categorie: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class Category(SQLModel, table=True):
    __tablename__ = "categories"

    nom: str = Field(primary_key=True)
    couleur: Optional[str] = None
    icone: Optional[str] = None
    sort_order: int = Field(default=0)
    whatsapp_message: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class Acte(SQLModel, table=True):
    __tablename__ = "actes"

    id: Optional[int] = Field(default=None, primary_key=True)
    libelle: str
    slug_libelle: str
    prix: float = Field(default=0.0)
    code: Optional[str] = None
    actif: int = Field(default=1)
    sort_order: int = Field(default=0)
    created_at: str = Field(default_factory=_now_str)
    categorie: Optional[str] = None


class PlanTraitement(SQLModel, table=True):
    __tablename__ = "plans_traitement"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    titre: str
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class Prestation(SQLModel, table=True):
    __tablename__ = "prestations"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    plan_id: Optional[int] = Field(default=None, foreign_key="plans_traitement.id")
    acte_id: Optional[int] = None
    libelle: str
    montant: float = Field(default=0.0)
    montant_regle: float = Field(default=0.0)
    statut: str = Field(default="en_attente")
    date_acte: Optional[str] = None
    dents: Optional[str] = None
    note: Optional[str] = None
    sort_order: int = Field(default=0)
    created_at: str = Field(default_factory=_now_str)


class PrestationReglement(SQLModel, table=True):
    __tablename__ = "prestation_reglements"

    id: Optional[int] = Field(default=None, primary_key=True)
    prestation_id: int = Field(foreign_key="prestations.id")
    montant: float
    mode: Optional[str] = None
    date_reglement: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)


class PatientPhone(SQLModel, table=True):
    __tablename__ = "patient_phones"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    telephone: str
    relation: str
    is_whatsapp: int = Field(default=0)
    created_at: str = Field(default_factory=_now_str)
    updated_at: str = Field(default_factory=_now_str)


class Rappel(SQLModel, table=True):
    __tablename__ = "rappels"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str
    patient_id: Optional[int] = Field(default=None, foreign_key="patients.id")
    document_id: Optional[int] = Field(default=None, foreign_key="documents.id")
    titre: str
    message: Optional[str] = None
    echeance: str
    etat: str = Field(default="planifie")
    lu: int = Field(default=0)
    created_at: str = Field(default_factory=_now_str)
    notified_at: Optional[str] = None
    sent_at: Optional[str] = None


class ProstheticOrder(SQLModel, table=True):
    __tablename__ = "prosthetic_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    patient_id: int = Field(foreign_key="patients.id")
    prestataire_id: int = Field(foreign_key="prestataires.id")
    depense_id: Optional[int] = Field(default=None, foreign_key="depenses.id")
    reference: Optional[str] = None
    type_workflow: str = Field(default="simple")
    statut: str = Field(default="ordered")
    date_empreinte: str
    delai_jours: int = Field(default=7)
    date_livraison_estimee: str
    date_livraison_reelle: Optional[str] = None
    date_pose: Optional[str] = None
    motif_retouche: Optional[str] = None
    date_renvoi_labo: Optional[str] = None
    nature_travail: str
    marque_implant: Optional[str] = None
    materiau: Optional[str] = None
    teinte: Optional[str] = None
    dents: Optional[str] = None
    prix_prestataire: float = Field(default=0.0)
    lien_3shape: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=_now_str)
    updated_at: str = Field(default_factory=_now_str)


class ProstheticOrderPrestation(SQLModel, table=True):
    __tablename__ = "prosthetic_order_prestations"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="prosthetic_orders.id")
    prestation_id: int = Field(foreign_key="prestations.id")
    created_at: str = Field(default_factory=_now_str)

