"""Une mise à jour ne perd rien : chaque base migre à l'identique, ou pas du tout.

`bases/v<N>.sql` est une base fictive figée au schéma N, une par version publiée.
Après un changement de schéma, créer la nouvelle sans toucher aux anciennes :
    python -m crm.tests.test_migrations
"""

import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from crm import backup, db

BASES = Path(__file__).parent / "bases"


def _tables(conn):
    return [
        name
        for (name,) in conn.execute(
            "SELECT name FROM sqlite_master"
            " WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]


def _fill(conn):
    """Deux lignes par table, toutes colonnes remplies, parents avant enfants."""
    todo, done = [t for t in _tables(conn) if t != "meta"], set()
    while todo:
        table = next(
            t
            for t in todo
            if {fk[2] for fk in conn.execute(f"PRAGMA foreign_key_list({t})")}
            <= done | {t}
        )
        parents = {
            fk[3]: fk[2] for fk in conn.execute(f"PRAGMA foreign_key_list({table})")
        }
        columns = conn.execute(f"PRAGMA table_info({table})").fetchall()
        for i in (1, 2):
            row = {}
            for _, name, kind, _, _, is_key in columns:
                if name in parents:
                    row[name] = None if parents[name] == table else i
                elif kind == "INTEGER":
                    row[name] = i if is_key else i % 2
                elif kind == "REAL":
                    row[name] = i * 100.125
                else:
                    row[name] = f"{name} é'à {i}"
            conn.execute(
                f"INSERT INTO {table} ({', '.join(row)}) "
                f"VALUES ({', '.join('?' * len(row))})",
                list(row.values()),
            )
        todo.remove(table)
        done.add(table)
    # Déclenche la reprise des notes encaissées (v12).
    conn.execute("UPDATE paiements SET statut = 'encaisse' WHERE id = 1")
    conn.execute("INSERT INTO meta(key, value) VALUES ('printer_name', 'Imprimante é')")
    conn.commit()


def _load(sql, path):
    with closing(sqlite3.connect(path)) as conn:
        conn.executescript(sql.read_text(encoding="utf-8"))


def _rows(path):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        return {
            (table, row["_rowid"]): dict(row)
            for table in _tables(conn)
            for row in conn.execute(f"SELECT rowid AS _rowid, * FROM {table}")
            if dict(row).get("key") != "schema_version"
        }


def _schema(path):
    with closing(sqlite3.connect(path)) as conn:
        columns = {
            table: {c[1]: c[2:] for c in conn.execute(f"PRAGMA table_info({table})")}
            for table in _tables(conn)
        }
        indexes = {
            name
            for (name,) in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        return columns, indexes


def _dump(path):
    with closing(sqlite3.connect(path)) as conn:
        return list(conn.iterdump())


@pytest.fixture
def base(tmp_path, monkeypatch):
    """Base de la 1.4.3, dans un dossier d'application à part."""
    monkeypatch.setattr(db, "app_dir", lambda: tmp_path)
    monkeypatch.setattr(backup, "app_dir", lambda: tmp_path)
    path = tmp_path / "data" / "cabinet.db"
    path.parent.mkdir()
    _load(BASES / "v16.sql", path)
    return path


@pytest.mark.parametrize("sql", sorted(BASES.glob("v*.sql")), ids=lambda p: p.stem)
def test_ancienne_base_migre_sans_perte(sql, tmp_path, monkeypatch):
    monkeypatch.setattr(db, "app_dir", lambda: tmp_path)
    migrated, fresh = tmp_path / "migrated.db", tmp_path / "fresh.db"
    _load(sql, migrated)
    before = _rows(migrated)

    db.connect(migrated).close()
    db.connect(fresh).close()

    after = _rows(migrated)
    changed = {
        key: (row, after.get(key))
        for key, row in before.items()
        if not row.items() <= after.get(key, {}).items()
    }
    assert changed == {}
    # Une colonne ajoutée au schéma mais oubliée dans `_migrate` se verrait ici.
    assert _schema(migrated) == _schema(fresh)


def test_le_schema_actuel_a_sa_base_figee(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "app_dir", lambda: tmp_path)
    sql = BASES / f"v{db.SCHEMA_VERSION}.sql"
    assert sql.exists(), "Nouveau schéma : lancer python -m crm.tests.test_migrations"
    frozen, fresh = tmp_path / "frozen.db", tmp_path / "fresh.db"
    _load(sql, frozen)
    db.connect(fresh).close()

    assert _schema(frozen) == _schema(fresh), (
        "Schéma modifié : augmenter SCHEMA_VERSION"
    )
    assert {table for table, _ in _rows(frozen)} == set(_schema(fresh)[0])


def _fail(conn):
    conn.execute("ALTER TABLE patients DROP COLUMN notes")
    conn.execute("SELECT * FROM table_absente")


@pytest.mark.parametrize(
    "faulty",
    [_fail, lambda conn: conn.execute("DELETE FROM paiements")],
    ids=["erreur", "lignes_perdues"],
)
def test_migration_fautive_annulee_en_entier(base, monkeypatch, faulty):
    migrate, before = db._migrate, _dump(base)
    monkeypatch.setattr(db, "_migrate", lambda conn: (migrate(conn), faulty(conn)))

    for _ in range(2):  # relancer aussitôt ne doit pas abîmer la première copie
        with pytest.raises(db.MigrationError, match="n'ont pas été modifiées"):
            db.connect(base)

    assert _dump(base) == before
    copies = list((base.parents[1] / "backups" / "pre-migration").glob("*.db"))
    assert [_rows(copy) == _rows(base) for copy in copies] == [True, True]


def test_reconstruire_une_table_ne_vide_pas_les_autres(base, monkeypatch):
    def rebuild(conn):
        conn.execute("CREATE TABLE copie AS SELECT * FROM patients")
        conn.execute("DROP TABLE patients")
        conn.execute("ALTER TABLE copie RENAME TO patients")

    monkeypatch.setattr(db, "_migrate", rebuild)
    with closing(db.connect(base)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 2
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_copie_n_ecrase_ni_ne_supprime_une_copie(base):
    kept = base.with_name("copie.db")
    kept.write_bytes(b"bonne copie")
    with pytest.raises(FileExistsError):
        db.copy_database(base, kept)
    assert kept.read_bytes() == b"bonne copie"


def test_sauvegarde_saine_apres_un_arret_brutal(base):
    db.connect(base).close()
    with closing(sqlite3.connect(base)) as conn:
        conn.executemany(
            "INSERT INTO meta(key, value) VALUES (?, ?)",
            [(f"k{i}", "x" * 500) for i in range(2000)],
        )
        conn.commit()
    before = _dump(base)
    crash = (
        "import os, sqlite3, sys; c = sqlite3.connect(sys.argv[1]);"
        "c.execute('PRAGMA cache_size = 5');"
        "c.execute(\"UPDATE meta SET value = value || 'y'\"); os._exit(1)"
    )
    subprocess.run([sys.executable, "-c", crash, str(base)], check=False)
    assert base.with_name("cabinet.db-journal").exists()

    assert _dump(backup.backup_db()) == before


@pytest.mark.parametrize("leftover", [None, b""], ids=["absente", "fichier_vide"])
def test_base_disparue_jamais_remplacee_par_une_vide(base, leftover):
    db.connect(base).close()
    copy = backup.backup_db()
    base.unlink()
    if leftover is not None:
        base.write_bytes(leftover)

    with pytest.raises(db.DatabaseMissingError, match="sauvegarde la plus récente"):
        db.connect()

    assert db.is_blank(base)
    assert backup.backup_db() is None
    copy.replace(base)  # la procédure affichée à l'utilisateur
    with closing(db.connect()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 2


def test_premier_lancement_cree_la_base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "app_dir", lambda: tmp_path)
    db.connect().close()
    assert db._read_schema_version(db.default_db_path()) == db.SCHEMA_VERSION


def test_version_illisible_refusee(base):
    base.write_bytes(b"ceci n'est pas une base SQLite" * 100)
    with pytest.raises(sqlite3.DatabaseError):
        db.connect(base)


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        with closing(db.connect(Path(folder) / "base.db")) as filled:
            _fill(filled)
            target = BASES / f"v{db.SCHEMA_VERSION}.sql"
            target.write_text(
                "\n".join(filled.iterdump()) + "\n", encoding="utf-8", newline="\n"
            )
    print(target)
