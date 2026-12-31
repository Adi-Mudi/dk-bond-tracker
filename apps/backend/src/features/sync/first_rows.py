"""The statements of the first start for the tables of this feature: the Data Sources that are missing, and what the old
app knew about a bond (FEAT-236). Each function runs inside the caller's transaction."""

import re
import sqlite3
from collections.abc import Mapping
from pathlib import Path

SEED = re.compile(r"^INSERT INTO data_source \([^)]*\) VALUES \(.*\);$", re.MULTILINE)
RANK = re.compile(r"^UPDATE data_source SET priority_rank = (\d+) WHERE source_code = '\w+'(?=;$)", re.MULTILINE)
ADD_BOND = (
    "INSERT INTO bond_instrument ("
    "id, isin, issuer_company_id, bond_name, issuer_type, is_secured, face_value_minor, coupon_percent, "
    "payout_cycle, maturity_on, listing_status, field_sources, last_fetched_at"
    ") VALUES ("
    ":id, :isin, :issuer_company_id, :bond_name, :issuer_type, :is_secured, :face_value_minor, :coupon_percent, "
    ":payout_cycle, :maturity_on, :listing_status, :field_sources, :last_fetched_at"
    ")"
)
ADD_RATING = (
    "INSERT INTO instrument_rating ("
    "id, bond_instrument_id, rating_agency, agency_name, statement_kind, grade, sent_grade, first_seen_at, last_seen_at"
    ") VALUES ("
    ":id, :bond_instrument_id, :rating_agency, :agency_name, 'valid', :grade, :sent_grade, :seen_at, :seen_at"
    ")"
)


def data_source_seed(changelog: Path) -> list[str]:
    """The seed statements of the Data Sources from the files of the database steps, each made safe to run again: the
    same rows, with the same ids, as the migration wrote."""
    found: list[str] = []
    for file in sorted(changelog.rglob("*seed*.sql")):
        text = file.read_text(encoding="utf-8")
        found += [line[:-1] + " ON CONFLICT (source_code) DO NOTHING" for line in SEED.findall(text)]
        found += [f"{m[0]} AND priority_rank <> {m[1]}" for m in RANK.finditer(text)]
    return found


def add_data_sources(conn: sqlite3.Connection, statements: list[str]) -> int:
    """Writes the Data Sources that are missing; returns how many."""
    before = sources(conn)
    for sql in statements:
        conn.execute(sql)
    return sources(conn) - before


def sources(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT count(*) FROM data_source").fetchone()[0])


def company(conn: sqlite3.Connection, code: str) -> str | None:
    row = conn.execute("SELECT id FROM issuer_company WHERE issuer_code = ?", (code,)).fetchone()
    return row[0] if row else None


def add_company(conn: sqlite3.Connection, row: str, code: str, name: object) -> None:
    conn.execute("INSERT INTO issuer_company (id, issuer_code, company_name) VALUES (?, ?, ?)", (row, code, name))


def add_bond(conn: sqlite3.Connection, values: Mapping[str, object]) -> None:
    conn.execute(ADD_BOND, values)


def add_rating(conn: sqlite3.Connection, values: Mapping[str, object]) -> None:
    conn.execute(ADD_RATING, values)
