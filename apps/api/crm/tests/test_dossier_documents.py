"""Dossier des documents choisi par l'utilisateur (ex. sur Google Drive)."""

import os

import pytest
from fastapi.testclient import TestClient

from crm import backup, db, generator, repo, reset, server, templates

HEADERS = {"Authorization": "Bearer testtoken"}
URL = "/api/settings/documents-dir"


@pytest.fixture(autouse=True)
def default_dir():
    yield
    db.set_documents_dir(None)  # réglage global au processus


@pytest.fixture
def client(test_db):
    return TestClient(server.app, headers=HEADERS, raise_server_exceptions=False)


@pytest.fixture
def drive(tmp_path):
    """Dossier « Drive » déjà rempli, comme celui d'un cabinet en place."""
    root = tmp_path / "Mon Drive" / "Cabinet-CRM"
    (root / "templates").mkdir(parents=True)
    source = db.app_dir() / "templates" / "Devis.docx"
    (root / "templates" / "Note.docx").write_bytes(source.read_bytes())
    return root


def _error(response):
    return response.status_code, response.json()["error"]["code"]


def test_sans_reglage_rien_ne_change(client):
    assert client.get(URL).json() == {
        "path": str(db.app_dir()),
        "is_custom": False,
        "available": True,
        "template_count": 1,
    }
    assert generator.output_dir() == db.app_dir() / "output"


def test_choix_du_dossier(client, drive, test_db, monkeypatch):
    monkeypatch.setattr("os.startfile", lambda path: None, raising=False)
    patient = repo.create_patient(
        test_db, repo.Patient(id=None, nom="Test", prenom="Drive")
    )
    note = drive / "output" / "a" / "note.pdf"
    note.parent.mkdir(parents=True)
    note.write_bytes(b"x")
    document = test_db.execute(
        "INSERT INTO documents (patient_id, type, file_path) VALUES (?, 'Note', ?)",
        (patient.id, r"Z:\ancien\Cabinet-CRM\output\a\note.pdf"),
    ).lastrowid
    test_db.commit()

    # « Copier en tant que chemin » ajoute des guillemets.
    response = client.put(URL, json={"path": f' "{drive}" '})

    assert response.json() == {
        "path": str(drive),
        "is_custom": True,
        "available": True,
        "template_count": 1,
    }
    assert [t.name for t in templates.list_templates()] == ["Note"]
    assert generator.patient_dir(patient).parent == drive / "output"
    exported = client.post("/api/patients/export", json={})
    assert exported.status_code == 200, exported.text
    assert len(list((drive / "exports").glob("patients_*.xlsx"))) == 1
    # Le lien cassé est réparé tout de suite, sans attendre un redémarrage.
    assert test_db.execute(
        "SELECT file_path FROM documents WHERE id = ?", (document,)
    ).fetchone()[0] == str(note)
    assert not (drive / ".cabinet-crm-test").exists()
    # La base et ses sauvegardes restent sur le poste.
    assert db.default_db_path() == db.app_dir() / "data" / "cabinet.db"

    assert client.put(URL, json={"path": ""}).json()["is_custom"] is False
    assert generator.output_dir() == db.app_dir() / "output"


def test_dossier_refuse(client, drive, monkeypatch):
    for path in (str(drive / "absent"), "relatif", str(drive / "templates")):
        assert _error(client.put(URL, json={"path": path})) == (400, "DOCUMENTS_DIR")

    def read_only(self, data):
        raise PermissionError("lecture seule")

    monkeypatch.setattr("pathlib.Path.write_bytes", read_only)
    assert _error(client.put(URL, json={"path": str(drive)})) == (400, "DOCUMENTS_DIR")
    monkeypatch.undo()

    server.STATE.active_jobs.add("en cours")
    try:
        response = client.put(URL, json={"path": str(drive)})
    finally:
        server.STATE.active_jobs.discard("en cours")
    assert _error(response) == (409, "DOCUMENTS_DIR")

    assert client.get(URL).json()["is_custom"] is False


