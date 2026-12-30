"""The safety copy of an update of the database goes after 30 days, and only beside a sound database (FEAT-237 XC-15)."""

import datetime as dt
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import migrate
import pytest
from backend.src.features.maintenance.service import first_start
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, content, older, version, version_2  # noqa: F401 - a fixture

UPDATED = dt.datetime(2026, 12, 26, 9, tzinfo=dt.UTC)
DAYS_30 = dt.timedelta(days=30)
MS = dt.timedelta(milliseconds=1)
FOREIGN = (
    "legacy-bonds.db",
    "legacy-bonds-1780000000000.db",
    "bonds.before-v1.db",
    "bonds.before-v6.db",
    "bonds.before-v03.db",
    "bonds.before-v6.db.bak",
    "bonds.before-v6 (1).db",
    "my-bonds.before-v6.db",
    "backup/bonds.before-v6.db",
)


def start(folder, at, changelog=CHANGELOG):
    return first_start(Database(folder / "bonds.db", changelog), lambda: at)


@pytest.fixture
def updated(version_2):  # noqa: F811 - the fixture
    """The first start after the update; the copy holds version 2."""
    start(version_2, UPDATED)
    assert version(version_2 / "bonds.before-v6.db") == 2
    return version_2


def copies(folder):
    return sorted(file.name for file in folder.glob("bonds.before-v*"))


@pytest.mark.parametrize(
    ("after", "stays"),
    [(dt.timedelta(days=29), True), (DAYS_30 - MS, True), (DAYS_30, False), (dt.timedelta(days=400), False)],
    ids=["29 days", "1 ms too early", "30 days", "400 days"],
)
def test_FEAT237_XC15_TC103_the_copy_goes_after_30_full_days(updated, after, stays):
    before = content(updated / "bonds.db")
    kept = (updated / "bonds.before-v6.db").read_bytes()
    start(updated, UPDATED + after)
    assert (updated / "bonds.before-v6.db").exists() is stays
    assert (copies(updated) == []) is not stays
    assert not stays or (updated / "bonds.before-v6.db").read_bytes() == kept
    assert content(updated / "bonds.db") == before


def test_FEAT237_XC15_TC103_a_new_file_date_changes_nothing(updated):
    copy = updated / "bonds.before-v6.db"
    shutil.copy(copy, updated / "other")
    (updated / "other").replace(copy)
    start(updated, UPDATED + DAYS_30)
    assert not copy.exists()


UNREADABLE = {
    "none": None,
    "empty": b"",
    "zero": b"0",
    "negative": b"-100",
    "cut off": b"1782",
    "one digit less": b"179827560000",
    "many digits": b"9" * 5000,
    "underscore": b"1_798_275_600_000",
    "a space": b" 1798275600000",
    "a sign": b"+1798275600000",
    "a word": b"yesterday",
    "other digits": "\u0967\u096d\u096f\u096e\u0968\u096d\u096b\u096c\u0966\u0966\u0966\u0966\u0966".encode(),
    "no text": b"\xff\xfe",
}


@pytest.mark.parametrize("since", UNREADABLE.values(), ids=UNREADABLE)
def test_FEAT237_XC15_TC104_an_unknown_time_starts_the_30_days_now(updated, since):
    """Also the copy of an earlier app version, which wrote no time."""
    copy, sign = updated / "bonds.before-v6.db", updated / "bonds.before-v6.since"
    sign.unlink() if since is None else sign.write_bytes(since)
    later = UPDATED + dt.timedelta(days=100)
    start(updated, later)
    assert copy.exists()
    start(updated, later + DAYS_30 - MS)
    assert copy.exists()
    start(updated, later + DAYS_30)
    assert not copy.exists()


