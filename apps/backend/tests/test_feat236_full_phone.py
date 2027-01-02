"""A start on a phone without space, and the end of every start (FEAT-236 XC-12; issues 774 and 776).

The app makes run/running before it starts the engine, and the engine deletes it at its very end. When an upgrade or the
import of the old app is too large for the phone, the file becomes run/storage_full instead."""

import os
import runpy
import sqlite3
import sys
from pathlib import Path

import migrate
import pytest
from backend.src import app as engine
from backend.src.shared import logging as log
from backend.src.shared.db import StorageFull
from identity_help import app_starts
from small_storage import BLOCK, MB, on_small_storage
from stored import CHANGELOG, ROOT
from test_feat236_first_start import Old, isin

KB = 1024
FULL = 2 * MB  # below this the app says that the phone is full, when a start is over


def old_app(folder, bonds, payments=0, kind="bought", in_the_log=False):
    """The files of the old app in folder/old; each bond has a company of its own, so no rule refuses one."""
    (folder / "old").mkdir()
    work = folder / "work"
    work.mkdir()
    old = Old(work)
    if in_the_log:
        old.db.execute("PRAGMA journal_mode = WAL")
        old.db.execute("PRAGMA wal_autocheckpoint = 0")
    months = [f"{2026 + n // 12}-{n % 12 + 1:02}" for n in range(payments)]
    for n in range(bonds):
        company, body = f"Company {n} Ltd", f"INE{n:04}A070"
        if kind == "watched":
            old.watched(company, body)
        elif kind == "shortest":
            one = old.add(
                "bonds", company=f"C{n}", broker="B", isin=isin(body), amount=1, qty=1, purchase_date="2026-01-10"
            )
        elif kind == "no date":
            one = old.bought(company, body, 10000, purchase_date=None)
        else:
            one = old.bought(company, body, 10000)
        for month in months if kind != "watched" else []:
            old.paid(one, month, 84.5)
    old.db.commit()
    if not in_the_log:
        old.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    for file in work.glob("bonds.db*"):
        if not file.name.endswith("-shm"):
            (folder / "old" / file.name).write_bytes(file.read_bytes())
    old.db.close()
    return bonds


SHAPES = {
    "empty": {"bonds": 0},
    "60 with 24 payments": {"bonds": 60, "payments": 24},
    "300 with 24 payments": {"bonds": 300, "payments": 24},
    "300 of the shortest rows with 40": {"bonds": 300, "payments": 40, "kind": "shortest"},
    "300 in the open log": {"bonds": 300, "payments": 40, "kind": "shortest", "in_the_log": True},
    "900 watched": {"bonds": 900, "kind": "watched"},
    "900 with 24 payments": {"bonds": 900, "payments": 24},
}
NO_DATE = {f"{n} without a date": {"bonds": n, "kind": "no date"} for n in (1400, 2000)}


def shapes(cases):
    return pytest.mark.parametrize("shape", cases.values(), ids=list(cases))


def came_over(told, bonds):
    """Everything is stored; the engine ended only because this test gives it no certificate."""
    assert (told["code"], told["rows"], told["run"]) == (4, bonds, ["no_identity", "nonce"]), told["log"]
    assert told["databases"] == ["bonds.db", "legacy-bonds.db"]


def is_refused(told):
    assert (told["code"], told["run"], told["unchanged"]) == (3, ["no_identity", "storage_full"], True), told["log"]
    assert told["databases"] == ["bonds.db"]


# The end of every start


@pytest.fixture
def phone(tmp_path, monkeypatch):
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    app_starts(tmp_path)
    return tmp_path


def left(folder):
    return sorted(file.name for file in (folder / "run").iterdir())


@pytest.mark.parametrize(
    ("fault", "code", "stays"),
    [(None, 0, []), (StorageFull(), 3, ["storage_full"]), (OSError(28, "No space left"), None, [])],
    ids=["a good end", "too large for the phone", "another fault"],
)
def test_FEAT236_XC12_TC93_the_end_of_the_engine_takes_the_file_of_the_app_away(phone, monkeypatch, fault, code, stays):
    (phone / "run/identity").write_text("a key", encoding="ascii")  # it came while the engine was still there

    def run(_):
        if fault:
            raise fault
        return 0

    monkeypatch.setattr(engine, "run", run)
    if code is None:
        with pytest.raises(OSError, match="No space left"):
            engine.main(CHANGELOG)
    else:
        assert engine.main(CHANGELOG) == code
    assert left(phone) == stays


@pytest.mark.parametrize("full", [True, False])
def test_FEAT236_XC12_TC94_the_key_goes_last_and_also_after_a_fault(phone, monkeypatch, full):
    """When nobody can take run/running away, the key still goes."""
    key, steps = phone / "run/identity", []
    key.write_text("a key", encoding="ascii")
    delete = Path.unlink

    def watched(file, missing_ok=False):
        steps.append((file.name, key.exists()))
        if file.name == "running":
            raise PermissionError("no")
        delete(file, missing_ok=missing_ok)

    def no_new_name(old, new):
        raise OSError("no")

    def run(_):
        if full:
            raise StorageFull
        return 0

    monkeypatch.setattr(engine, "run", run)
    monkeypatch.setattr(Path, "unlink", watched)
    monkeypatch.setattr(os, "rename", no_new_name)
    monkeypatch.setattr(Path, "rename", no_new_name)
    with pytest.raises(PermissionError):
        engine.main(CHANGELOG)
    assert steps == [("running", True), ("identity", True)]
    assert not key.exists()


