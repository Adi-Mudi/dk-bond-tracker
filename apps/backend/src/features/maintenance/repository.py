"""Writes of the first start: the starting rows that are still missing (FEAT-236 FR-001, FR-002; legacy import §2 step 7).

Data operations only. The 11 Data Sources come from the seed file of the database steps (040_seed_reference.sql), so
the rows written again are the same rows, with the same ids, as the migration wrote."""

import re
import sqlite3
from pathlib import Path

SEED = re.compile(r"^INSERT INTO data_source \([^)]*\) VALUES \(.*\);$", re.MULTILINE)


def data_source_seed(changelog: Path) -> list[str]:
    """The seed statements of the Data Sources, each made safe to run again."""
    found: list[str] = []
    for file in sorted(changelog.rglob("*seed*.sql")):
        found += [
            line[:-1] + " ON CONFLICT (source_code) DO NOTHING"
            for line in SEED.findall(file.read_text(encoding="utf-8"))
        ]
    return found


def add_data_sources(conn: sqlite3.Connection, statements: list[str]) -> int:
    """Writes the Data Sources that are missing; returns how many."""
    before = conn.total_changes
    for sql in statements:
        conn.execute(sql)
    return conn.total_changes - before


def add_app_settings(conn: sqlite3.Connection, row_id: str, install_key: str) -> int:
    cur = conn.execute(
        "INSERT INTO app_settings (id, install_key) SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM app_settings)",
        (row_id, install_key),
    )
    return cur.rowcount


def add_update_check(conn: sqlite3.Connection, row_id: str) -> int:
    """The single Update Check row, with the install key of App Settings (checkStatus notChecked by default)."""
    cur = conn.execute(
        "INSERT INTO update_check (id, install_key) SELECT ?, install_key FROM app_settings"
        " WHERE NOT EXISTS (SELECT 1 FROM update_check) LIMIT 1",
        (row_id,),
    )
    return cur.rowcount


def table_counts(conn: sqlite3.Connection, tables: tuple[str, ...]) -> dict[str, int]:
    return {t: int(conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]) for t in tables}  # noqa: S608 - names from the code
