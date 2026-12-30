"""The only place that writes the table of the alerts. A Sync raises and ends them, the owner dismisses them, and the
first start leaves reminders; no feature owns them alone. Each function runs inside the caller's transaction."""

import datetime as dt
import sqlite3
from collections.abc import Mapping

ADD = (
    "INSERT INTO alert ("
    "id, bond_instrument_id, alert_type, severity, direction, message, raised_at, rating_agency, agency_name, "
    "old_grade, new_grade, changed_on"
    ") VALUES ("
    ":id, :bond_instrument_id, :alert_type, :severity, :direction, :message, :raised_at, :rating_agency, "
    ":agency_name, :old_grade, :new_grade, :changed_on"
    ")"
)
CHANGE = {
    "ended_at": "UPDATE alert SET ended_at = ? WHERE id = ?",
    "changed_on": "UPDATE alert SET changed_on = ? WHERE id = ?",
}


def add(conn: sqlite3.Connection, row: Mapping[str, object]) -> None:
    conn.execute(ADD, row)


def change(conn: sqlite3.Connection, row: str, column: str, value: int | dt.date) -> None:
    conn.execute(CHANGE[column], (value.isoformat() if isinstance(value, dt.date) else value, row))


def remind(conn: sqlite3.Connection, row: str, said: tuple[str, str], now_ms: int) -> None:
    """`said` is the title and the message."""
    conn.execute(
        "INSERT INTO alert (id, alert_type, severity, title, message, raised_at)"
        " VALUES (?, 'fetchFailed', 'Reminder', ?, ?, ?)",
        (row, *said, now_ms),
    )


def dismiss(conn: sqlite3.Connection, row: str, now_ms: int) -> bool:
    """A second Dismiss keeps the time of the first."""
    done = conn.execute(
        "UPDATE alert SET dismissed_at = coalesce(dismissed_at, ?), updated_at = ? WHERE id = ?", (now_ms, now_ms, row)
    )
    return done.rowcount == 1


def drop_of_bond(conn: sqlite3.Connection, bond: str) -> None:
    conn.execute("DELETE FROM alert WHERE bond_instrument_id = ?", (bond,))


def drop_reminders(conn: sqlite3.Connection, title: str, begins: str) -> None:
    conn.execute(
        "DELETE FROM alert WHERE bond_instrument_id IS NULL AND title = ? AND substr(message, 1, ?) = ?",
        (title, len(begins), begins),
    )
