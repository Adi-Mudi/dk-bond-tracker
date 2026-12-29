"""The statements of the history of a bond: what the websites changed, and the last look of the owner (FE-D-51)."""

import sqlite3
from collections.abc import Iterable

from backend.src.features.sync.columns import as_text
from backend.src.features.sync.joining import FactChange
from backend.src.features.sync.repository import COLUMNS, insert, source_ids
from backend.src.shared.ids import new_id


def add_changes(conn: sqlite3.Connection, bond: str, facts: Iterable[FactChange], now_ms: int) -> int:
    """Writes the history of the facts and answers how many rows are new."""
    ids, written, at = source_ids(conn), 0, free_moment(conn, bond, now_ms)
    for one in facts:
        row: dict[str, object] = {
            "id": new_id(now_ms),
            "bond_instrument_id": bond,
            "data_source_id": ids[one.source],
            "changed_field": COLUMNS.get(one.fact, one.fact),
            "old_value": as_text(one.old),
            "new_value": as_text(one.new),
            "changed_at": at,
        }
        written += insert(conn, "instrument_change", row)
    return written


def free_moment(conn: sqlite3.Connection, bond: str, now_ms: int) -> int:
    """This moment, or one after the last change, the last look and the first Save: also with a wrong clock a change is new."""
    row = conn.execute(
        "SELECT max(coalesce((SELECT max(h.changed_at) FROM instrument_change h WHERE h.bond_instrument_id = b.id), 0),"
        " coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0),"
        " coalesce(b.changes_seen_at, 0)) FROM bond_instrument b WHERE b.id = ?",
        (bond,),
    ).fetchone()
    return max(now_ms, int(row[0]) + 1)


def moments(conn: sqlite3.Connection, isin: str) -> tuple[str | None, int, int, int]:
    """The bond, its first Save, the last look at its Details and its last Fetch or Sync; 0 when there was none."""
    row = conn.execute(
        "SELECT b.id, coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0),"
        " coalesce(b.changes_seen_at, 0), coalesce(b.last_fetched_at, 0) FROM bond_instrument b WHERE b.isin = ?",
        (isin,),
    ).fetchone()
    return tuple(row) if row else (None, 0, 0, 0)


def changes_after(conn: sqlite3.Connection, bond: str, at_ms: int) -> list[tuple[str, str | None, str | None, int]]:
    """The history of a bond after a moment, the oldest first."""
    rows = conn.execute(
        "SELECT changed_field, old_value, new_value, changed_at FROM instrument_change"
        " WHERE bond_instrument_id = ? AND changed_at > ? ORDER BY changed_at, id",
        (bond, at_ms),
    )
    return [tuple(row) for row in rows]


def keep_seen(conn: sqlite3.Connection, isin: str, now_ms: int) -> None:
    """Every change of now is seen, also one from a time when the clock of the phone was ahead."""
    conn.execute(
        "UPDATE bond_instrument SET changes_seen_at = max(?, coalesce((SELECT max(h.changed_at)"
        " FROM instrument_change h WHERE h.bond_instrument_id = bond_instrument.id), 0)) WHERE isin = ?",
        (now_ms, isin),
    )
