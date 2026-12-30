"""The only place with the statements of the alert feed. Each function runs inside the caller's transaction."""

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

OPEN = "a.dismissed_at IS NULL AND a.ended_at IS NULL"
RANK = "CASE a.severity WHEN 'Danger' THEN 0 WHEN 'Mismatch' THEN 1 ELSE 2 END"
FEED = (
    "SELECT a.id, a.raised_at, a.severity, a.title, a.body, a.message, a.is_read, a.direction, a.rating_agency,"
    " a.agency_name, a.old_grade, a.new_grade, a.changed_on, b.isin, p.id, f.company_name FROM alert a"
    " LEFT JOIN bond_instrument b ON b.id = a.bond_instrument_id"
    " LEFT JOIN bond_position p ON p.id = coalesce(a.holding_id, (SELECT v.bond_position_id FROM v_bond_position v"
    " WHERE v.bond_instrument_id = a.bond_instrument_id ORDER BY v.is_active DESC, v.saved_at, v.bond_position_id LIMIT 1))"
    " LEFT JOIN v_bond_fact f ON f.bond_position_id = p.id"
)
STANDS = FEED + " WHERE " + OPEN + " ORDER BY " + RANK + ", a.raised_at DESC, a.id DESC"


@dataclass(frozen=True)
class Alert:
    row: str
    raised_at: int
    severity: str
    title: str | None
    body: str | None
    message: str
    is_read: int
    direction: str | None
    agency: str | None
    agency_name: str | None
    before: str | None
    to: str | None
    on: str | None
    isin: str | None
    bond_id: str | None
    company: str | None


def feed(conn: sqlite3.Connection) -> Sequence[Alert]:
    """Every alert that still stands: the dangerous first, in each group the newest first."""
    rows = conn.execute(STANDS)
    return [Alert(*row) for row in rows]


def dismiss(conn: sqlite3.Connection, row: str, now_ms: int) -> bool:
    """A second Dismiss keeps the time of the first."""
    done = conn.execute(
        "UPDATE alert SET dismissed_at = coalesce(dismissed_at, ?), updated_at = ? WHERE id = ?", (now_ms, now_ms, row)
    )
    return done.rowcount == 1
