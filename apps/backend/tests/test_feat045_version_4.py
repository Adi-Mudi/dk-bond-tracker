"""The two new columns of version 4: both upgrades keep every row, and the database refuses other words (CR-045)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, add, add_bond, add_owner_rows, content, older, uid, version

NEW = {"app_settings": "watchlist_sort", "bond_instrument": "is_deep_discount", "source_snapshot": "is_deep_discount"}


@pytest.fixture(params=["v004", "v003"], ids=["from version 3", "from version 2"])
def before(request, tmp_path):
    """A file of an older version with settings, bonds, entries and one raw answer, and its rows."""
    database = Database(tmp_path / "bonds.db", older(tmp_path, request.param))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
        add_owner_rows(conn)
        nsdl = conn.execute("SELECT id FROM data_source WHERE source_code = 'nsdl'").fetchone()[0]
        add(conn, "fetch_run", id=uid("F"), started_at=1, trigger_code="isinEntry")
        raw = {"fetch_run_id": uid("F"), "bond_instrument_id": uid("B"), "data_source_id": nsdl}
        add(conn, "source_snapshot", **raw, fetch_outcome="ok", fetched_at=1)
        conn.execute("COMMIT")
    return tmp_path, content(tmp_path / "bonds.db"), version(tmp_path / "bonds.db")


def test_FEAT045_AC3_TC9_an_upgrade_keeps_every_row_and_begins_with_months_left(before):
    folder, rows, old = before
    file = folder / "bonds.db"
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert (old, version(file)) in ((3, 5), (2, 5))
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    assert {row["watchlist_sort"] for row in after["app_settings"]} == {"monthsLeft"}
    for table in ("bond_instrument", "source_snapshot"):
        assert {row["is_deep_discount"] for row in after[table]} == {None}
    copy = folder / "bonds.before-v5.db"
    assert (version(copy), content(copy)) == (old, rows)


def test_FEAT045_AC3_TC10_the_database_refuses_another_word(before):
    file = before[0] / "bonds.db"
    Database(file, CHANGELOG).prepare()
    with closing(Database(file, CHANGELOG).connect()) as conn:
        for table, wrong in (
            ("app_settings", "name"),
            ("app_settings", None),
            ("bond_instrument", 2),
            ("source_snapshot", 2),
        ):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(f"UPDATE {table} SET {NEW[table]} = ?", (wrong,))  # noqa: S608 - names from this file
