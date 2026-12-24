import os
from datetime import datetime

import openpyxl
import pytest
from httpx import ASGITransport, AsyncClient

from crm import repo
from crm.export_patients import export_patients
from crm.server import app

HEADERS = {"Authorization": "Bearer testtoken"}


def add_patient(conn, nom, prenom="Test", **extra):
    return repo.create_patient(
        conn, repo.Patient(id=None, nom=nom, prenom=prenom, **extra)
    ).id


def add_note(conn, patient_id, montant, statut="en_attente"):
    repo.create_paiement(
        conn,
        repo.Paiement(id=None, patient_id=patient_id, montant=montant, statut=statut),
    )


def add_debts(conn):
    """One patient per debt situation. Returns their ids by name."""
    ids = {
        name: add_patient(conn, name)
        for name in ("Acte", "Note", "Mixte", "Solde", "Gratuit", "Vide")
    }
    repo.create_prestation(conn, ids["Acte"], "Détartrage", 60.5)
    add_note(conn, ids["Note"], 200)
    # 80 for an acte with 50 already paid, plus a note of 100.
    repo.create_prestation(conn, ids["Mixte"], "Couronne", 80)
    repo.regler_creances(conn, ids["Mixte"], 50)
    add_note(conn, ids["Mixte"], 100)
    repo.create_prestation(conn, ids["Solde"], "Extraction", 40)
    repo.regler_creances(conn, ids["Solde"], 40)
    add_note(conn, ids["Solde"], 90, statut="encaisse")
    repo.create_prestation(conn, ids["Gratuit"], "Contrôle", 0)
    return ids


def read_sheet(path):
    return openpyxl.load_workbook(path).active


# --- Definition of an unpaid patient -------------------------------------------


def test_unpaid_filter_covers_notes_and_actes(test_db):
    add_debts(test_db)

    names = [p.nom for p in repo.list_patients(test_db, filtre="impayes")]

    assert names == ["Acte", "Mixte", "Note"]
    assert repo.count_patients(test_db, filtre="impayes") == 3


def test_unpaid_filter_combines_with_search(test_db):
    add_debts(test_db)

    assert repo.count_patients(test_db, search="mixte", filtre="impayes") == 1
    assert repo.count_patients(test_db, search="solde", filtre="impayes") == 0


def test_unpaid_by_patient_matches_finances_total(test_db):
    ids = add_debts(test_db)

    unpaid = repo.unpaid_by_patient(test_db)

    assert unpaid == {ids["Acte"]: 60.5, ids["Note"]: 200, ids["Mixte"]: 130}
    assert sum(unpaid.values()) == repo.total_creances(test_db)


@pytest.mark.asyncio
async def test_dashboard_counts_patient_owing_only_an_acte(test_db):
    patient_id = add_patient(test_db, "Acte")
    repo.create_prestation(test_db, patient_id, "Détartrage", 60)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/dashboard", headers=HEADERS)

    assert response.json()["kpis"]["nb_patients_impayes"] == 1


# --- Workbook content -----------------------------------------------------------


def test_workbook_columns_and_types(test_db, tmp_path):
    patient_id = add_patient(
        test_db,
        "Durand",
        "Anne",
        date_naissance="1980-05-17",
        email="anne@example.test",
        adresse="1 rue des Essais",
        notes="allergie-secrete",
        telephones=[
            repo.PatientPhone(
                id=None, patient_id=0, telephone="+21600000000", relation="Lui-même"
            )
        ],
    )
    repo.create_prestation(test_db, patient_id, "Couronne", 1250.375)
    add_patient(test_db, "Zed")
    path = tmp_path / "patients.xlsx"

    assert export_patients(path, test_db) == 2

    rows = list(read_sheet(path).iter_rows(values_only=True))
    assert rows == [
        (
            "Nom",
            "Prénom",
            "Date de naissance",
            "Téléphone",
            "Email",
            "Adresse",
            "Impayés",
        ),
        (
            "Durand",
            "Anne",
            datetime(1980, 5, 17),
            "+21600000000",
            "anne@example.test",
            "1 rue des Essais",
            1250.375,
        ),
        ("Zed", "Test", None, None, None, None, 0),
    ]
    assert "allergie-secrete" not in str(rows)


def test_unusual_text_does_not_break_the_workbook(test_db, tmp_path):
    add_patient(
        test_db, "=1+1", "#REF!", adresse="1 rue\x0bA", date_naissance="vers 1950"
    )
    add_patient(test_db, "Ancien", date_naissance="1890-01-01", adresse="\x07")
    path = tmp_path / "patients.xlsx"

    export_patients(path, test_db)

    sheet = read_sheet(path)
    formula, old = sorted(sheet.iter_rows(min_row=2), key=lambda row: row[0].value)
    # A formula also reads back as "=1+1": only the cell type tells them apart.
    assert [(c.value, c.data_type) for c in formula[:2]] == [
        ("=1+1", "s"),
        ("#REF!", "s"),
    ]
    assert formula[2].value == "vers 1950"
    assert formula[5].value == "1 rueA"
    assert old[2].value == "1890-01-01"  # Excel has no date before 1900
    assert old[5].value is None


# --- Route ----------------------------------------------------------------------


@pytest.fixture
def opened(tmp_path, monkeypatch):
    """Redirect exports to a temporary folder and record what would be opened."""
    paths = []
    monkeypatch.setattr("crm.server.documents_dir", lambda: tmp_path)
    monkeypatch.setattr(os, "startfile", paths.append, raising=False)
    return paths


async def post_export(**body):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/patients/export", json=body, headers=HEADERS
        )
        listing = await client.get("/api/patients", params=body, headers=HEADERS)
    return response, listing.json()


@pytest.mark.asyncio
async def test_export_contains_every_page_of_the_filtered_list(
    test_db, tmp_path, opened
):
    for i in range(25):
        patient_id = add_patient(test_db, f"Martin{i:02}")
        repo.create_prestation(test_db, patient_id, "Acte", 10)
    add_note(test_db, add_patient(test_db, "Autre"), 10)
    add_patient(test_db, "Martin", "Solde")

    response, listing = await post_export(search="martin", filtre="impayes")

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == listing["total"] == 25
    assert opened == [data["path"]]
    assert os.path.dirname(data["path"]) == str(tmp_path / "exports")
    names = [row[0].value for row in read_sheet(data["path"]).iter_rows(min_row=2)]
    assert names == [f"Martin{i:02}" for i in range(25)]
    assert names[:20] == [p["nom"] for p in listing["items"]]


@pytest.mark.asyncio
async def test_export_succeeds_when_excel_cannot_open(test_db, opened, monkeypatch):
    def fail(_path):
        raise OSError("no application")

    monkeypatch.setattr(os, "startfile", fail, raising=False)
    add_patient(test_db, "Durand")

    response, _ = await post_export()

    assert response.status_code == 200
    assert os.path.exists(response.json()["path"])


@pytest.mark.asyncio
async def test_export_reports_an_unwritable_folder(test_db, tmp_path, opened):
    (tmp_path / "exports").write_text("a file where the folder should be")

    response, _ = await post_export()

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "XLSX_FAILED"
    assert "Impossible d'écrire" in error["message"]
    assert opened == []
