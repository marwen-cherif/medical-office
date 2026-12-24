import pytest
from httpx import ASGITransport, AsyncClient

from crm import repo
from crm.server import app


@pytest.mark.asyncio
async def test_commandes_empreintes_lifecycle(test_db):
    patient = repo.create_patient(
        test_db,
        repo.Patient(id=None, nom="DUPONT", prenom="Jean"),
    )
    prestataire = repo.create_prestataire(
        test_db,
        repo.Prestataire(id=None, nom="Labo Dentaire Direct", prenom="", type="prothesiste"),
    )
    test_db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}

        res_feat = await client.get("/api/settings/features", headers=headers)
        assert res_feat.status_code == 200
        assert "commandes_empreintes_enabled" in res_feat.json()

        payload = {
            "patient_id": patient.id,
            "prestataire_id": prestataire.id,
            "nature_travail": "Couronne Zircone 16",
            "date_empreinte": "2026-07-20",
            "delai_jours": 7,
            "type_workflow": "simple",
            "prix_prestataire": 150.0,
            "dents": "16",
            "lien_3shape": "https://portal.3shapecommunicate.com/case/view/12345",
        }
        res_create = await client.post(
            "/api/commandes-empreintes", json=payload, headers=headers
        )
        assert res_create.status_code == 200
        cmd = res_create.json()
        assert cmd["id"] is not None
        assert cmd["reference"].startswith("EMP-")
        assert cmd["statut"] == "ordered"
        assert cmd["depense_id"] is not None
        cmd_id = cmd["id"]
        cmd_ref = cmd["reference"]

        # Verification de la depense liee au prestataire avec le contexte de commande
        res_depenses = await client.get(
            f"/api/prestataires/{prestataire.id}/depenses", headers=headers
        )
        assert res_depenses.status_code == 200
        depenses_items = res_depenses.json()["items"]
        assert len(depenses_items) == 1
        d_linked = depenses_items[0]
        assert d_linked["commande_id"] == cmd_id
        assert d_linked["commande_reference"] == cmd_ref
        assert d_linked["commande_patient_nom"] == "DUPONT"
        assert d_linked["commande_nature_travail"] == "Couronne Zircone 16"
        assert d_linked["commande_dents"] == "16"

        res_list = await client.get("/api/commandes-empreintes", headers=headers)
        assert res_list.status_code == 200
        data_list = res_list.json()
        assert data_list["total"] == 1
        assert data_list["items"][0]["lien_3shape"] == "https://portal.3shapecommunicate.com/case/view/12345"

        res_statut = await client.put(
            f"/api/commandes-empreintes/{cmd_id}/statut",
            json={"statut": "delivered"},
            headers=headers,
        )
        assert res_statut.status_code == 200
        assert res_statut.json()["statut"] == "delivered"
        assert res_statut.json()["date_livraison_reelle"] is not None

        res_retouche = await client.put(
            f"/api/commandes-empreintes/{cmd_id}/statut",
            json={
                "statut": "in_retouch",
                "motif_retouche": "Ajuster teinte A2 vers A3",
                "delai_retouche_jours": 4,
            },
            headers=headers,
        )
        assert res_retouche.status_code == 200
        assert res_retouche.json()["statut"] == "in_retouch"
        assert res_retouche.json()["motif_retouche"] == "Ajuster teinte A2 vers A3"

        res_bulk = await client.post(
            "/api/commandes-empreintes/bulk-statut",
            json={"ids": [cmd_id], "statut": "livree"},
            headers=headers,
        )
        assert res_bulk.status_code == 200
        assert res_bulk.json()["count"] == 1

        res_stats = await client.get(
            "/api/commandes-empreintes/stats-prestataires", headers=headers
        )
        assert res_stats.status_code == 200
        stats = res_stats.json()["items"]
        assert len(stats) >= 1
        assert "score_qualite" in stats[0]
        assert stats[0]["score_qualite"] >= 0.0


        res_del = await client.delete(
            f"/api/commandes-empreintes/{cmd_id}", headers=headers
        )
        assert res_del.status_code == 200


@pytest.mark.asyncio
async def test_commandes_empreintes_prestations_link(test_db):
    patient = repo.create_patient(
        test_db,
        repo.Patient(id=None, nom="ALAMI", prenom="Sarah"),
    )
    prestataire = repo.create_prestataire(
        test_db,
        repo.Prestataire(id=None, nom="Labo Prothèse Express", prenom="", type="prothesiste"),
    )
    pres1 = repo.create_prestation(
        test_db,
        patient.id,
        "Couronne Zircone 16",
        400.0,
        dents="16",
    )
    pres2 = repo.create_prestation(
        test_db,
        patient.id,
        "Couronne Zircone 17",
        400.0,
        dents="17",
    )
    test_db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}

        payload = {
            "patient_id": patient.id,
            "prestataire_id": prestataire.id,
            "nature_travail": "Bridge 16-17 Zircone",
            "date_empreinte": "2026-07-21",
            "delai_jours": 7,
            "type_workflow": "simple",
            "prix_prestataire": 300.0,
            "dents": "16, 17",
            "prestation_ids": [pres1.id, pres2.id],
        }
        res_create = await client.post(
            "/api/commandes-empreintes", json=payload, headers=headers
        )
        assert res_create.status_code == 200
        cmd = res_create.json()
        assert cmd["prestation_ids"] == [pres1.id, pres2.id]

        res_clinical = await client.get(f"/api/patients/{patient.id}/clinical", headers=headers)
        assert res_clinical.status_code == 200
        clinical_data = res_clinical.json()
        isoles = clinical_data["isoles"]
        assert len(isoles) == 2
        for p_out in isoles:
            assert len(p_out["prosthetic_orders"]) == 1
            assert p_out["prosthetic_orders"][0]["order_id"] == cmd["id"]
            assert p_out["prosthetic_orders"][0]["order_reference"] == cmd["reference"]
            assert p_out["prosthetic_orders"][0]["order_status"] == "ordered"
            assert p_out["prosthetic_orders"][0]["prix_prestataire"] == 300.0


