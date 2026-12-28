"""The new column of version 5: every upgrade keeps every row, and the database refuses a wrong moment (CR-046)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, add, add_bond, add_owner_rows, content, older, version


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
    assert (old, version(file)) in ((4, 5), (3, 5), (2, 5))
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    assert {row["changes_seen_at"] for row in after["bond_instrument"]} == {None}
    copy = folder / "bonds.before-v5.db"
    assert (version(copy), content(copy)) == (old, rows)


def test_FEAT047_XC4_TC27_the_database_refuses_a_wrong_moment(before):
    file = before[0] / "bonds.db"
    Database(file, CHANGELOG).prepare()
    with closing(Database(file, CHANGELOG).connect()) as conn:
        for wrong in (0, -1, "yesterday"):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("UPDATE bond_instrument SET changes_seen_at = ?", (wrong,))