def test_dossier_indisponible(client, drive, test_db, wait_jobs):
    client.put(URL, json={"path": str(drive)})
    patient = repo.create_patient(
        test_db, repo.Patient(id=None, nom="Test", prenom="Drive")
    )
    document = test_db.execute(
        "INSERT INTO documents (patient_id, type, file_path) VALUES (?, 'Note', ?)",
        (patient.id, str(drive / "output" / "a" / "note.pdf")),
    ).lastrowid
    prestataire = test_db.execute(
        "INSERT INTO prestataires (nom, slug_nom, slug_prenom)"
        " VALUES ('Labo', 'labo', '')"
    ).lastrowid
    facture = test_db.execute(
        "INSERT INTO factures (prestataire_id, fichier) VALUES (?, ?)",
        (prestataire, str(drive / "output" / "f.pdf")),
    ).lastrowid
    test_db.commit()
    drive.rename(drive.with_name("arrêté"))

    for method, url in (
        ("GET", "/api/templates"),
        ("GET", "/api/generation/templates"),
        ("POST", "/api/patients/export"),
        ("POST", f"/api/documents/{document}/open"),
        ("POST", f"/api/factures/{facture}/open"),
        ("DELETE", f"/api/documents/{document}"),
        ("DELETE", f"/api/factures/{facture}"),
    ):
        response = client.request(method, url, json={} if method == "POST" else None)
        assert _error(response) == (503, "DOCUMENTS_DIR"), url
        assert str(drive) in response.json()["error"]["message"]

    job_id = server.submit_job(lambda report: generator.output_dir())
    wait_jobs()
    assert server.STATE.jobs._final[job_id]["code"] == "DOCUMENTS_DIR"

    assert repo.get_document(test_db, document) and repo.get_facture(test_db, facture)

    # Ni recréé ailleurs, ni bloquant pour le reste de l'application.
    assert not drive.exists()
    assert client.get(URL).json()["available"] is False
    assert client.get("/api/patients").status_code == 200


def test_reglage_applique_avant_la_reparation_au_demarrage(
    test_db, drive, tmp_path, monkeypatch
):
    monkeypatch.setattr("src.config.app_dir", lambda: tmp_path)
    monkeypatch.setattr(server.backup, "backup_db", lambda: None)
    monkeypatch.setattr(server, "connect", lambda: test_db)
    monkeypatch.setattr("crm.autostart.install", lambda: None)
    repo.set_setting(test_db, server.DOCUMENTS_DIR_KEY, str(drive))
    roots = []
    monkeypatch.setattr(
        generator, "relink_moved_files", lambda conn, root: roots.append(root)
    )

    kept = db.app_dir() / "backups" / "cabinet-20260101-080000.db"
    kept.parent.mkdir(exist_ok=True)
    kept.write_bytes(b"x")

    server._init_db()
    assert roots == [drive / "output"]
    assert (drive / "sauvegardes" / kept.name).exists()

    # Drive arrêté : l'application démarre et aucun lien n'est modifié.
    drive.rename(drive.with_name("arrêté"))
    server._init_db()
    assert roots == [drive / "output"]


def test_remise_a_zero_epargne_le_dossier_choisi(test_db, drive):
    note = drive / "output" / "note.pdf"
    note.parent.mkdir()
    note.write_bytes(b"x")
    db.set_documents_dir(str(drive))

    reset.perform_reset()

    assert note.exists()


def _names(directory):
    return sorted(p.name for p in directory.iterdir())


def test_sauvegarde_copiee_dans_le_dossier_choisi(client, drive, test_db):
    saved = backup.backup_db()

    backup.copy_latest_to_documents_dir()  # aucun dossier choisi : rien à copier
    assert not (db.app_dir() / "sauvegardes").exists()

    assert client.put(URL, json={"path": str(drive)}).status_code == 200
    copy = drive / "sauvegardes" / saved.name
    assert copy.read_bytes() == saved.read_bytes()

    # Les plus anciennes sont purgées, jamais les autres fichiers du dossier.
    (drive / "sauvegardes" / "note.txt").write_text("à garder", encoding="utf-8")
    for i in range(backup.KEEP_REMOTE):
        old = drive / "sauvegardes" / f"cabinet-ancienne-{i:02}.db"
        old.write_bytes(b"x")
        os.utime(old, (i + 1, i + 1))
    backup.copy_latest_to_documents_dir()
    names = _names(drive / "sauvegardes")
    assert len(names) == backup.KEEP_REMOTE + 1
    assert {saved.name, "note.txt"} <= set(names)
    assert "cabinet-ancienne-00.db" not in names


def test_copie_de_sauvegarde_ratee_sans_bloquer(
    client, drive, test_db, monkeypatch, caplog
):
    backup.backup_db()

    def disk_full(src, dest):
        dest.write_bytes(b"debut")
        raise OSError("disque plein")

    monkeypatch.setattr(backup.shutil, "copy2", disk_full)
    assert client.put(URL, json={"path": str(drive)}).status_code == 200
    assert _names(drive / "sauvegardes") == []
    assert "disque plein" in caplog.text

    # Drive arrêté : journalisé, dossier jamais recréé.
    drive.rename(drive.with_name("arrêté"))
    backup.copy_latest_to_documents_dir()
    assert "inaccessible" in caplog.text
    assert not drive.exists()
