"""Writes of the first start: the starting rows that are still missing (FEAT-236 FR-001, FR-002; legacy import §2 step 7).

Data operations only. The 17 Data Sources come from the seed files of the database steps (040_seed_reference.sql), so
the rows written again are the same rows, with the same ids, as the migration wrote."""

import re
import sqlite3
from pathlib import Path

SEED = re.compile(r"^INSERT INTO data_source \([^)]*\) VALUES \(.*\);$", re.MULTILINE)
RANK = re.compile(r"^UPDATE data_source SET priority_rank = (\d+) WHERE source_code = '\w+'(?=;$)", re.MULTILINE)
COUNT = {
    "data_source": "SELECT count(*) FROM data_source",
    "issuer_company": "SELECT count(*) FROM issuer_company",
    "bond_instrument": "SELECT count(*) FROM bond_instrument",
    "goal": "SELECT count(*) FROM goal",
    "bond_position": "SELECT count(*) FROM bond_position",
    "watchlist_entry": "SELECT count(*) FROM watchlist_entry",
    "holding": "SELECT count(*) FROM holding",
    "monthly_payment": "SELECT count(*) FROM monthly_payment",
    "alert": "SELECT count(*) FROM alert",
}


def data_source_seed(changelog: Path) -> list[str]:
    """The seed statements of the Data Sources, each made safe to run again."""
    found: list[str] = []
    for file in sorted(changelog.rglob("*seed*.sql")):
        text = file.read_text(encoding="utf-8")
        found += [line[:-1] + " ON CONFLICT (source_code) DO NOTHING" for line in SEED.findall(text)]
        found += [f"{m[0]} AND priority_rank <> {m[1]}" for m in RANK.finditer(text)]
    return found


def add_data_sources(conn: sqlite3.Connection, statements: list[str]) -> int:
    """Writes the Data Sources that are missing; returns how many."""
    before = table_counts(conn, ("data_source",))["data_source"]
    for sql in statements:
        conn.execute(sql)
    return table_counts(conn, ("data_source",))["data_source"] - before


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
    return {t: int(conn.execute(COUNT[t]).fetchone()[0]) for t in tables}
