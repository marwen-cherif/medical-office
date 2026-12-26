"""Démarrage du backend : rien ne doit échouer en silence ni migrer sans filet."""

import ctypes
import sqlite3

import pytest

from crm import autostart, backup, db, server
from crm.config_migrate import CONFIG_VERSION


@pytest.fixture
def dossier(tmp_path, monkeypatch):
    """Isole `_init_db()` du poste : ni vraie base, ni vrai config.ini, ni registre."""
    monkeypatch.setattr("src.config.app_dir", lambda: tmp_path)
    monkeypatch.setattr(db, "app_dir", lambda: tmp_path)
    monkeypatch.setattr(backup, "backup_db", lambda: None)
    monkeypatch.setattr(server, "connect", lambda: db.connect(tmp_path / "cabinet.db"))
    monkeypatch.setattr(autostart, "install", lambda: None)
    monkeypatch.setattr(server.STATE, "conn", None)
    return tmp_path


def _base_en_version(chemin, version):
    db.connect(chemin).close()
    conn = sqlite3.connect(chemin)
    conn.execute(
        "UPDATE meta SET value = ? WHERE key = 'schema_version'", (str(version),)
    )
    conn.commit()
    conn.close()


def test_config_trop_recente_n_empeche_pas_le_demarrage(dossier, caplog):
    config = dossier / "config.ini"
    contenu = f"; config_version = {CONFIG_VERSION + 1}\n[paths]\noutput = output\n"
    config.write_text(contenu, encoding="utf-8")
    (dossier / "config.default.ini").write_text("[paths]\n", encoding="utf-8")

    server._init_db()

    assert server.STATE.conn is not None
    server.STATE.conn.close()
    assert config.read_text(encoding="utf-8") == contenu
    assert "config.ini" in caplog.text


def test_migration_refusee_sans_copie_de_securite(dossier):
    base = dossier / "cabinet.db"
    _base_en_version(base, 16)
    avant = base.read_bytes()
    (dossier / "backups").write_text("occupe la place du dossier", encoding="utf-8")

    with pytest.raises(db.SnapshotError):
        db.connect(base)

    assert base.read_bytes() == avant


def test_migration_garde_une_copie_de_la_base_d_origine(dossier):
    base = dossier / "cabinet.db"
    _base_en_version(base, 16)

    db.connect(base).close()

    (copie,) = (dossier / "backups" / "pre-migration").glob("cabinet-v16-to-v*.db")
    assert db._read_schema_version(copie) == 16
    assert db._read_schema_version(base) == db.SCHEMA_VERSION


def _base_trop_recente(dossier, monkeypatch):
    _base_en_version(dossier / "cabinet.db", db.SCHEMA_VERSION + 1)


def _migration_ratee(dossier, monkeypatch):
    _base_en_version(dossier / "cabinet.db", 16)
    monkeypatch.setattr(db, "_migrate", lambda conn: conn.execute("SELECT * FROM x"))


def _base_disparue(dossier, monkeypatch):
    (dossier / "backups").mkdir()
    (dossier / "backups" / "cabinet-20260101-080000.db").write_bytes(b"x")
    monkeypatch.setattr(server, "connect", db.connect)


@pytest.mark.parametrize(
    "panne, message, erreur",
    [
        (_base_trop_recente, "version plus récente", "SchemaTooNewError"),
        (_migration_ratee, "n'ont pas été modifiées", "MigrationError"),
        (_base_disparue, "sauvegarde la plus récente", "DatabaseMissingError"),
    ],
)
def test_echec_de_demarrage_affiche_un_message(
    dossier, monkeypatch, capsys, caplog, panne, message, erreur
):
    panne(dossier, monkeypatch)
    messages = []
    monkeypatch.setattr(server, "_watch_parent_and_exit", lambda: None)
    monkeypatch.setattr(server, "_setup_file_logging", lambda: None)
    monkeypatch.setattr(
        ctypes.windll.user32, "MessageBoxW", lambda *a: messages.append(a[1])
    )

    with pytest.raises(SystemExit) as arret:
        server.run()

    assert arret.value.code == 1
    assert message in messages[0]
    assert erreur in caplog.text
    assert server.HANDSHAKE_PREFIX not in capsys.readouterr().out
