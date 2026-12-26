import sqlite3
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest

from crm import repo, service
from crm.db import SchemaTooNewError, _read_schema_version, connect


def test_xml_escape():
    assert service._xml_escape("A & B < C > D ' E \" F") == "A &amp; B &lt; C &gt; D ' E &quot; F"
    assert service._xml_escape(None) == ""


def test_ensure_aumid_registered():
    with patch("os.name", "posix"):
        assert service._ensure_aumid_registered() is False

    with patch("os.name", "nt"):
        with patch("winreg.CreateKeyEx"):
            with patch("winreg.SetValueEx"):
                assert service._ensure_aumid_registered() is True


def test_notify_via_powershell(tmp_path):
    with patch("os.name", "nt"):
        with patch("crm.service._ensure_aumid_registered", return_value=True):
            with patch("tempfile.mkstemp", return_value=(1, str(tmp_path / "test.ps1"))):
                with patch("os.close"):
                    with patch("subprocess.run") as mock_run:
                        mock_run.return_value = MagicMock(returncode=0)
                        assert service._notify_via_powershell("Title", "Message") is True

                        mock_run.return_value = MagicMock(returncode=1, stderr="error")
                        assert service._notify_via_powershell("Title", "Message") is False


def test_notify_via_shell_notify_icon():
    with patch.dict("sys.modules", {"win32gui": MagicMock(), "win32api": MagicMock(), "win32con": MagicMock()}):
        assert service._notify_via_shell_notify_icon("Title", "Message") is True


def test_notify_via_plyer():
    mock_plyer = MagicMock()
    with patch.dict("sys.modules", {"plyer": mock_plyer}):
        assert service._notify_via_plyer("Title", "Message") is True


def test_notify_windows():
    with patch("crm.service._notify_via_powershell", return_value=True):
        assert service._notify_windows("Title", "Message") == "powershell"

    with patch("crm.service._notify_via_powershell", return_value=False):
        with patch("crm.service._notify_via_shell_notify_icon", return_value=True):
            assert service._notify_windows("Title", "Message") == "win32gui"

    with patch("crm.service._notify_via_powershell", return_value=False):
        with patch("crm.service._notify_via_shell_notify_icon", return_value=False):
            with patch("crm.service._notify_via_plyer", return_value=True):
                assert service._notify_windows("Title", "Message") == "plyer"

    with patch("crm.service._notify_via_powershell", return_value=False):
        with patch("crm.service._notify_via_shell_notify_icon", return_value=False):
            with patch("crm.service._notify_via_plyer", return_value=False):
                assert service._notify_windows("Title", "Message") is None


def test_notifications_enabled(test_db):
    assert service._notifications_enabled(test_db) is True
    repo.set_setting(test_db, "rappels_notifs_enabled", "false")
    assert service._notifications_enabled(test_db) is False


def test_build_toast_content(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    r1 = repo.Rappel(id=1, type="message_patient", titre="Rdv", echeance="2026-01-01", patient_id=patient.id)
    title, body = service._build_toast_content(r1, test_db)
    assert "Rdv" in title
    assert "DUPONT" in body
    assert "WhatsApp" in body

    r2 = repo.Rappel(id=2, type="alerte_interne", titre="Tache", echeance="2026-01-01", patient_id=None)
    title2, body2 = service._build_toast_content(r2, test_db)
    assert "Alerte interne" in body2


def test_run_once_success(test_db):
    patient = repo.create_patient(test_db, repo.Patient(id=None, nom="Dupont", prenom="Jean"))
    repo.create_rappel(test_db, repo.Rappel(id=None, type="alerte_interne", titre="Test", echeance="2020-01-01", patient_id=patient.id))
    with patch("crm.service.connect", return_value=test_db):
        with patch("crm.service._notify_windows"):
            code, traites = service.run_once()
            assert code == 0
            assert len(traites) == 1


def test_run_once_schema_too_new():
    with patch("crm.service.connect", side_effect=SchemaTooNewError(100, 19)):
        code, traites = service.run_once()
        assert code == 1
        assert traites == []


def test_run_once_connection_error():
    with patch("crm.service.connect", side_effect=Exception("DB Error")):
        code, traites = service.run_once()
        assert code == 1
        assert traites == []


def test_run(test_db):
    with patch("crm.service._setup_logging"):
        with patch("crm.service.run_once", return_value=(0, [])):
            assert service.run() == 0


def test_setup_logging(tmp_path):
    with patch("crm.db.default_db_path", return_value=tmp_path / "cabinet.db"):
        service._setup_logging()


@pytest.mark.parametrize("version", [None, "16"], ids=["absente", "ancienne"])
def test_run_once_ne_cree_ni_ne_migre_la_base(tmp_path, version):
    base = tmp_path / "data" / "cabinet.db"
    if version:
        connect(base).close()
        conn = sqlite3.connect(base)
        conn.execute("UPDATE meta SET value = ? WHERE key = 'schema_version'", (version,))
        conn.commit()
        conn.close()

    assert service.run_once(base) == (1, [])

    assert base.exists() is (version is not None)
    if version:
        assert _read_schema_version(base) == int(version)
