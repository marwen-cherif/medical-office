"""Routeur Patients : liste/recherche/pagination, fiche, CRUD, anti-doublon.

Reutilise `crm/repo.py` sans le modifier. Les dates transitent en **ISO**
(`YYYY-MM-DD`) cote contrat (le frontend gere l'affichage FR).
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from crm import export_patients, repo, server as core

router = APIRouter(prefix="/api", tags=["patients"])


# --- Modeles (contrat OpenAPI) ------------------------------------------------


class PatientPhoneIn(BaseModel):
    id: Optional[int] = None
    telephone: str
    relation: str
    is_whatsapp: bool = False


class PatientPhoneOut(BaseModel):
    id: int
    patient_id: int
    telephone: str
    relation: str
    is_whatsapp: bool


class PatientOut(BaseModel):
    id: int
    nom: str
    prenom: str
    display: str
    date_naissance: Optional[str] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    notes: Optional[str] = None
    telephones: list[PatientPhoneOut] = []


class PatientIn(BaseModel):
    nom: str
    prenom: str
    date_naissance: Optional[str] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    notes: Optional[str] = None
    force: bool = False  # cree malgre un doublon detecte (confirmation utilisateur)
    telephones: list[PatientPhoneIn] = []


class PatientListOut(BaseModel):
    items: list[PatientOut]
    total: int


class PatientExportIn(BaseModel):
    search: str = ""
    filtre: str = "tous"


class PatientExportOut(BaseModel):
    path: str
    count: int


class SoldeOut(BaseModel):
    du: float
    encaisse: float
    reste: float


class PatientDetailOut(BaseModel):
    patient: PatientOut
    solde: SoldeOut
    nb_documents: int
    nb_encaissements: int
    has_sent: bool
    nb_actes_a_regler: int
    total_a_regler: float


class MatchOut(BaseModel):
    matches: list[PatientOut]


class DuplicateWarning(BaseModel):
    duplicate: bool
    match: Optional[PatientOut] = None


# --- Serialisation ------------------------------------------------------------


def patient_out(p: repo.Patient) -> PatientOut:
    return PatientOut(
        id=p.id,
        nom=p.nom,
        prenom=p.prenom,
        display=p.display,
        date_naissance=p.date_naissance,
        email=p.email,
        telephone=p.telephone,
        adresse=p.adresse,
        notes=p.notes,
        telephones=[
            PatientPhoneOut(
                id=ph.id,
                patient_id=ph.patient_id,
                telephone=ph.telephone,
                relation=ph.relation,
                is_whatsapp=ph.is_whatsapp,
            )
            for ph in getattr(p, "telephones", [])
        ],
    )


def _to_patient(body: PatientIn, patient_id: Optional[int] = None) -> repo.Patient:
    p = repo.Patient(
        id=patient_id,
        nom=body.nom.strip(),
        prenom=(body.prenom or "").strip(),
        date_naissance=body.date_naissance or None,
        email=body.email or None,
        telephone=body.telephone or None,
        adresse=body.adresse or None,
        notes=body.notes or None,
    )
    p.telephones = [
        repo.PatientPhone(
            id=ph.id,
            patient_id=patient_id or 0,
            telephone=ph.telephone,
            relation=ph.relation,
            is_whatsapp=ph.is_whatsapp,
        )
        for ph in body.telephones
    ]
    return p


# --- Routes -------------------------------------------------------------------


@router.get("/patients", response_model=PatientListOut)
def patients_list(
    search: str = "", filtre: str = "tous", limit: Optional[int] = 20, offset: int = 0
) -> PatientListOut:
    with core.db() as conn:
        items = repo.list_patients(
            conn, search=search, filtre=filtre, limit=limit, offset=offset
        )
        total = repo.count_patients(conn, search=search, filtre=filtre)
    return PatientListOut(items=[patient_out(p) for p in items], total=total)


@router.post("/patients/export", response_model=PatientExportOut)
def patients_export(body: PatientExportIn) -> PatientExportOut:
    """Exporte la liste filtree en .xlsx sur le poste, puis ouvre le fichier
    (meme modele « cote serveur » que l'export du referentiel d'actes)."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = core.documents_dir() / "exports" / f"patients_{stamp}.xlsx"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with core.db() as conn:
            count = export_patients.export_patients(
                path, conn, search=body.search, filtre=body.filtre
            )
    except RuntimeError as exc:
        raise core.ApiError(core.ERR_XLSX, str(exc), status=400)
    except OSError as exc:
        raise core.ApiError(
            core.ERR_XLSX,
            f"Impossible d'écrire le fichier d'export : {exc}",
            status=400,
        )
    except Exception as exc:  # noqa: BLE001
        raise core._err_from_engine(exc)
    try:  # best-effort : le fichier est ecrit meme si Excel ne s'ouvre pas
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    return PatientExportOut(path=str(path), count=count)


