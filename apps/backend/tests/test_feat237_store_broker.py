import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.shared.brokers import broker_key, clean_broker
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, NOW, add, add_bond, content, older, uid

ONE_BROKER = ("Zerodha-Kite", " zerodha kite ", "ZERODHA", "Zerodha- Kite")
WRITINGS = (
    *ONE_BROKER,
    "Kite",
    "zerodha\tkite",
    "Zerodha\u00a0Kite",
    "Zerodha  Kite",
    "Groww",
    "Kite Bonds",
    "\n ICICI  Direct\r\n",
    None,
)


def save(conn, entry, bond, broker, saved_at=NOW):
    add(
        conn,
        "bond_position",
        id=uid("P", entry),
        bond_instrument_id=uid("B", bond),
        broker_name=broker,
        saved_at=saved_at,
    )
    add(conn, "watchlist_entry", bond_position_id=uid("P", entry))


def rename(conn, entry, broker):
    conn.execute("UPDATE bond_position SET broker_name = ? WHERE id = ?", (broker, uid("P", entry)))


@pytest.fixture
def upgraded(tmp_path):
    file = tmp_path / "bonds.db"
    old = Database(file, older(tmp_path, "v003"))
    old.prepare()
    with closing(old.connect()) as conn:
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(4):
            add_bond(conn, n)
        save(conn, 0, 0, "Kite")
        for entry, broker in ((1, "Zerodha"), (2, "Kite")):
            save(conn, entry, 1, broker)
        for entry, broker in ((3, "Zerodha"), (4, "Kite"), (5, "Grip")):
            save(conn, entry, 2, broker)
    before = content(file)["bond_position"]
    new = Database(file, CHANGELOG)
    new.prepare()
    with closing(new.connect()) as conn:
        yield conn, before, tmp_path


def names(conn, bond):
    rows = conn.execute(
        "SELECT broker_name FROM bond_position WHERE bond_instrument_id = ? ORDER BY id", (uid("B", bond),)
    )
    return [row[0] for row in rows]


def test_FEAT237_XC13_TC45_saved_names_stay_and_count_as_one_broker(upgraded):
    conn, before, folder = upgraded
    after = content(folder / "bonds.db")["bond_position"]
    assert [{name: row[name] for name in before[0]} for row in after] == before
    keys = conn.execute(
        "SELECT broker_key FROM v_bond_position WHERE bond_instrument_id = ?", (uid("B", 1),)
    ).fetchall()
    assert keys == [("zerodha-kite",)] * 2


@pytest.mark.parametrize("broker", ONE_BROKER)
def test_FEAT237_XC13_TC46_another_writing_of_the_same_broker_is_refused(upgraded, broker):
    conn = upgraded[0]
    with pytest.raises(sqlite3.IntegrityError, match="B1"):
        save(conn, 9, 0, broker)
    save(conn, 10, 0, "Groww")
    with pytest.raises(sqlite3.IntegrityError, match="B1"):
        rename(conn, 10, broker)
    assert names(conn, 0) == ["Kite", "Groww"]


def test_FEAT237_XC13_TC47_another_broker_is_taken_and_no_broker_once(upgraded):
    conn = upgraded[0]
    save(conn, 9, 0, "Kite Bonds")
    save(conn, 10, 0, None)
    with pytest.raises(sqlite3.IntegrityError, match="B1"):
        save(conn, 11, 0, "  ")


