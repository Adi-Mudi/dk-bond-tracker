"""The six columns of the asset cover in the database: both upgrades, the view and the clean-up (FEAT-240 XC-17)."""

import datetime as dt
from contextlib import closing
from dataclasses import replace
from decimal import Decimal

import pytest
from backend.src.features.sync import storing
from backend.src.shared.db import Database
from stored import INDIA, MERGED, OWNER, Phone, bond_a, d, rated, says
from test_feat237_store_upgrade import CHANGELOG, add, add_bond, add_owner_rows, content, older, uid, version

COVER = ("cover_percent", "cover_kind", "cover_description")
TEXT = "First charge on the receivables of the lender."
COVERED = {"secured": True, "cover_percent": Decimal(110), "cover_kind": "principal", "cover_text": TEXT}


@pytest.mark.parametrize("left_out", [("v002", "v003"), ("v003",)], ids=["version 1", "version 2"])
def test_FEAT240_XC17_TC60_the_upgrade_keeps_every_bond_and_leaves_the_cover_empty(tmp_path, left_out):
    file = tmp_path / "bonds.db"
    database = Database(file, older(tmp_path, *left_out))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
            conn.execute("UPDATE bond_instrument SET is_secured = ? WHERE id = ?", ((1, 0, None)[n % 3], uid("B", n)))
        add_owner_rows(conn)
        nsdl = conn.execute("SELECT id FROM data_source WHERE source_code = 'nsdl'").fetchone()[0]
        add(conn, "fetch_run", id=uid("F"), started_at=1, trigger_code="isinEntry")
        raw = {"fetch_run_id": uid("F"), "bond_instrument_id": uid("B"), "data_source_id": nsdl}
        add(conn, "source_snapshot", **raw, fetch_outcome="ok", fetched_at=1)
        conn.execute("COMMIT")
    before = content(file)
    assert version(file) < 3
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert version(file) == 3
    for table, rows in before.items():
        if table == "data_source":  # the list of websites is ours: version 2 adds websites and their limits
            assert {row["id"] for row in rows} <= {row["id"] for row in after[table]}
            continue
        now = [{name: row[name] for name in rows[0]} for row in after[table]] if rows else []
        assert now == rows, table
    for table in ("bond_instrument", "source_snapshot"):
        assert {row[name] for row in after[table] for name in COVER} == {None}
    with closing(database.connect(read_only=True)) as conn:
        seen = conn.execute("SELECT is_secured, cover_percent, website_cover_percent FROM v_bond_fact").fetchall()
        assert sorted((str(row[0]), row[1], row[2]) for row in seen) == [
            (word, None, None) for word in ("0", "1", "None") for _ in range(4)
        ]
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_FEAT240_XC17_TC65_an_own_value_of_security_hides_the_cover_of_the_website(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    phone.fetch(bond_a(**COVERED))
    [(bond,)] = phone.rows("SELECT id FROM bond_instrument")
    phone.run("INSERT INTO bond_position (id, bond_instrument_id, saved_at) VALUES (?, ?, 1)", uid("P"), bond)
    phone.run("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", uid("P"))
    names = ", ".join((*COVER, *(f"website_{name}" for name in COVER)))
    website = (1_100_000, "principal", TEXT)
    assert phone.rows(f"SELECT {names} FROM v_bond_fact") == [website * 2]  # noqa: S608 - fixed names
    phone.run("UPDATE bond_position SET own_values = '{\"is_secured\": 1}'")
    assert phone.rows(f"SELECT {names} FROM v_bond_fact") == [(None, None, None, *website)]  # noqa: S608 - fixed names


def test_FEAT240_XC17_TC59_the_cover_goes_with_the_bond(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    phone.fetch(bond_a(**COVERED))
    phone.fetch(bond_a(**(COVERED | {"cover_percent": Decimal(60)})))
    [(bond,)] = phone.rows("SELECT id FROM bond_instrument")
    assert phone.rows("SELECT count(*) FROM instrument_change") == [(1,)]
    file = phone.database.file
    with closing(phone.database.connect(read_only=True)) as other:
        other.execute("SELECT count(*) FROM bond_instrument").fetchone()
        storing.clean_up(phone.database, phone.now + dt.timedelta(hours=30))
        assert not any(phone.rows(f"SELECT * FROM {table}") for table in MERGED)  # noqa: S608 - fixed names
        for one in (file, file.with_name("bonds.db-wal")):
            assert not one.exists() or TEXT.encode() not in one.read_bytes()
    found = phone.fetch(bond_a(secured=True))
    assert (found.facts.cover_percent, found.facts.cover_text, found.stale) == (None, None, False)
    assert phone.rows("SELECT id FROM bond_instrument") != [(bond,)]


def test_FEAT240_XC25_TC84_a_second_fetch_and_the_reading_write_no_result(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    answers = (
        bond_a("nse", rated("AA-", "care", d(10, 11), watch="Negative"), rated("A", "icra")),
        says("bse", rated("AA+", "care", d(10, 11, 2020)), rated("A", "icra")),
    )
    first = phone.fetch(*answers)
    tables = ("bond_instrument", "instrument_change", *OWNER)
    ratings = (
        "SELECT rating_agency, grade, rated_on, statement_kind, first_seen_at FROM instrument_rating ORDER BY 1, 2, 3"
    )
    before = (
        {name: rows for name, rows in phone.content(*tables).items() if name != "bond_instrument"},
        phone.rows(ratings),
    )
    phone.now = dt.datetime(2026, 12, 21, 9, tzinfo=INDIA)
    second = phone.fetch(*answers)
    after = (
        {name: rows for name, rows in phone.content(*tables).items() if name != "bond_instrument"},
        phone.rows(ratings),
    )
    assert {one.said_on for one in second.story.ratings} == {d(21)}
    kept = replace(second.story, ratings=tuple(replace(one, said_on=d(20)) for one in second.story.ratings))
    assert kept == first.story and first.story.signals and first.story.watches
    assert after == before