def test_FEAT237_XC15_TC104_a_stop_while_the_time_is_written_leaves_no_half_time(updated, monkeypatch):
    sign = updated / "bonds.before-v6.since"
    sign.unlink()
    monkeypatch.setattr("backend.src.features.maintenance.safety_copy.os.replace", lambda *_: 1 // 0)
    start(updated, UPDATED + dt.timedelta(days=1))
    assert not sign.exists()
    monkeypatch.undo()
    start(updated, UPDATED + dt.timedelta(days=2))
    assert copies(updated) == ["bonds.before-v6.db", "bonds.before-v6.since"]
    start(updated, UPDATED + dt.timedelta(days=2) + DAYS_30 - MS)
    assert (updated / "bonds.before-v6.db").exists()


def test_FEAT237_XC15_TC104_the_clock_goes_back(updated):
    for at in (UPDATED - dt.timedelta(days=4000), UPDATED - MS, UPDATED + dt.timedelta(days=1)):
        start(updated, at)
        assert (updated / "bonds.before-v6.db").exists()


def test_FEAT237_XC15_TC104_each_copy_has_its_own_30_days(tmp_path):
    Database(tmp_path / "bonds.db", older(tmp_path, "v002", "v003")).prepare()
    ten_days = UPDATED + dt.timedelta(days=10)
    start(tmp_path, UPDATED, older(tmp_path, "v003"))
    start(tmp_path, ten_days)
    seen = {}
    for name, at in (
        ("29 days", UPDATED + DAYS_30 - MS),
        ("first", UPDATED + DAYS_30),
        ("39 days", ten_days + DAYS_30 - MS),
        ("second", ten_days + DAYS_30),
    ):
        start(tmp_path, at)
        seen[name] = [name for name in copies(tmp_path) if name.endswith(".db")]
    second = ["bonds.before-v6.db"]
    assert seen == {"29 days": ["bonds.before-v2.db", *second], "first": second, "39 days": second, "second": []}


def test_FEAT237_XC15_TC104_a_second_update_begins_the_30_days_again(updated):
    """The owner put the copy back; the time of the first update may not delete the new copy."""
    copy = updated / "bonds.before-v6.db"
    shutil.copy(copy, updated / "bonds.db")
    again = UPDATED + dt.timedelta(days=60)
    start(updated, again)
    assert (version(updated / "bonds.db"), copy.exists()) == (6, True)
    start(updated, again + DAYS_30 - MS)
    assert copy.exists()
    start(updated, again + DAYS_30)
    assert not copy.exists()


def test_FEAT237_XC15_TC104_a_stop_between_the_new_copy_and_its_time_keeps_it(updated, monkeypatch):
    copy = updated / "bonds.before-v6.db"
    shutil.copy(copy, updated / "bonds.db")
    monkeypatch.setattr("backend.src.shared.db.migrate.open_db", lambda *_: 1 // 0)
    with pytest.raises(ZeroDivisionError):
        start(updated, UPDATED + dt.timedelta(days=60))
    monkeypatch.undo()
    start(updated, UPDATED + dt.timedelta(days=61))
    assert copy.exists()


def damage(file):
    """A page of a table is overwritten: the file opens, and only quick_check sees it."""
    with closing(sqlite3.connect(file)) as conn:
        page, size = conn.execute(
            "SELECT rootpage, (SELECT page_size FROM pragma_page_size) FROM sqlite_schema WHERE name = 'monthly_payment'"
        ).fetchone()
    raw = bytearray(file.read_bytes())
    raw[(page - 1) * size : page * size] = b"\xff" * size
    file.write_bytes(raw)


def test_FEAT237_XC15_TC105_a_damaged_database_keeps_the_copy(updated):
    """The check of every start finds the damage, before the copy is looked at."""
    file, copy = updated / "bonds.db", updated / "bonds.before-v6.db"
    good = file.read_bytes()
    damage(file)
    with pytest.raises(migrate.MigrationError, match="damaged"):
        start(updated, UPDATED + DAYS_30)
    assert copy.exists()
    file.write_bytes(good)
    start(updated, UPDATED + DAYS_30)
    assert not copy.exists()


@pytest.mark.parametrize("check", ["schema_version", "write"])
def test_FEAT237_XC15_TC105_an_unhealthy_database_keeps_the_copy(updated, monkeypatch, log_lines, check):
    monkeypatch.setattr(Database, "failed_check", lambda _: check)
    start(updated, UPDATED + DAYS_30)
    assert (updated / "bonds.before-v6.db").exists()
    lines = log_lines()
    assert lines.count('"job_failed"') == 1
    assert str(updated) not in lines


def test_FEAT237_XC15_TC106_a_locked_file_stays_and_goes_at_the_next_start(updated, monkeypatch, log_lines):
    copy, unlink = updated / "bonds.before-v6.db", Path.unlink

    def locked(path, missing_ok=False):
        if path == copy:
            raise PermissionError(13, "Permission denied", str(path))
        unlink(path, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", locked)
    whole = [updated / f"{copy.name}{side}" for side in ("-wal", "-shm", "-journal")] + [copy.with_suffix(".since")]
    for side in whole[:-1]:
        side.write_bytes(b"")
    start(updated, UPDATED + DAYS_30)
    assert all(file.exists() for file in (copy, *whole))
    lines = log_lines()
    assert '"job_failed"' in lines and str(updated) not in lines
    monkeypatch.undo()
    start(updated, UPDATED + DAYS_30 + MS)
    assert copies(updated) == []


def test_FEAT237_XC15_TC106_only_the_exact_names_go(updated):
    (updated / "backup").mkdir()
    whole = (updated / "bonds.before-v6.db").read_bytes()
    for name in FOREIGN:
        (updated / name).write_bytes(whole)
    for side in ("-wal", "-shm", "-journal"):
        (updated / f"bonds.before-v6.db{side}").write_bytes(b"")
    start(updated, UPDATED + DAYS_30)
    assert [name for name in FOREIGN if (updated / name).read_bytes() != whole] == []
    own = {
        "bonds.before-v6.db",
        "bonds.before-v6.since",
        *(f"bonds.before-v6.db{x}" for x in ("-wal", "-shm", "-journal")),
    }
    assert not own & {file.name for file in updated.iterdir()}
    assert (updated / "bonds.db").exists()


def test_FEAT237_XC15_TC106_a_folder_with_the_name_of_the_copy_does_not_stop_the_start(updated):
    (updated / "bonds.before-v2.db").mkdir()
    start(updated, UPDATED)
    start(updated, UPDATED + DAYS_30)
    assert (updated / "bonds.before-v2.db").is_dir()
    assert not (updated / "bonds.before-v6.db").exists()


def test_FEAT237_XC15_TC106_without_a_copy_nothing_is_written(tmp_path):
    start(tmp_path, UPDATED)
    start(tmp_path, UPDATED + DAYS_30)
    assert copies(tmp_path) == []
