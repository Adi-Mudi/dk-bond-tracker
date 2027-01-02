"""The only place that writes the one row of the App Settings. Each function runs inside the caller's transaction."""

import sqlite3
from typing import NamedTuple


class Lock(NamedTuple):
    """The app lock and its pause: when it ends, when the phone was started, and how often. All three or none."""

    is_on: bool
    pause_ends_at: int | None = None
    boot_at: int | None = None
    boot_count: int | None = None


def add_missing(conn: sqlite3.Connection, row_id: str, install_key: str) -> int:
    return conn.execute(
        "INSERT INTO app_settings (id, install_key) SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM app_settings)",
        (row_id, install_key),
    ).rowcount


def keep_sort(conn: sqlite3.Connection, sort: str) -> None:
    conn.execute("UPDATE app_settings SET watchlist_sort = ?1 WHERE watchlist_sort <> ?1", (sort,))


def keep_amounts(conn: sqlite3.Connection, hidden: bool, hidden_at_start: bool) -> None:
    conn.execute(
        "UPDATE app_settings SET is_amounts_hidden = ?1, is_startup_amounts_hidden = ?2"
        " WHERE is_amounts_hidden <> ?1 OR is_startup_amounts_hidden <> ?2",
        (hidden, hidden_at_start),
    )


def keep_lock(conn: sqlite3.Connection, lock: Lock) -> bool:
    """False when all was so already."""
    done = conn.execute(
        "UPDATE app_settings SET is_biometric_lock_on = ?1, lock_pause_ends_at = ?2, lock_pause_boot_at = ?3,"
        " lock_pause_boot_count = ?4"
        " WHERE is_biometric_lock_on <> ?1 OR lock_pause_ends_at IS NOT ?2 OR lock_pause_boot_at IS NOT ?3"
        " OR lock_pause_boot_count IS NOT ?4",
        lock,
    )
    return done.rowcount > 0
