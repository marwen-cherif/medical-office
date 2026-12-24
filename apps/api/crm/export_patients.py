"""Export Excel de la liste des patients, avec le reste a payer de chacun.

Les notes de la fiche ne sont pas exportees : elles peuvent contenir des
informations medicales.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from . import repo
from .import_actes import _require_openpyxl

_COLUMNS = (
    ("Nom", 24),
    ("Prénom", 24),
    ("Date de naissance", 18),
    ("Téléphone", 20),
    ("Email", 32),
    ("Adresse", 44),
    ("Impayés", 16),
)


def _birth_date(value: str | None) -> date | str | None:
    """Vraie date si la valeur est lisible par Excel, sinon le texte saisi."""
    try:
        parsed = date.fromisoformat(value or "")
    except ValueError:
        return value
    return parsed if parsed.year >= 1900 else value  # Excel ne connait pas avant 1900


def export_patients(
    path: Path, conn: sqlite3.Connection, search: str = "", filtre: str = "tous"
) -> int:
    """Ecrit les patients de la recherche et du filtre. Renvoie leur nombre."""
    openpyxl = _require_openpyxl()
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Font

    def clean(value):
        """Retire les caracteres qu'Excel refuse."""
        if isinstance(value, str):
            return ILLEGAL_CHARACTERS_RE.sub("", value) or None
        return value

    patients = repo.list_patients(conn, search=search, filtre=filtre)
    unpaid = repo.unpaid_by_patient(conn)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Patients"
    ws.append([header for header, _ in _COLUMNS])
    for cell, (_, width) in zip(ws[1], _COLUMNS):
        cell.font = Font(bold=True)
        ws.column_dimensions[cell.column_letter].width = width
    ws.freeze_panes = "A2"  # garde l'entete visible au defilement

    for row, p in enumerate(patients, start=2):
        ws.append(
            [
                clean(p.nom),
                clean(p.prenom),
                clean(_birth_date(p.date_naissance)),
                clean(p.telephone),
                clean(p.email),
                clean(p.adresse),
                unpaid.get(p.id, 0.0),
            ]
        )
        for cell in ws[row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # sinon « =... » deviendrait une formule
        ws.cell(row, 3).number_format = "DD/MM/YYYY"
        ws.cell(row, 7).number_format = "#,##0.000"  # millimes, comme format_montant
    wb.save(path)
    return len(patients)