def test_FEAT237_XC13_TC47_a_new_name_waits_until_the_twin_is_gone(upgraded):
    conn = upgraded[0]
    rename(conn, 0, "Zerodha-Kite")
    with pytest.raises(sqlite3.IntegrityError, match="B1"):
        rename(conn, 2, "Zerodha-Kite")
    conn.execute("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (uid("P", 1),))
    conn.execute("DELETE FROM bond_position WHERE id = ?", (uid("P", 1),))
    rename(conn, 2, "Zerodha-Kite")
    assert (names(conn, 0), names(conn, 1)) == (["Zerodha-Kite"], ["Zerodha-Kite"])


def buy(conn, entry):
    add(conn, "holding", bond_position_id=uid("P", entry), purchase_on="2026-12-10", quantity=1, invested_minor=1)


def test_FEAT237_XC13_TC48_a_move_keeps_the_bought_entry_with_its_name(upgraded):
    conn = upgraded[0]
    conn.execute("UPDATE bond_position SET source_note = 'a friend' WHERE id = ?", (uid("P", 4),))
    buy(conn, 4)
    rows = conn.execute(
        "SELECT broker_name, source_note FROM bond_position WHERE bond_instrument_id = ?", (uid("B", 2),)
    )
    assert rows.fetchall() == [("Kite", "a friend")]


@pytest.mark.parametrize("written", WRITINGS)
def test_FEAT237_XC13_TC50_engine_and_database_work_out_the_same_key(upgraded, written):
    conn, name = upgraded[0], clean_broker(written)
    save(conn, 9, 3, name)
    assert conn.execute("SELECT broker_key FROM bond_position WHERE id = ?", (uid("P", 9),)).fetchone()[
        0
    ] == broker_key(name)
    if written and "zerodha" in written.lower():
        assert broker_key(name) == "zerodha-kite"


def test_FEAT237_XC13_TC50_a_cleaned_name_has_only_plain_spaces():
    assert clean_broker("Zerodha\tKite\u00a0") == "Zerodha Kite"
    assert clean_broker("\n ICICI Direct\r\n") == "ICICI Direct"
    assert (clean_broker("  "), clean_broker(None)) == (None, None)


def test_FEAT237_AC8_TC22_entered_values_change_until_the_move(upgraded):
    conn = upgraded[0]
    own = json.dumps({"coupon_percent": 96_000})
    change = "UPDATE bond_position SET planned_quantity = ?, source_note = ?, own_values = ? WHERE id = ?"
    for values in ((5, "one", own), (6, "two", None), (7, None, own)):
        conn.execute(change, (*values, uid("P", 0)))
    buy(conn, 0)
    for column, value in (("planned_quantity", 8), ("own_values", None), ("own_values", "{}")):
        with pytest.raises(sqlite3.IntegrityError, match="B7"):
            conn.execute(f"UPDATE bond_position SET {column} = ? WHERE id = ?", (value, uid("P", 0)))  # noqa: S608 - names from this file
    conn.execute("UPDATE bond_position SET source_note = 'filled once' WHERE id = ?", (uid("P", 0),))


def fact(conn, entry):
    conn.row_factory = sqlite3.Row
    return dict(conn.execute("SELECT * FROM v_bond_fact WHERE bond_position_id = ?", (uid("P", entry),)).fetchone())


def test_FEAT237_AC8_TC22_the_view_gives_the_value_that_counts(upgraded):
    conn = upgraded[0]
    plain = fact(conn, 0)
    assert (plain["coupon_percent"], plain["maturity_on"], plain["has_no_end_date"]) == (95_000, "2032-01-19", 0)
    assert json.loads(plain["fact_sources"]) == {"all": "oldApp"}
    conn.execute("UPDATE bond_instrument SET credit_day = 15 WHERE id = ?", (uid("B", 0),))
    own = {"coupon_percent": 96_000, "maturity_on": "noEndDate", "payout_cycle": "atMaturity", "is_secured": 0}
    own["rating"] = {"grade": "A", "agency": "icra"}
    conn.execute("UPDATE bond_position SET own_values = ? WHERE id = ?", (json.dumps(own), uid("P", 0)))
    found = fact(conn, 0)
    assert (found["coupon_percent"], found["website_coupon_percent"], found["is_secured"]) == (96_000, 95_000, 0)
    assert (found["maturity_on"], found["has_no_end_date"], found["website_maturity_on"]) == (None, 1, "2032-01-19")
    assert (found["credit_day"], found["website_credit_day"]) == (None, 15)
    assert json.loads(found["fact_sources"]) == {"all": "oldApp", **dict.fromkeys(own, "user")}
