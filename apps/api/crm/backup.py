"""Sauvegardes locales de la base SQLite.

Copie horodatee a chaque demarrage, avec purge pour ne garder que les plus
recentes. La derniere est aussi copiee dans le dossier des documents choisi (ex.
Google Drive) : seul exemplaire qui survit a la perte du PC.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from .db import app_dir, copy_database, default_db_path, documents_dir, is_blank

_log = logging.getLogger(__name__)

KEEP = 10  # nombre de sauvegardes conservees
KEEP_REMOTE = 30  # idem dans le dossier des documents choisi


def backup_dir() -> Path:
    d = app_dir() / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def backup_db(db_path: Path | None = None) -> Path | None:
    """Copie la base vers backups/cabinet-<horodatage>.db puis purge les anciennes.

    Renvoie le chemin de la sauvegarde, ou None si la base n'existe pas encore
    (premier lancement). Best-effort : ne leve pas, la sauvegarde ne doit jamais
    empecher l'app de demarrer.
    """
    src = db_path or default_db_path()
    if is_blank(src):
        return None
    try:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        dest = backup_dir() / f"cabinet-{stamp}.db"
        copy_database(src, dest)
        _prune(dest.parent, KEEP)
        return dest
    except (OSError, sqlite3.Error) as exc:
        _log.error("Sauvegarde de la base impossible : %s", exc)
        return None


def copy_latest_to_documents_dir() -> None:
    """Copie la derniere sauvegarde dans `sauvegardes/` du dossier des documents.

    Sans effet si aucun dossier n'a ete choisi. Best-effort : Google Drive arrete ne
    doit empecher ni le demarrage ni le choix du dossier.

    shortcut: copie au demarrage seulement, a rendre quotidienne si l'application
    reste ouverte plusieurs jours de suite.
    """
    try:
        root = documents_dir()
        backups = _newest_first(backup_dir())
        if root == app_dir() or not backups:
            return
        remote = root / "sauvegardes"
        remote.mkdir(exist_ok=True)
        dest = remote / backups[0].name
        if not dest.exists():
            try:
                shutil.copy2(backups[0], dest)
            except OSError:
                dest.unlink(missing_ok=True)  # jamais de copie tronquee
                raise
        _prune(remote, KEEP_REMOTE)
    except Exception as exc:  # noqa: BLE001
        _log.error("Copie de la sauvegarde hors du PC impossible : %s", exc)


def _newest_first(directory: Path) -> list[Path]:
    return sorted(
        directory.glob("cabinet-*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def _prune(directory: Path, keep: int) -> None:
    """Ne conserve que les `keep` sauvegardes les plus recentes."""
    for old in _newest_first(directory)[keep:]:
        try:
            old.unlink()
        except OSError:
            pass
