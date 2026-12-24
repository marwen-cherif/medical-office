"""Dossier de l'application déplacé : les liens suivent, sans en casser un bon."""

from crm import generator, repo, server


def _file(root, relative):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    return path


def _document(conn, patient_id, path):
    return conn.execute(
        "INSERT INTO documents (patient_id, type, file_path) VALUES (?, 'Note', ?)",
        (patient_id, str(path)),
    ).lastrowid


def _path(conn, document_id):
    return conn.execute(
        "SELECT file_path FROM documents WHERE id = ?", (document_id,)
    ).fetchone()[0]


def test_liens_repares_apres_deplacement(test_db, tmp_path):
    old, new = tmp_path / "Drive" / "output", tmp_path / "Local" / "output"
    conn = test_db
    patient = repo.create_patient(
        conn, repo.Patient(id=None, nom="Test", prenom="Lien")
    ).id
    prestataire = conn.execute(
        "INSERT INTO prestataires (nom, slug_nom, slug_prenom)"
        " VALUES ('Labo', 'labo', '')"
    ).lastrowid

    moved = _document(conn, patient, old / "a" / "note.pdf")
    # Un dossier de catégorie nommé « output » ne doit pas tromper la recherche.
    nested = _document(conn, patient, old / "a" / "output" / "devis.pdf")
    facture = conn.execute(
        "INSERT INTO factures (prestataire_id, fichier) VALUES (?, ?)",
        (prestataire, str(old / "_prestataires" / "f.pdf")),
    ).lastrowid
    for relative in ("a/note.pdf", "a/output/devis.pdf", "_prestataires/f.pdf"):
        _file(new, relative)

    still_there = _document(conn, patient, _file(old, "a/ancien.pdf"))
    _file(new, "a/ancien.pdf")
    untouched = {
        still_there: str(old / "a" / "ancien.pdf"),
        _document(conn, patient, old / "a" / "perdu.pdf"): str(old / "a" / "perdu.pdf"),
        _document(conn, patient, r"Z:\ailleurs\note.pdf"): r"Z:\ailleurs\note.pdf",
    }
    local = _document(conn, patient, _file(new, "a/local.pdf"))
    untouched[local] = str(new / "a" / "local.pdf")
    conn.commit()

    assert generator.relink_moved_files(conn, new) == 3
    assert not conn.in_transaction  # enregistré, base non verrouillée
    assert _path(conn, moved) == str(new / "a" / "note.pdf")
    assert _path(conn, nested) == str(new / "a" / "output" / "devis.pdf")
    assert conn.execute(
        "SELECT fichier FROM factures WHERE id = ?", (facture,)
    ).fetchone()[0] == str(new / "_prestataires" / "f.pdf")
    assert {i: _path(conn, i) for i in untouched} == untouched
    assert generator.relink_moved_files(conn, new) == 0

    # L'ancien dossier disparaît plus tard : le lien suit au démarrage suivant.
    (old / "a" / "ancien.pdf").unlink()
    assert generator.relink_moved_files(conn, new) == 1
    assert _path(conn, still_there) == str(new / "a" / "ancien.pdf")


def test_reparation_lancee_au_demarrage(monkeypatch, test_db, tmp_path):
    calls = []
    monkeypatch.setattr("src.config.app_dir", lambda: tmp_path)
    monkeypatch.setattr(server.backup, "backup_db", lambda: None)
    monkeypatch.setattr(server, "connect", lambda: test_db)
    monkeypatch.setattr("crm.autostart.install", lambda: None)

    def fail(conn, root):
        calls.append((conn, root))
        raise OSError("disque absent")

    monkeypatch.setattr(generator, "relink_moved_files", fail)

    server._init_db()  # un échec n'empêche pas le démarrage

    assert calls == [(test_db, generator.output_dir())]