@pytest.mark.asyncio
async def test_bulk_update_mixed_workflows(test_db):
    patient = repo.create_patient(
        test_db,
        repo.Patient(id=None, nom="BENNANI", prenom="Karim"),
    )
    prestataire = repo.create_prestataire(
        test_db,
        repo.Prestataire(id=None, nom="Labo Prothèse Multi", prenom="", type="prothesiste"),
    )
    test_db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}

        # 1. Commande Simple (ordered)
        res_simple = await client.post(
            "/api/commandes-empreintes",
            json={
                "patient_id": patient.id,
                "prestataire_id": prestataire.id,
                "nature_travail": "Couronne 11",
                "date_empreinte": "2026-07-22",
                "type_workflow": "simple",
            },
            headers=headers,
        )
        cmd_simple = res_simple.json()

        # 2. Commande Complexe (ordered)
        res_complexe = await client.post(
            "/api/commandes-empreintes",
            json={
                "patient_id": patient.id,
                "prestataire_id": prestataire.id,
                "nature_travail": "Bridge 14-16 Zircone",
                "date_empreinte": "2026-07-22",
                "type_workflow": "complexe",
            },
            headers=headers,
        )
        cmd_complexe = res_complexe.json()

        # Action de masse "delivered" sur la sélection mixte
        res_bulk = await client.post(
            "/api/commandes-empreintes/bulk-statut",
            json={"ids": [cmd_simple["id"], cmd_complexe["id"]], "statut": "delivered"},
            headers=headers,
        )
        assert res_bulk.status_code == 200
        assert res_bulk.json()["count"] == 2

        # Vérification : La commande simple passe à 'delivered' (prothèse finale livrée)
        # La commande complexe passe à 'armature_delivered' (étape armature livrée)
        check_s = repo.get_prosthetic_order(test_db, cmd_simple["id"])
        check_c = repo.get_prosthetic_order(test_db, cmd_complexe["id"])
        assert check_s.statut == "delivered"
        assert check_c.statut == "armature_delivered"


@pytest.mark.asyncio
async def test_unknown_commande_returns_404(test_db):
    url = "/api/commandes-empreintes/999"
    commande = {
        "patient_id": 1,
        "prestataire_id": 1,
        "nature_travail": "Couronne",
        "date_empreinte": "2026-01-01",
    }
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        client.headers["Authorization"] = "Bearer testtoken"
        responses = [
            await client.get(url),
            await client.put(url, json=commande),
            await client.put(f"{url}/statut", json={"statut": "delivered"}),
            await client.delete(url),
        ]
    assert [(r.status_code, r.json()["error"]["code"]) for r in responses] == [
        (404, "NOT_FOUND")
    ] * 4


@pytest.mark.asyncio
async def test_lab_stats_and_fitting_delay_use_current_statuses(test_db):
    patient = repo.create_patient(
        test_db, repo.Patient(id=None, nom="STAT", prenom="Test")
    )
    labo = repo.create_prestataire(
        test_db, repo.Prestataire(id=None, nom="Labo Stat", prenom="", type="prothesiste")
    )

    def add_order(statut, livraison_reelle=None, pose=None):
        order = repo.create_prosthetic_order(
            test_db,
            patient_id=patient.id,
            prestataire_id=labo.id,
            nature_travail="Couronne",
            date_empreinte="2026-07-01",
            delai_jours=7,
        )
        test_db.execute(
            "UPDATE prosthetic_orders SET statut = ?, date_livraison_reelle = ?, date_pose = ? "
            "WHERE id = ?",
            (statut, livraison_reelle, pose, order.id),
        )

    add_order("fitted", "2026-07-08", "2026-07-11")
    add_order("delivered", "2026-07-08")
    add_order("in_retouch")  # sans motif : doit quand même compter comme retouche
    add_order("ordered")
    test_db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        client.headers["Authorization"] = "Bearer testtoken"
        stats = (
            await client.get("/api/commandes-empreintes/stats-prestataires")
        ).json()["items"]
        dashboard = (
            await client.get("/api/dashboard?date_from=2026-07-01&date_to=2026-07-31")
        ).json()

    assert (stats[0]["total_commandes"], stats[0]["total_livrees"]) == (4, 2)
    assert stats[0]["taux_retouche"] == 25.0
    # Livraisons pile à temps : seule la retouche peut faire baisser le score.
    assert stats[0]["score_qualite"] < 100
    assert dashboard["delai_pose"]["total_posees"] == 1
    assert dashboard["delai_pose"]["delai_moyen_global"] == 3.0
