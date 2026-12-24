from __future__ import annotations

from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel

from crm import repo, server as core

router = APIRouter(prefix="/api/commandes-empreintes", tags=["commandes-empreintes"])


class CommandeEmpreinteOut(BaseModel):
    id: int
    patient_id: int
    prestataire_id: int
    depense_id: Optional[int] = None
    type_workflow: str
    statut: str
    date_empreinte: str
    delai_jours: int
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
    prix_prestataire: float = 0.0
    lien_3shape: Optional[str] = None
    notes: Optional[str] = None
    reference: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    patient_nom: Optional[str] = None
    patient_prenom: Optional[str] = None
    prestataire_nom: Optional[str] = None
    prestation_ids: list[int] = []


class CommandeEmpreinteListOut(BaseModel):
    items: list[CommandeEmpreinteOut]
    total: int


ProstheticOrderOut = CommandeEmpreinteOut
ProstheticOrderListOut = CommandeEmpreinteListOut


class CommandeEmpreinteIn(BaseModel):
    patient_id: int
    prestataire_id: int
    nature_travail: str
    date_empreinte: str
    delai_jours: int = 7
    type_workflow: str = "simple"
    date_livraison_estimee: Optional[str] = None
    marque_implant: Optional[str] = None
    materiau: Optional[str] = None
    teinte: Optional[str] = None
    dents: Optional[str] = None
    prix_prestataire: float = 0.0
    lien_3shape: Optional[str] = None
    notes: Optional[str] = None
    prestation_ids: Optional[list[int]] = None


class StatutUpdateIn(BaseModel):
    statut: str
    motif_retouche: Optional[str] = None
    delai_retouche_jours: Optional[int] = None


class BulkStatutIn(BaseModel):
    ids: list[int]
    statut: str


class BulkStatutOut(BaseModel):
    count: int


class LabStatOut(BaseModel):
    prestataire_id: int
    prestataire_nom: str
    total_commandes: int
    total_livrees: int
    taux_ponctualite: float
    delai_moyen_reel: float
    taux_retouche: float
    total_engage: float
    score_qualite: float = 100.0



class LabStatsListOut(BaseModel):
    items: list[LabStatOut]


@router.get("", response_model=CommandeEmpreinteListOut)
def list_commandes(
    patient_id: Optional[int] = None,
    prestataire_id: Optional[int] = None,
    statut: Optional[str] = None,
    q: Optional[str] = None,
    date_debut: Optional[str] = None,
    date_fin: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> CommandeEmpreinteListOut:
    with core.db() as conn:
        items = repo.list_commandes_empreintes(
            conn,
            patient_id=patient_id,
            prestataire_id=prestataire_id,
            statut=statut,
            q=q,
            date_debut=date_debut,
            date_fin=date_fin,
            limit=limit,
            offset=offset,
        )
        total = repo.count_commandes_empreintes(
            conn,
            patient_id=patient_id,
            prestataire_id=prestataire_id,
            statut=statut,
            q=q,
            date_debut=date_debut,
            date_fin=date_fin,
        )
    return CommandeEmpreinteListOut(
        items=[CommandeEmpreinteOut(**it.__dict__) for it in items],
        total=total,
    )


@router.get("/stats-prestataires", response_model=LabStatsListOut)
def get_stats_prestataires() -> LabStatsListOut:
    with core.db() as conn:
        stats = repo.get_prestataires_stats(conn)
    return LabStatsListOut(items=[LabStatOut(**s) for s in stats])


@router.get("/{commande_id}", response_model=CommandeEmpreinteOut)
def get_commande(commande_id: int) -> CommandeEmpreinteOut:
    with core.db() as conn:
        item = repo.get_commande_empreinte(conn, commande_id)
        if not item:
            raise core.ApiError(core.ERR_NOT_FOUND, "Commande introuvable", status=404)
    return CommandeEmpreinteOut(**item.__dict__)


@router.post("", response_model=CommandeEmpreinteOut)
def create_commande(body: CommandeEmpreinteIn) -> CommandeEmpreinteOut:
    with core.db() as conn:
        item = repo.create_commande_empreinte(
            conn,
            patient_id=body.patient_id,
            prestataire_id=body.prestataire_id,
            nature_travail=body.nature_travail,
            date_empreinte=body.date_empreinte,
            delai_jours=body.delai_jours,
            type_workflow=body.type_workflow,
            marque_implant=body.marque_implant,
            materiau=body.materiau,
            teinte=body.teinte,
            dents=body.dents,
            prix_prestataire=body.prix_prestataire,
            lien_3shape=body.lien_3shape,
            notes=body.notes,
            date_livraison_estimee=body.date_livraison_estimee,
            prestation_ids=body.prestation_ids,
        )
    return CommandeEmpreinteOut(**item.__dict__)


@router.put("/{commande_id}", response_model=CommandeEmpreinteOut)
def update_commande(commande_id: int, body: CommandeEmpreinteIn) -> CommandeEmpreinteOut:
    with core.db() as conn:
        try:
            item = repo.update_commande_empreinte(
                conn,
                commande_id=commande_id,
                patient_id=body.patient_id,
                prestataire_id=body.prestataire_id,
                nature_travail=body.nature_travail,
                date_empreinte=body.date_empreinte,
                delai_jours=body.delai_jours,
                type_workflow=body.type_workflow,
                date_livraison_estimee=body.date_livraison_estimee,
                marque_implant=body.marque_implant,
                materiau=body.materiau,
                teinte=body.teinte,
                dents=body.dents,
                prix_prestataire=body.prix_prestataire,
                lien_3shape=body.lien_3shape,
                notes=body.notes,
                prestation_ids=body.prestation_ids,
            )
        except ValueError as e:
            raise core.ApiError(core.ERR_NOT_FOUND, str(e), status=404)
    return CommandeEmpreinteOut(**item.__dict__)


@router.put("/{commande_id}/statut", response_model=CommandeEmpreinteOut)
def update_commande_statut(commande_id: int, body: StatutUpdateIn) -> CommandeEmpreinteOut:
    with core.db() as conn:
        try:
            item = repo.update_commande_empreinte_statut(
                conn,
                commande_id=commande_id,
                statut=body.statut,
                motif_retouche=body.motif_retouche,
                delai_retouche_jours=body.delai_retouche_jours,
            )
        except ValueError as e:
            raise core.ApiError(core.ERR_NOT_FOUND, str(e), status=404)
    return CommandeEmpreinteOut(**item.__dict__)


@router.post("/bulk-statut", response_model=BulkStatutOut)
def bulk_update_statut(body: BulkStatutIn) -> BulkStatutOut:
    with core.db() as conn:
        count = repo.bulk_update_commandes_empreintes_statut(conn, body.ids, body.statut)
    return BulkStatutOut(count=count)


@router.delete("/{commande_id}", response_model=core.OkOut)
def delete_commande(commande_id: int) -> core.OkOut:
    with core.db() as conn:
        ok = repo.delete_commande_empreinte(conn, commande_id)
        if not ok:
            raise core.ApiError(core.ERR_NOT_FOUND, "Commande introuvable", status=404)
    return core.OkOut()
