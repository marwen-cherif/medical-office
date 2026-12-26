# ruff: noqa: E402, I001 -- le dossier de l'application est remplacé avant les imports.
import shutil
import tempfile
from pathlib import Path

import docx
import pytest

import crm.db
import src.config

# Les tests n'utilisent jamais la base, les modèles ni le config.ini du poste. À faire
# avant tout autre import : les modules copient `app_dir` (`from .db import app_dir`).
_TMP = tempfile.TemporaryDirectory(prefix="crm-tests-", ignore_cleanup_errors=True)
APP_DIR = Path(_TMP.name)
shutil.copy2(crm.db.app_dir() / "config.default.ini", APP_DIR)
crm.db.app_dir = src.config.app_dir = src.config._app_dir = lambda: APP_DIR

from crm.db import connect, default_db_path
from crm.server import STATE

(APP_DIR / "templates").mkdir()
_doc = docx.Document()
_doc.add_paragraph("<NOM> <PRENOM> <DATE> <MONTANT>")
_doc.save(APP_DIR / "templates" / "Devis.docx")


@pytest.fixture(scope="session", autouse=True)
def configure_token():
    STATE.token = "testtoken"
    yield


def _wait_jobs():
    """Attend la fin des tâches de fond (exécuteur à un seul thread)."""
    STATE.executor.submit(lambda: None).result(timeout=60)


@pytest.fixture
def wait_jobs():
    return _wait_jobs


def _no_printing(*args, **kwargs):
    raise AssertionError("Un test a tenté une vraie impression.")


@pytest.fixture(autouse=True)
def test_db(monkeypatch):
    monkeypatch.setattr("crm.printing._print_images", _no_printing)
    # Base par défaut : les tâches de fond (`db_connect()`) ouvrent la même que le test.
    test_db_path = default_db_path()

    if test_db_path.exists():
        try:
            test_db_path.unlink()
        except OSError:
            pass
    # Base absente + sauvegardes d'un test precedent = demarrage refuse.
    shutil.rmtree(APP_DIR / "backups", ignore_errors=True)

    conn = connect(test_db_path)

    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    for t in tables:
        if t != "meta":
            conn.execute(f"DELETE FROM {t}")
    conn.commit()

    old_conn = STATE.conn
    STATE.conn = conn

    yield conn

    _wait_jobs()  # aucune tâche ne doit survivre à son test
    engine = getattr(conn, "_sqlmodel_engine", None)
    if engine:
        engine.dispose()
    conn.close()
    STATE.conn = old_conn

    if test_db_path.exists():
        try:
            test_db_path.unlink()
        except OSError:
            pass
