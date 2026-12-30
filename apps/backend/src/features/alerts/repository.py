"""The only place with the statements of the alert feed. Each function runs inside the caller's transaction."""

import sqlite3
from collections.abc import Sequence

from backend.src.features.alerts.rules import Alert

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


def feed(conn: sqlite3.Connection) -> Sequence[Alert]:
    """Every alert that still stands: the dangerous first, in each group the newest first."""
    rows = conn.execute(STANDS)
    return [Alert(*row) for row in rows]
