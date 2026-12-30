"""The door for the first start: the Data Sources, and the facts of the old app, written by the feature that owns them."""

import json
from collections.abc import Mapping
from pathlib import Path

from backend.src.features.sync import first_rows, repository
from backend.src.features.sync.rules import grade
from backend.src.shared.db import Connection
from backend.src.shared.ids import new_id
from backend.src.shared.texts import MOST


def add_missing_sources(conn: Connection, changelog: Path) -> int:
    return first_rows.add_data_sources(conn, first_rows.data_source_seed(changelog))


def company_of(conn: Connection, isin: str, name: object, now_ms: int) -> str:
    """The company of the ISIN; a new one gets the name of the old app."""
    code = isin[3:7]
    row = first_rows.company(conn, code)
    if row is None:
        row = new_id(now_ms)
        first_rows.add_company(conn, row, code, name)
    return row


def known_bond(conn: Connection, isin: str) -> str | None:
    return repository.bond_id(conn, isin)


def add_bond(conn: Connection, values: Mapping[str, object], now_ms: int) -> str:
    row = new_id(now_ms)
    told = {"id": row, "field_sources": json.dumps({"all": "oldApp"}), "last_fetched_at": now_ms}
    first_rows.add_bond(conn, {**values, **told})
    return row


def add_rating(conn: Connection, bond: str, agency: tuple[str, str | None], sent: str, now_ms: int) -> None:
    """A rating of the old app has no website and no day (FEAT-237); an unknown grade is kept as text only."""
    values: dict[str, object] = {
        "id": new_id(now_ms),
        "bond_instrument_id": bond,
        "rating_agency": agency[0],
        "agency_name": agency[1],
        "grade": grade(sent),
        "sent_grade": sent[:MOST].strip(),
        "seen_at": now_ms,
    }
    first_rows.add_rating(conn, values)