@router.get("/patients/{patient_id}", response_model=PatientDetailOut)
def patient_detail(patient_id: int) -> PatientDetailOut:
    with core.db() as conn:
        p = repo.get_patient(conn, patient_id)
        if p is None:
            raise core.ApiError(
                core.ERR_NOT_FOUND, f"Patient introuvable : {patient_id}", status=404
            )
        du, enc, reste = repo.solde_patient(conn, patient_id)
        nb_docs = repo.count_documents_for_patient(conn, patient_id)
        nb_enc = repo.count_encaissements_patient(conn, patient_id)
        has_sent = repo.patient_has_sent_document(conn, patient_id)
        a_regler = repo.list_prestations_a_regler(conn, patient_id)
    return PatientDetailOut(
        patient=patient_out(p),
        solde=SoldeOut(du=du, encaisse=enc, reste=reste),
        nb_documents=nb_docs,
        nb_encaissements=nb_enc,
        has_sent=has_sent,
        nb_actes_a_regler=len(a_regler),
        total_a_regler=sum(pr.reste for pr in a_regler),
    )


@router.post("/patients/match", response_model=MatchOut)
def patients_match(body: PatientIn) -> MatchOut:
    with core.db() as conn:
        matches = repo.find_matches(conn, body.nom, body.prenom)
    return MatchOut(matches=[patient_out(p) for p in matches])


@router.post(
    "/patients", response_model=PatientOut, responses={409: {"model": DuplicateWarning}}
)
def patients_create(body: PatientIn) -> PatientOut:
    if not (body.nom or "").strip() or not (body.prenom or "").strip():
        raise core.ApiError(
            core.ERR_VALIDATION, "Le nom et le prénom sont obligatoires.", status=400
        )
    try:
        with core.db() as conn:
            if not body.force:
                matches = repo.find_matches(conn, body.nom, body.prenom)
                if matches:
                    m = matches[0]
                    raise core.ApiError(
                        "DUPLICATE_PATIENT",
                        f"Un patient « {m.display} » (#{m.id}) existe déjà.",
                        status=409,
                    )
            p = repo.create_patient(conn, _to_patient(body))
            repo.log_audit(conn, "fiche_creee", {"display": p.display}, patient_id=p.id)
        return patient_out(p)
    except core.ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise core._err_from_engine(exc)


@router.put("/patients/{patient_id}", response_model=PatientOut)
def patients_update(patient_id: int, body: PatientIn) -> PatientOut:
    try:
        with core.db() as conn:
            existing = repo.get_patient(conn, patient_id)
            if existing is None:
                raise core.ApiError(
                    core.ERR_NOT_FOUND,
                    f"Patient introuvable : {patient_id}",
                    status=404,
                )
            p = _to_patient(body, patient_id)
            changed = repo.update_patient(conn, p)
            repo.log_audit(
                conn, "fiche_modifiee", {"champs": changed}, patient_id=patient_id
            )
            p = repo.get_patient(conn, patient_id)
        return patient_out(p)
    except core.ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise core._err_from_engine(exc)
