"""The new table of version 6: every upgrade keeps every bond and every value, and the table refuses wrong rows (CR-047)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, add, add_bond, add_owner_rows, content, older, version

KEY = "00000000-0000-4000-8000-000000000001"
GOOD = {"idempotency_key": KEY, "request_digest": "a" * 64, "answer_status": 201, "answered_at": 1}


@pytest.fixture(params=["v006", "v005", "v004", "v003"], ids=["from 5", "from 4", "from 3", "from 2"])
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


def test_FEAT118_AC3_TC6_an_upgrade_keeps_every_bond_and_every_value(before):
    folder, rows, old = before
    file = folder / "bonds.db"
    assert len(rows["bond_instrument"]) == 12
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert (old in (5, 4, 3, 2), version(file), after["saved_answer"]) == (True, 8, [])
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    copy = folder / "bonds.before-v8.db"
    assert (version(copy), content(copy)) == (old, rows)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("idempotency_key", "short"),
        ("idempotency_key", None),
        ("request_digest", "a" * 63),
        ("answer_status", 409),
        ("answer_status", 500),
        ("answer_body", "no JSON"),
        ("version_tag", "e" * 81),
        ("location", "l" * 81),
        ("answered_at", 0),
    ],
)
def test_FEAT118_AC3_TC7_the_table_refuses_a_wrong_row(tmp_path, column, value):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, "saved_answer", **GOOD | {column: value})
        add(conn, "saved_answer", **GOOD)
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, "saved_answer", **GOOD)
