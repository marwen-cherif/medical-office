from pathlib import Path
from unittest.mock import patch
import pytest
from httpx import ASGITransport, AsyncClient

from crm import generator, repo, templates
from crm.routers.documents import _parse_vars, _prefill_from_prestation, _num_str, _humanize, _guess_type
from crm.server import app, PRINTER_KEY


def test_helpers():
    assert _parse_vars(None) is None
    assert _parse_vars("invalid json") is None
    assert _parse_vars('{"a": 1}') == {"a": 1}
    assert _guess_type("DATE_SOIN") == "date"
    assert _guess_type("MONTANT_TOTAL") == "number"
    assert _guess_type("NOM") == "text"
    assert _humanize("nom_patient") == "Nom patient"
    assert _num_str(10.0) == "10"
    assert _num_str(10.5) == "10.5"

    pres = repo.Prestation(id=1, patient_id=1, libelle="Detartrage", montant=50.0, montant_regle=50.0, date_acte="2026-01-01", dents="11", note="Note")
    assert _prefill_from_prestation("ACTE", pres) == "Detartrage"
    assert _prefill_from_prestation("MONTANT", pres) == "50"
    assert _prefill_from_prestation("DATE", pres) == "2026-01-01"
    assert _prefill_from_prestation("DENTS", pres) == "11"
    assert _prefill_from_prestation("NOTE", pres) == "Note"
    assert _prefill_from_prestation("UNKNOWN", pres) is None


