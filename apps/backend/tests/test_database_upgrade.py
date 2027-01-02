import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

TRACES = "NFR-FLX-001"
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

import migrate
from backend.src.features.sync.first_rows import data_source_seed
from backend.src.features.sync.gateways import load_engines
from backend.src.shared.db import Database

CHANGELOG = ROOT / "db/on-device"


@pytest.fixture
def version_1(tmp_path):
    changelog = tmp_path / "old"
    shutil.copytree(
        CHANGELOG, changelog, ignore=shutil.ignore_patterns("v002", "v003", "v004", "v005", "v006", "v007", "v008")
    )
    database = Database(tmp_path / "bonds.db", changelog)
    database.prepare()
    with closing(database.connect()) as conn:
        conn.execute("INSERT INTO app_settings (id, install_key) VALUES (?, ?)", ("0" * 26, "1" * 26))
    return tmp_path


def version(file):
    with closing(sqlite3.connect(file)) as conn:
        return conn.execute("PRAGMA user_version").fetchone()[0]


def test_an_upgrade_leaves_a_private_copy_of_the_old_file(version_1):
    Database(version_1 / "bonds.db", CHANGELOG).prepare()
    copy = version_1 / "bonds.before-v8.db"
    assert (version(version_1 / "bonds.db"), version(copy)) == (8, 1)
    assert copy.stat().st_mode & 0o777 == 0o600
    with closing(sqlite3.connect(copy)) as conn:
        assert conn.execute("SELECT install_key FROM app_settings").fetchall() == [("1" * 26,)]
    assert not list(version_1.glob("*.part"))


def test_a_new_file_and_a_current_file_leave_no_copy(tmp_path):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    database.prepare()
    assert not list(tmp_path.glob("*before*"))


def test_without_a_copy_there_is_no_upgrade(version_1, monkeypatch):
    def full(*_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr("backend.src.shared.db.os.replace", full)
    with pytest.raises(OSError, match="No space"):
        Database(version_1 / "bonds.db", CHANGELOG).prepare()
    assert version(version_1 / "bonds.db") == 1
    assert not list(version_1.glob("*.part"))


def test_a_damaged_file_is_refused_before_the_copy(version_1):
    file = version_1 / "bonds.db"
    file.write_bytes(b"this is not a database at all" * 200)
    with pytest.raises(migrate.MigrationError):
        Database(file, CHANGELOG).prepare()
    assert not list(version_1.glob("*before*"))


def test_a_file_of_another_app_is_refused_and_not_copied(version_1):
    file = version_1 / "bonds.db"
    with closing(sqlite3.connect(file)) as conn:
        conn.execute("PRAGMA application_id = 7")
    with pytest.raises(migrate.MigrationError):
        Database(file, CHANGELOG).prepare()
    assert version(file) == 1
    assert not list(version_1.glob("*before*"))


def test_a_fault_in_the_middle_of_version_2_leaves_version_1_whole(version_1):
    broken = version_1 / "broken"
    shutil.copytree(CHANGELOG, broken)
    with (broken / "v002/040_seed_reference.sql").open("a", encoding="utf-8") as script:
        script.write("\nINSERT INTO no_such_table VALUES (1);\n")
    with pytest.raises((migrate.MigrationError, sqlite3.Error)):
        Database(version_1 / "bonds.db", broken).prepare()
    assert version(version_1 / "bonds.db") == 1
    Database(version_1 / "bonds.db", CHANGELOG).prepare()
    with closing(sqlite3.connect(version_1 / "bonds.db")) as conn:
        assert conn.execute("SELECT install_key FROM app_settings").fetchall() == [("1" * 26,)]


def test_the_engines_and_the_database_name_the_same_websites_in_the_same_order(tmp_path):
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        rows = conn.execute("SELECT source_code, priority_rank FROM data_source ORDER BY priority_rank").fetchall()
    assert rows == [(e.config.code, e.config.priority) for e in load_engines().ready.values()]
    assert len(data_source_seed(CHANGELOG)) == 28
