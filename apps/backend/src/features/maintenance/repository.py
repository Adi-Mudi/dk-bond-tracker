"""The statements of the first start in the new database: the one Update Check row, and the counts and the transaction of
the import (FEAT-236; legacy import §2). The tables of the other features are written by these themselves."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

COUNT = {
    "issuer_company": "SELECT count(*) FROM issuer_company",
    "bond_instrument": "SELECT count(*) FROM bond_instrument",
    "goal": "SELECT count(*) FROM goal",
    "bond_position": "SELECT count(*) FROM bond_position",
    "watchlist_entry": "SELECT count(*) FROM watchlist_entry",
    "holding": "SELECT count(*) FROM holding",
    "monthly_payment": "SELECT count(*) FROM monthly_payment",
    "alert": "SELECT count(*) FROM alert",
}


def add_update_check(conn: sqlite3.Connection, row_id: str) -> int:
    """The single Update Check row, with the install key of App Settings (checkStatus notChecked by default)."""
    cur = conn.execute(
        "INSERT INTO update_check (id, install_key) SELECT ?, install_key FROM app_settings"
        " WHERE NOT EXISTS (SELECT 1 FROM update_check) LIMIT 1",
        (row_id,),
    )
    return cur.rowcount


def table_counts(conn: sqlite3.Connection, tables: tuple[str, ...]) -> dict[str, int]:
    return {t: int(conn.execute(COUNT[t]).fetchone()[0]) for t in tables}


@contextmanager
def whole(conn: sqlite3.Connection) -> Iterator[None]:
    """One transaction: everything in it is stored, or nothing."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


@contextmanager
def one_bond(conn: sqlite3.Connection) -> Iterator[None]:
    """A part of the transaction: after a fault only its own rows are gone."""
    conn.execute("SAVEPOINT one")
    try:
        yield
        conn.execute("RELEASE one")
    except (ValueError, sqlite3.IntegrityError):
        conn.execute("ROLLBACK TO one")
        conn.execute("RELEASE one")
        raise


def has_broken_links(conn: sqlite3.Connection) -> bool:
    return bool(conn.execute("PRAGMA foreign_key_check").fetchall())


def empty_log(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def company_limit(conn: sqlite3.Connection) -> int:
    asked = "SELECT company_limit_minor + company_limit_buffer_minor FROM app_settings"
    return int(conn.execute(asked).fetchone()[0])
