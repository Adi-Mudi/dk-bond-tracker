"""The statements of the history of a bond: what the websites changed, and the last look of the owner (FE-D-51)."""

import json
import sqlite3
from collections.abc import Iterable, Mapping

from backend.src.features.sync.columns import as_text
from backend.src.features.sync.joining import FactChange
from backend.src.features.sync.repository import COLUMNS, source_ids
from backend.src.features.sync.statements import ADD_CHANGE
from backend.src.shared.ids import new_id

Change = tuple[str, str | None, str | None, int]  # the column, the old and the new value, the moment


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
        written += conn.execute(ADD_CHANGE, row).rowcount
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


def changes_after(conn: sqlite3.Connection, moments: Mapping[str, int]) -> dict[str, list[Change]]:
    """The history of each bond after its own moment, by the id of the bond, the oldest first."""
    rows = conn.execute(
        "SELECT h.bond_instrument_id, h.changed_field, h.old_value, h.new_value, h.changed_at"
        " FROM json_each(?) a JOIN instrument_change h ON h.bond_instrument_id = a.key AND h.changed_at > a.value"
        " ORDER BY h.bond_instrument_id, h.changed_at, h.id",
        (json.dumps(dict(moments)),),
    )
    found: dict[str, list[Change]] = {}
    for bond, column, old, new, at in rows:
        found.setdefault(bond, []).append((column, old, new, at))
    return found


def keep_seen(conn: sqlite3.Connection, isin: str, now_ms: int) -> None:
    """Every change of now is seen, also one from a time when the clock of the phone was ahead."""
    conn.execute(
        "UPDATE bond_instrument SET changes_seen_at = max(?, coalesce((SELECT max(h.changed_at)"
        " FROM instrument_change h WHERE h.bond_instrument_id = bond_instrument.id), 0)) WHERE isin = ?",
        (now_ms, isin),
    )
