"""The table of the rating sentences: its checks, its one key and its triggers (FEAT-237 §11, DBC-41)."""

import sqlite3
from contextlib import closing

import pytest
from backend.src.features.maintenance.service import starting_rows
from backend.src.shared.db import Database
from sources import ROOT

BOND, COMPANY = "B" * 26, "C" * 26
WHOLE = {
    "id": "R" * 26,
    "bond_instrument_id": BOND,
    "data_source_id": None,
    "rating_agency": "other",
    "agency_name": "brickwork",
    "statement_kind": "valid",
    "grade": "AA",
    "sent_grade": "BWR AA/Stable",
    "outlook": "Stable",
    "rating_action": "Reaffirm",
    "rating_watch": "No Watch",
    "rated_on": "2026-12-01",
    "first_seen_at": 5,
    "last_seen_at": 5,
}
NO_VALUES = dict.fromkeys(
    ("agency_name", "grade", "sent_grade", "outlook", "rating_action", "rating_watch", "rated_on")
)


@pytest.fixture
def conn(tmp_path):
    database = Database(tmp_path / "bonds.db", ROOT / "db/on-device")
    database.prepare()
    starting_rows(database, 1)
    with closing(database.connect()) as found:
        found.execute("INSERT INTO issuer_company (id, issuer_code) VALUES (?, 'X000')", (COMPANY,))
        found.execute(
            "INSERT INTO bond_instrument (id, isin, issuer_company_id) VALUES (?, 'INEX00001011', ?)", (BOND, COMPANY)
        )
        yield found


def add(conn, **change):
    row = WHOLE | change
    marks = ", ".join("?" * len(row))
    conn.execute(f"INSERT INTO instrument_rating ({', '.join(row)}) VALUES ({marks})", tuple(row.values()))  # noqa: S608 - names of this file


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"grade": None},
        {"rating_agency": "care", "agency_name": None},
        {"agency_name": None},
        {"statement_kind": "earlier", "outlook": None, "rating_action": None, "rating_watch": None, "rated_on": None},
        {"statement_kind": "ended", "grade": None, "sent_grade": None},
        {"sent_grade": "x" * 100, "agency_name": "x" * 100, "outlook": "x" * 100, "rating_watch": "x" * 100},
        {"last_seen_at": 6},
    ],
)
def test_FEAT237_AC5_TC77_a_right_sentence_is_taken(conn, change):
    add(conn, **change)
    assert conn.execute("SELECT count(*) FROM instrument_rating").fetchone()[0] == 1


@pytest.mark.parametrize(
    "change",
    [
        {"id": "R"},
        {"bond_instrument_id": "N" * 26},
        {"data_source_id": "N" * 26},
        {"rating_agency": "brickwork"},
        {"rating_agency": "care"},
        {"agency_name": " "},
        {"agency_name": "x" * 101},
        {"statement_kind": "withdrawn"},
        {"grade": ""},
        {"grade": "AAAAAAAAAAA"},
        {"sent_grade": None},
        {"sent_grade": " "},
        {"sent_grade": "x" * 101},
        {"outlook": ""},
        {"outlook": "x" * 101},
        {"rating_action": ""},
        {"rating_action": "x" * 101},
        {"rating_watch": ""},
        {"rating_watch": "x" * 101},
        {"rated_on": "2026-13-01"},
        {"rated_on": ""},
        {"first_seen_at": 0},
        {"last_seen_at": 4},
    ],
    ids=str,
)
def test_FEAT237_AC5_TC77_a_wrong_sentence_is_refused(conn, change):
    with pytest.raises(sqlite3.IntegrityError):
        add(conn, **change)


@pytest.mark.parametrize("empty", [{}, NO_VALUES | {"statement_kind": "ended"}], ids=["all values", "no values"])
def test_FEAT237_AC5_TC77_the_same_sentence_of_one_time_stands_once(conn, empty):
    add(conn, **empty)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add(conn, id="S" * 26, last_seen_at=9, **empty)
    add(conn, id="S" * 26, **(empty | {"first_seen_at": 6, "last_seen_at": 9}))


@pytest.mark.parametrize("name", [name for name in WHOLE if name not in ("id", "bond_instrument_id", "last_seen_at")])
def test_FEAT237_AC5_TC77_every_part_of_the_sentence_belongs_to_the_key(conn, name):
    source = conn.execute("SELECT id FROM data_source LIMIT 1").fetchone()[0]
    other = {
        "data_source_id": source,
        "rating_agency": "care",
        "statement_kind": "earlier",
        "first_seen_at": 4,
        "rated_on": "2026-12-02",
    }
    base = {"agency_name": None} if name == "rating_agency" else {}
    add(conn, **base)
    add(conn, id="S" * 26, **(base | {name: other.get(name, "B")}))


def test_FEAT237_AC5_TC78_only_the_last_time_moves_and_only_upwards(conn):
    add(conn)
    conn.execute("UPDATE instrument_rating SET last_seen_at = 7")
    for change in ("last_seen_at = 6", "grade = 'D'", "data_source_id = (SELECT id FROM data_source LIMIT 1)"):
        with pytest.raises(sqlite3.IntegrityError, match="B11"):
            conn.execute(f"UPDATE instrument_rating SET {change}")  # noqa: S608 - texts of this test
    for name in WHOLE:
        if name != "last_seen_at":
            value = 1 if name == "first_seen_at" else "2026-12-02" if name == "rated_on" else "S" * 26
            with pytest.raises(sqlite3.IntegrityError, match="B11"):
                conn.execute(f"UPDATE instrument_rating SET {name} = ?, last_seen_at = 8", (value,))  # noqa: S608 - names of this file
    conn.execute("INSERT INTO bond_position (id, bond_instrument_id, saved_at) VALUES (?, ?, 1)", ("P" * 26, BOND))
    with pytest.raises(sqlite3.IntegrityError, match="B11"):
        conn.execute("DELETE FROM instrument_rating")
    assert conn.execute("SELECT last_seen_at FROM instrument_rating").fetchall()[0][0] == 7
    conn.execute("DELETE FROM bond_position")
    assert conn.execute("DELETE FROM instrument_rating").rowcount == 1


def test_FEAT237_AC5_TC78_the_history_of_facts_is_as_in_version_2(conn):
    names = [row[1] for row in conn.execute("PRAGMA table_info(instrument_change)")]
    assert "rating_agency" not in names and "rated_on" not in names
    keys = [row[0] for row in conn.execute("SELECT name FROM sqlite_schema WHERE name LIKE 'uq_instrument_change%'")]
    assert keys == ["uq_instrument_change_1"]