@pytest.mark.asyncio
async def test_patient_documents_empty(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get(f"/api/patients/{patient.id}/documents", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 0
        assert data["items"] == []


@pytest.mark.asyncio
async def test_patient_documents_with_items(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="brouillon"))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get(f"/api/patients/{patient.id}/documents", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1


@pytest.mark.asyncio
async def test_documents_filtered(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Martin", prenom="Pierre"))
    repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="brouillon"))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get("/api/documents?search=Martin", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["items"][0]["patient"]["nom"] == "Martin"


@pytest.mark.asyncio
async def test_generation_templates(test_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get("/api/generation/templates?mode=all", headers=headers)
        assert res.status_code == 200
        assert isinstance(res.json(), list)

        res_note = await client.get("/api/generation/templates?mode=note", headers=headers)
        assert res_note.status_code == 200

        res_gen = await client.get("/api/generation/templates?mode=generic", headers=headers)
        assert res_gen.status_code == 200


@pytest.mark.asyncio
async def test_generation_form_not_found(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get(f"/api/patients/{patient.id}/generation/form?template=Inexistant", headers=headers)
        assert res.status_code == 404


@pytest.mark.asyncio
async def test_generation_form_success(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    pres = repo.create_prestation(test_db, patient.id, "Soin", 100.0)
    tpls = templates.list_templates()
    if tpls:
        tpl_name = tpls[0].name
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"Authorization": "Bearer testtoken"}
            res = await client.get(f"/api/patients/{patient.id}/generation/form?template={tpl_name}&source_prestation_id={pres.id}", headers=headers)
            assert res.status_code == 200
            data = res.json()
            assert data["template"] == tpl_name


@pytest.mark.asyncio
async def test_generation_form_multiligne(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    plan = repo.create_plan(test_db, patient.id, "Plan Test")
    repo.create_prestation(test_db, patient.id, "Prestation Plan", 150.0, plan_id=plan.id)
    repo.create_prestation(test_db, patient.id, "Prestation Isolee", 50.0)

    with patch("crm.routers.documents._is_multiligne", return_value=True):
        tpls = templates.list_templates()
        if tpls:
            tpl_name = tpls[0].name
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                headers = {"Authorization": "Bearer testtoken"}
                res = await client.get(f"/api/patients/{patient.id}/generation/form?template={tpl_name}", headers=headers)
                assert res.status_code == 200
                data = res.json()
                assert data["is_multiligne"] is True
                assert data["actes"] is not None


@pytest.mark.asyncio
async def test_save_draft_multiligne_and_delete(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    pres = repo.create_prestation(test_db, patient.id, "Examen", 50.0)
    tpls = templates.list_templates()
    if not tpls:
        return
    tpl_name = tpls[0].name
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        body = {
            "template": tpl_name,
            "output_format": "jpg",
            "selected_prestation_ids": [pres.id],
            "new_actes": [
                {"libelle": "Nouveau soin", "montant": 80.0, "dents": "12"},
                {"libelle": "", "montant": 0.0}
            ],
            "montants_notes": {str(pres.id): 45.0}
        }
        res = await client.post(f"/api/patients/{patient.id}/documents/draft", json=body, headers=headers)
        assert res.status_code == 200
        doc = res.json()
        doc_id = doc["id"]

        body_up = {
            "template": tpl_name,
            "document_id": doc_id,
            "selected_prestation_ids": [pres.id],
            "new_actes": [
                {"libelle": "Nouveau soin modif", "montant": 80.0, "prestation_id": pres.id}
            ]
        }
        res_up = await client.post(f"/api/patients/{patient.id}/documents/draft", json=body_up, headers=headers)
        assert res_up.status_code == 200

        res_del = await client.delete(f"/api/documents/{doc_id}", headers=headers)
        assert res_del.status_code == 200


@pytest.mark.asyncio
async def test_generate_job_with_print_and_note(test_db, wait_jobs):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    repo.set_setting(test_db, PRINTER_KEY, "ImprimanteTest")
    tpls = templates.list_templates()
    if not tpls:
        return
    tpl_name = tpls[0].name
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        body = {
            "template": tpl_name,
            "output_format": "jpg",
            "do_print": True,
            "is_note": True,
            "tracer_creance": True,
            "variables": {}
        }
        with patch("crm.routers.documents.printing.list_printers", return_value=["ImprimanteTest"]):
            with patch("crm.generator.render_document") as render:
                with patch("crm.routers.documents.printing.print_file") as print_file:
                    res = await client.post(f"/api/patients/{patient.id}/documents/generate", json=body, headers=headers)
                    assert res.status_code == 202
                    assert "job_id" in res.json()
                    wait_jobs()
        render.assert_called_once()
        assert print_file.call_args.args[1] == "ImprimanteTest"
    assert repo.list_documents(test_db, patient.id)


@pytest.mark.asyncio
async def test_render_job_not_found(test_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.post("/api/documents/9999/render", headers=headers)
        assert res.status_code == 202


@pytest.mark.asyncio
async def test_print_document_with_printer(test_db, wait_jobs):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="brouillon", file_path="dummy.jpg"))
    repo.set_setting(test_db, PRINTER_KEY, "ImprimanteTest")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        with (
            patch("crm.routers.documents.printing.list_printers", return_value=["ImprimanteTest"]),
            patch("crm.routers.documents.printing.print_file") as print_file,
        ):
            res = await client.post(f"/api/documents/{doc.id}/print", headers=headers)
            assert res.status_code == 202
            wait_jobs()
    assert print_file.call_args.args == (Path("dummy.jpg"), "ImprimanteTest")


@pytest.mark.asyncio
async def test_open_document_actions(test_db, tmp_path):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    test_file = tmp_path / "test.jpg"
    test_file.write_text("dummy")
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="genere", file_path=str(test_file)))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        with patch("os.startfile", create=True):
            res = await client.post(f"/api/documents/{doc.id}/open", headers=headers)
            assert res.status_code == 200

        with patch("os.name", "nt"):
            with patch("win32clipboard.OpenClipboard", create=True):
                with patch("win32clipboard.EmptyClipboard", create=True):
                    with patch("win32clipboard.SetClipboardData", create=True):
                        with patch("win32clipboard.CloseClipboard", create=True):
                            res_copy = await client.post(f"/api/documents/{doc.id}/copy-to-clipboard", headers=headers)
                            assert res_copy.status_code == 200


@pytest.mark.asyncio
async def test_open_document_file_missing(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="genere", file_path="non_existing_file.jpg"))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.get(f"/api/patients/{patient.id}/documents", headers=headers)
        assert res.status_code == 200

        res_open = await client.post(f"/api/documents/{doc.id}/open", headers=headers)
        assert res_open.status_code == 404

        res_copy = await client.post(f"/api/documents/{doc.id}/copy-to-clipboard", headers=headers)
        assert res_copy.status_code == 404


@pytest.mark.asyncio
async def test_send_whatsapp_enabled(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean", telephone="0600000000"))
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="genere"))
    repo.set_setting(test_db, "whatsapp_api_enabled", "true")
    repo.set_setting(test_db, "whatsapp_phone_number_id", "123456")
    repo.set_setting(test_db, "whatsapp_access_token", "token123")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.post(f"/api/documents/{doc.id}/send-whatsapp", json={"telephone": "0600000000"}, headers=headers)
        assert res.status_code == 202


@pytest.mark.asyncio
async def test_refresh_whatsapp_status_valid(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    doc = repo.create_document(test_db, repo.Document(id=None, patient_id=patient.id, type="Devis", template="Devis", output_format="jpg", statut="genere", whatsapp_message_id="msg_123"))
    repo.set_setting(test_db, "whatsapp_phone_number_id", "123456")
    repo.set_setting(test_db, "whatsapp_access_token", "token123")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": "Bearer testtoken"}
        res = await client.post(f"/api/documents/{doc.id}/refresh-whatsapp-status", headers=headers)
        assert res.status_code == 202
