"""The new column of version 5: every upgrade keeps every row, and the database refuses a wrong moment (CR-046)."""

import sqlite3
import time
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, NOW, add, add_bond, add_owner_rows, content, older, uid, version

LONGEST_UPGRADE_S = 5  # the engine has 10 s for its whole start; the phone is slower than the computer of the tests


@pytest.fixture(params=["v005", "v004", "v003"], ids=["from version 4", "from version 3", "from version 2"])
def before(request, tmp_path):
    database = Database(tmp_path / "bonds.db", older(tmp_path, request.param))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
        add_owner_rows(conn)
        conn.execute("COMMIT")
    return tmp_path, content(tmp_path / "bonds.db"), version(tmp_path / "bonds.db")


def test_FEAT047_XC4_TC26_an_upgrade_keeps_every_row(before):
    folder, rows, old = before
    file = folder / "bonds.db"
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert (old, version(file)) in ((4, 7), (3, 7), (2, 7))
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    assert {row["changes_seen_at"] for row in after["bond_instrument"]} == {None}
    copy = folder / "bonds.before-v7.db"
    assert (version(copy), content(copy)) == (old, rows)


def test_FEAT047_XC4_TC27_the_database_refuses_a_wrong_moment(before):
    file = before[0] / "bonds.db"
    Database(file, CHANGELOG).prepare()
    with closing(Database(file, CHANGELOG).connect()) as conn:
        for wrong in (0, -1, "yesterday"):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("UPDATE bond_instrument SET changes_seen_at = ?", (wrong,))


def add_many_rows(conn):
    """500 bonds, every one watched, 400 of them bought, with 25 payments each: 10,000 payments."""
    for n in range(500):
        add_bond(conn, n)
        add(conn, "bond_position", id=uid("P", n), bond_instrument_id=uid("B", n), broker_name="Groww", saved_at=NOW)
        add(conn, "watchlist_entry", bond_position_id=uid("P", n))
    for n in range(400):
        row = uid("P", n)
        add(conn, "holding", bond_position_id=row, purchase_on="2026-12-10", quantity=1, invested_minor=100_000)
        for cycle in range(25):
            add(
                conn,
                "monthly_payment",
                id=uid("M", n * 100 + cycle),
                holding_id=row,
                payout_month=f"{2027 + cycle // 12}-{cycle % 12 + 1:02d}",
                cycle_number=cycle + 1,
                payment_type="grossInterest",
            )


def test_FEAT047_XC4_TC53_500_bonds_and_10000_payments_upgrade_in_time(tmp_path, measured):
    file = tmp_path / "bonds.db"
    old = Database(file, older(tmp_path, "v003"))
    old.prepare()
    with closing(old.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        add_many_rows(conn)
        conn.execute("COMMIT")
    rows = content(file)
    assert (len(rows["bond_instrument"]), len(rows["monthly_payment"]), version(file)) == (500, 10_000, 2)
    began = time.perf_counter()
    Database(file, CHANGELOG).prepare()
    took = time.perf_counter() - began
    after = content(file)
    measured(f"upgrade 2 to {version(file)}, 500 bonds, 10,000 payments: {took:.2f} s with the safety copy")
    assert version(file) == 7
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    with closing(sqlite3.connect(file)) as conn:
        assert conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    copy = tmp_path / "bonds.before-v7.db"
    assert (version(copy), content(copy) == rows) == (2, True)
    assert took < LONGEST_UPGRADE_S