def test_FEAT236_XC12_TC95_a_new_name_that_fails_leaves_no_file_of_the_app(phone, monkeypatch):
    def no_new_name(*_):
        raise OSError("no")

    def run(_):
        raise StorageFull

    monkeypatch.setattr(engine, "run", run)
    monkeypatch.setattr(os, "rename", no_new_name)
    monkeypatch.setattr(Path, "rename", no_new_name)
    assert engine.main(CHANGELOG) == 3
    assert left(phone) == []


@pytest.mark.parametrize("missing", ["migrate", "backend.src.app"])
def test_FEAT236_XC12_TC96_an_engine_that_cannot_load_its_first_parts_still_ends_the_start(phone, monkeypatch, missing):
    key, steps, delete = phone / "run/identity", [], Path.unlink
    key.write_text("a key", encoding="ascii")

    def watched(file, missing_ok=False):
        steps.append((file.name, key.exists()))
        delete(file, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", watched)
    monkeypatch.setitem(sys.modules, missing, None)  # Python: this part is not there
    with pytest.raises(ImportError):
        runpy.run_path(str(ROOT / "apps/backend/src/main.py"))
    assert (left(phone), steps) == ([], [("running", True), ("identity", True)])


def test_FEAT236_XC12_TC96_only_a_missing_part_is_ended_by_the_start_file(phone, monkeypatch, tmp_path):
    """After that app.main does it; a second time would meet the file of the next start."""
    monkeypatch.setattr(migrate, "__file__", str(tmp_path / "migrate.py"))
    monkeypatch.setattr(engine, "main", lambda _: 3)
    with pytest.raises(RuntimeError, match="code 3"):
        runpy.run_path(str(ROOT / "apps/backend/src/main.py"))
    assert left(phone) == ["running"]


def test_FEAT236_XC12_TC97_the_sign_of_an_upgrade_that_is_too_large_reaches_the_app(phone, monkeypatch):
    """The phone still has megabytes: only the engine knows that they are too few, and the log names it."""

    def too_large(*_):
        raise StorageFull

    monkeypatch.setattr(engine, "make_ready", too_large)
    try:
        assert engine.main(CHANGELOG) == 3
    finally:
        log.stop()
    assert left(phone) == ["storage_full"]
    assert '"StorageFull"' in (phone / "logs/engine.jsonl").read_text(encoding="utf-8")


# The real engine on a small storage


@pytest.mark.parametrize("full_log", [True, False])
@pytest.mark.parametrize("space", [16, 300, 440])
def test_FEAT236_XC12_TC98_a_first_start_without_space_ends_and_the_app_sees_a_full_phone(tmp_path, space, full_log):
    told = on_small_storage(tmp_path, space=space * KB, full_log=full_log)
    assert told["code"] == 3, told["log"]
    assert "running" not in told["run"]
    assert told["free"] < FULL


@pytest.mark.parametrize("full_log", [True, False])
@pytest.mark.parametrize("space", [0, 16])
def test_FEAT236_XC12_TC98_a_later_start_without_space_ends_and_the_app_sees_a_full_phone(tmp_path, space, full_log):
    told = on_small_storage(tmp_path, space=space * KB, full_log=full_log, later=True)
    assert "running" not in told["run"]
    assert told["free"] < FULL


@shapes(SHAPES | NO_DATE)
def test_FEAT236_XC12_TC99_an_import_that_got_its_space_never_fills_the_phone(tmp_path, shape):
    bonds = old_app(tmp_path, **shape)
    came_over(on_small_storage(tmp_path, at_check=0), bonds)


@shapes(SHAPES | NO_DATE)
def test_FEAT236_XC12_TC100_with_one_block_less_the_import_is_refused_before_it_begins(tmp_path, shape):
    old_app(tmp_path, **shape)
    is_refused(on_small_storage(tmp_path, at_check=-BLOCK))


def test_FEAT236_XC12_TC101_a_file_of_a_start_that_was_cut_off_goes_before_the_space_is_asked(tmp_path):
    bonds = old_app(tmp_path, 60, 24)
    came_over(on_small_storage(tmp_path, left_over=True), bonds)


def test_FEAT236_XC12_TC102_the_look_of_the_app_does_not_stop_a_working_import(tmp_path):
    bonds = old_app(tmp_path, **NO_DATE["1400 without a date"])
    came_over(on_small_storage(tmp_path, at_check=0, looks=True), bonds)


def test_FEAT236_XC12_TC100_a_refused_import_leaves_the_old_file_readable(tmp_path):
    """The next start, with more space, brings everything over."""
    bonds = old_app(tmp_path, 60, 24)
    before = sqlite3.connect(tmp_path / "old/bonds.db").execute("SELECT count(*) FROM bonds").fetchone()[0]
    is_refused(on_small_storage(tmp_path, at_check=-BLOCK))
    (tmp_path / "phone").rmdir()
    came_over(on_small_storage(tmp_path, at_check=0), before)
    assert before == bonds
