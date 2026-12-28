"""The statements that read what the websites changed at a bond and keep the last look of the owner (FE-D-51)."""

import sqlite3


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
    conn.execute("UPDATE bond_instrument SET changes_seen_at = ? WHERE isin = ?", (now_ms, isin))
