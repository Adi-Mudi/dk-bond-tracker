"""Version 8: a first payout can be "not for me". Every upgrade keeps every row and every sum (CR-080, FEAT-033)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, NOW, add, add_bond, add_owner_rows, content, older, uid, version

INTEREST = {"payment_type": "interestAfterTds", "received_minor": 72_000, "tds_minor": 8_000, "principal_minor": 0}
LAST = {"payment_type": "maturityRedemption", "received_minor": 1_000_000, "tds_minor": 0, "principal_minor": 1_000_000}
NOTHING = {"payment_type": "interestAfterTds", "received_minor": 0, "tds_minor": 0, "principal_minor": 0}
SAVED = {"remarks_chip": "other", "recorded_at": NOW}
EXIT = {
    "payment_type": "earlyExit",
    "exit_on": "2026-12-20",
    "liquidation_proceeds_minor": 99_000,
    "exit_reason_chip": "secondaryMarketSale",
    "exit_remark": "sold",
    "recorded_at": NOW,
}
SUMS = "SELECT count(*), sum(received_minor), sum(tds_minor), sum(principal_minor) FROM monthly_payment"


def pay(conn, holding, month, cycle, **values):
    row = {"id": uid("N", holding * 100 + cycle), "holding_id": uid("P", holding), "payout_month": month}
    add(conn, "monthly_payment", **row, cycle_number=cycle, **values)


def sums(file):
    with closing(sqlite3.connect(file)) as conn:
        return conn.execute(SUMS).fetchone()


@pytest.fixture(params=range(1, 8), ids=[f"from {n}" for n in range(1, 8)])
def before(request, tmp_path):
    """A file of an older version with open, saved, finished and sold bonds."""
    database = Database(tmp_path / "bonds.db", older(tmp_path, f"v{request.param + 1:03d}"))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
        add_owner_rows(conn)
        pay(conn, 0, "2026-12", 1, **INTEREST, **SAVED)
        pay(conn, 1, "2026-12", 1, **LAST, **SAVED)
        pay(conn, 2, "2026-12", 1, **EXIT)
        conn.execute("COMMIT")
    return tmp_path, content(tmp_path / "bonds.db"), request.param


def test_FEAT033_an_upgrade_keeps_every_row_and_every_sum(before):
    folder, rows, old = before
    file = folder / "bonds.db"
    was = sums(file)
    assert (version(file), len(rows["monthly_payment"])) == (old, 33)
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert (version(file), sums(file)) == (8, was)
    assert {row["is_not_for_me"] for row in after["monthly_payment"]} == {0}
    for table, kept in rows.items():
        names = set(kept[0]) if kept else set()
        if (old, table) == (1, "data_source"):
            names -= {"priority_rank", "updated_at", "row_version"}  # version 2 gave the websites a new order (CR-024)
        assert [{n: row[n] for n in names} for row in after[table][: len(kept)]] == [
            {n: row[n] for n in names} for row in kept
        ], table
        assert table == "data_source" or len(after[table]) == len(kept), table
    copy = folder / "bonds.before-v8.db"
    assert (version(copy), content(copy)) == (old, rows)


@pytest.fixture
def conn(tmp_path):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
        add_owner_rows(conn)
        yield conn


def test_FEAT033_a_first_payout_can_be_not_for_me(conn):
    pay(conn, 0, "2026-12", 1, **NOTHING, **SAVED, is_not_for_me=1)
    assert conn.execute("SELECT is_not_for_me, received_minor FROM v_payment WHERE is_paid").fetchall() == [(1, 0)]
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        pay(conn, 0, "2026-12", 2, **INTEREST, **SAVED)
    pay(conn, 0, "2026-11", 2, **INTEREST, **SAVED)


@pytest.mark.parametrize(
    "wrong",
    [
        {"cycle_number": 2},
        {"received_minor": 1},
        {"received_minor": 9, "tds_minor": 1},
        {"received_minor": 1, "principal_minor": 1},
        {"recorded_at": None, "remarks_chip": None} | dict.fromkeys(("received_minor", "tds_minor", "principal_minor")),
        {"payment_type": "maturityRedemption"},
        {"remarks_chip": None} | dict.fromkeys(("received_minor", "tds_minor", "principal_minor")) | EXIT,
        {"is_not_for_me": 2},
        {"is_not_for_me": -1},
        {"is_not_for_me": None},
    ],
    ids="cycle 2|an amount|TDS|principal|not saved|the end of the bond|an exit|2|-1|empty".split("|"),
)
def test_FEAT033_every_other_payment_cannot_be_not_for_me(conn, wrong):
    row = {"holding_id": uid("P"), "payout_month": "2026-12", "cycle_number": 1, **NOTHING, **SAVED, "is_not_for_me": 1}
    with pytest.raises(sqlite3.IntegrityError, match="is_not_for_me"):
        add(conn, "monthly_payment", id=uid("N"), **{**row, **wrong})
    add(conn, "monthly_payment", id=uid("N"), **row)


@pytest.mark.parametrize("first", [0, 1])
def test_FEAT033_a_saved_payment_never_changes_to_or_from_not_for_me(conn, first):
    """Also with all amounts 0, where the check of the column has nothing to refuse: this is rule B7."""
    pay(conn, 0, "2026-12", 1, **NOTHING, **SAVED, is_not_for_me=first)
    with pytest.raises(sqlite3.IntegrityError, match="B7: DBC-25"):
        conn.execute("UPDATE monthly_payment SET is_not_for_me = 1 - is_not_for_me WHERE payout_month = '2026-12'")


def test_FEAT033_an_open_row_is_saved_as_not_for_me_in_one_step(conn):
    conn.execute(
        "UPDATE monthly_payment SET received_minor = 0, tds_minor = 0, principal_minor = 0, remarks_chip = 'other',"
        " recorded_at = 1, payment_type = 'interestAfterTds', is_not_for_me = 1 WHERE id = ?",
        (uid("M", 1),),
    )
    assert conn.execute("SELECT count(*) FROM monthly_payment WHERE is_not_for_me").fetchone() == (1,)
