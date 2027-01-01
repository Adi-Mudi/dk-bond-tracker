"""The new table of version 7: every upgrade keeps every bond and every value, and the table refuses wrong rows (CR-049)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, add, add_bond, add_owner_rows, content, older, version

KEY = "00000000-0000-4000-8000-000000000001"
GOOD = {"job_key": KEY, "job_type": "sync", "attempt_number": 1, "error_code": "websites", "failed_at": 1}


@pytest.fixture(params=[7, 6, 5, 4, 3], ids=["from 6", "from 5", "from 4", "from 3", "from 2"])
def before(request, tmp_path):
    database = Database(tmp_path / "bonds.db", older(tmp_path, f"v{request.param:03d}"))
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(12):
            add_bond(conn, n)
        add_owner_rows(conn)
        if request.param == 7:
            answer = {"idempotency_key": KEY, "request_digest": "a" * 64, "answer_status": 204, "answered_at": 1}
            add(conn, "saved_answer", **answer)
        conn.execute("COMMIT")
    return tmp_path, content(tmp_path / "bonds.db"), request.param - 1


def test_FEAT047_XC10_TC70_an_upgrade_keeps_every_bond_and_every_value(before):
    folder, rows, old = before
    file = folder / "bonds.db"
    assert (version(file), len(rows["bond_instrument"])) == (old, 12)
    Database(file, CHANGELOG).prepare()
    after = content(file)
    assert (version(file), after["failed_job"]) == (8, [])
    for table, kept in rows.items():
        now = [{name: row[name] for name in kept[0]} for row in after[table]] if kept else after[table]
        assert now == kept, table
    copy = folder / "bonds.before-v8.db"
    assert (version(copy), content(copy)) == (old, rows)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("job_key", "short"),
        ("job_key", "k" * 41),
        ("job_key", None),
        ("job_type", "midnight"),
        ("attempt_number", 0),
        ("error_code", "a private word"),
        ("failed_at", 0),
    ],
)
def test_FEAT047_XC10_TC71_the_table_refuses_a_wrong_row(tmp_path, column, value):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, "failed_job", **GOOD | {column: value})
        add(conn, "failed_job", **GOOD)
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, "failed_job", **GOOD)
