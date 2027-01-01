"""The only place that writes the one row of the App Settings. Each function runs inside the caller's transaction."""

import sqlite3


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
