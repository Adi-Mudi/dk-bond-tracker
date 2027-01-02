"""The bought bond of the update test: an older database takes it by its own rules, and each lost row is found."""

import datetime as dt
import sqlite3
from contextlib import closing

import bought_data
import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, NOW, add, add_bond, older, uid

TODAY = dt.date(2027, 1, 1)


@pytest.fixture
def old(tmp_path, monkeypatch):
    """The database of an older app (version 3) with the bought bond in it."""
    file = tmp_path / "bonds.db"
    Database(file, older(tmp_path, "v004")).prepare()
    with closing(sqlite3.connect(file)) as conn, conn:
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        add_bond(conn, 0)
        watched = {"id": uid("P"), "bond_instrument_id": uid("B"), "broker_name": "Zerodha", "saved_at": NOW}
        add(conn, "bond_position", **watched)
        add(conn, "watchlist_entry", bond_position_id=uid("P"))
        monkeypatch.setattr(bought_data, "LIKE", conn.execute("SELECT isin FROM bond_instrument").fetchone()[0])
        facts = ("halfYearly", "2029-06-19", 15)
        conn.execute("UPDATE bond_instrument SET payout_cycle = ?, maturity_on = ?, credit_day = ?", facts)
    bought_data.add(file, TODAY)
    return file


def copy_of(file):
    copy = file.with_name("later.db")
    with closing(sqlite3.connect(file)) as conn, closing(sqlite3.connect(copy)) as other:
        conn.backup(other)
    return copy


def write(file, order):
    with closing(sqlite3.connect(file)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(order)


def test_FEAT098_TC39_the_bought_bond_of_an_older_app_has_one_payout_open(old):
    with closing(sqlite3.connect(old)) as conn:
        assert conn.execute("PRAGMA user_version").fetchone() == (3,)
        assert conn.execute("SELECT purchase_on, quantity, invested_minor FROM holding").fetchall() == [
            ("2025-11-01", 1, bought_data.INVESTED)
        ]
        assert conn.execute("SELECT payout_month FROM monthly_payment ORDER BY 1").fetchall() == [
            ("2025-12",),
            ("2026-06",),
        ]
        assert conn.execute("SELECT count(*) FROM watchlist_entry WHERE moved_at IS NOT NULL").fetchone() == (1,)


def test_FEAT098_TC39_the_update_to_today_keeps_the_bought_bond(old):
    kept = copy_of(old)
    Database(old, CHANGELOG).prepare()
    assert [one for one in bought_data.same(kept, old) if one.split(":")[0] in bought_data.OF_THE_PAGES] == []


def test_FEAT098_TC39_an_untouched_database_is_the_same(old, capsys):
    assert bought_data.main(["same", str(old), str(copy_of(old))]) == 0
    assert "still the same" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("order", "said"),
    [
        ("UPDATE goal SET goal_name = 'Other'", "goal: 1 rows are new or changed"),
        ("UPDATE monthly_payment SET received_minor = received_minor - 1", "monthly_payment: 2 rows are new"),
        ("DROP TABLE monthly_payment", "monthly_payment: no longer there"),
    ],
)
def test_FEAT098_TC39_a_planted_fault_is_found(old, order, said):
    later = copy_of(old)
    with closing(sqlite3.connect(later)) as conn, conn:
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'").fetchall():
            conn.execute(f"DROP TRIGGER {name}")
    write(later, order)
    assert any(said in one for one in bought_data.same(old, later))


def test_FEAT098_TC39_an_empty_database_proves_nothing(tmp_path):
    file = tmp_path / "empty.db"
    Database(file, CHANGELOG).prepare()
    empty = [one for one in bought_data.same(file, file) if one.endswith("nothing in it before")]
    assert len(empty) == len(bought_data.OF_THE_PAGES)


def test_FEAT098_TC39_a_wrong_call_says_how(capsys):
    assert bought_data.main(["what"]) == 2
    assert "bought_data.py add <db>" in capsys.readouterr().out
