"""A new, raised or removed library without its record, and a version that is too young, stop the pull request."""

import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_library_changes", ROOT / "tools/stack/check_library_changes.py")
lib = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lib)

TODAY = date(2027, 1, 10)
PLAIN = {"native_code": False, "saved_data_or_sign_in": False}
KEY = ("pub", "http")


def record(changes=(), early=(), traits=PLAIN, reviewed="2026-12-30"):
    return {"libraries": {"http": traits}, "reviews": [{"date": reviewed}], "changes": list(changes), "early_fixes": list(early)}


def gaps(old, new, book, left=()):
    before, now = ({KEY: v} if v else {} for v in (old, new))
    return lib.change_gaps(book, before, now, lambda _: list(left))


def entry(kind, old, new, *groups):
    return {"package": "http", "kind": kind, "from": old, "to": new} | {f: "written down" for g in groups for f in lib.NEEDS[g]}


def test_a_new_library_needs_its_record():
    assert "existing_options" in gaps(None, "1.7.0", record())[0]
    good = entry("added", None, "1.7.0", "added")
    assert gaps(None, "1.7.0", record([good])) == []
    assert gaps(None, "1.7.0", record([good | {"approved": ""}])) == ["http added: approved is empty"]


def test_a_big_step_needs_its_record_and_a_small_one_does_not():
    assert gaps("1.7.0", "1.7.1", record()) == []
    assert "migration_guide" in gaps("1.7.0", "2.0.0", record())[0]
    assert "migration_guide" in gaps("0.20.3", "0.21.0", record())[0]
    assert gaps("1.7.0", "2.0.0", record([entry("raised", "1.7.0", "2.0.0", "big step")])) == []


def test_native_code_and_saved_data_need_more():
    native, data = PLAIN | {"native_code": True}, PLAIN | {"saved_data_or_sign_in": True}
    assert "code_read" in gaps("1.7.0", "1.7.1", record(traits=native))[0]
    assert gaps("1.7.0", "1.7.1", record(traits=data)) == []
    assert "old_data_test" in gaps("1.7.0", "2.0.0", record(traits=data))[0]


def test_a_removed_library_leaves_nothing_behind():
    gone = record([entry("removed", "1.7.0", None, "removed")])
    assert "gone" in gaps("1.7.0", None, record())[0]
    assert gaps("1.7.0", None, gone) == []
    assert gaps("1.7.0", None, gone, ["a.dart"]) == ["http was removed, but a.dart still names it"]


def young(seen, early=()):
    return lib.young_gaps(record(early=early), {}, {KEY: "2.0.0"}, lambda *_: seen, TODAY)


def test_a_young_version_waits_or_has_its_early_fix():
    fix = {"package": "http", "version": "2.0.0", "advisory": "GHSA-1", "approved_by": "the Developer", "from": "2027-01-08", "until": "2027-01-20"}
    assert young(date(2027, 1, 3)) == []
    assert "only 6 days old" in young(date(2027, 1, 4))[0]
    assert "unknown age" in young(None)[0]
    assert young(date(2027, 1, 9), [fix]) == []
    assert young(date(2027, 1, 9), [fix | {"version": "2.0.1"}])
    assert young(date(2027, 1, 9), [fix | {"until": "2027-01-09"}])


@pytest.mark.parametrize(
    "book, said",
    [
        (record(reviewed="2026-07-01"), "not reviewed"),
        (record(early=[{"package": "http"}]), "is missing"),
        (record(early=[dict.fromkeys(lib.EARLY, "x") | {"from": "2027-01-01", "until": "2027-02-01"}]), "at most 14 days"),
        (record(traits={}), "say native_code"),
        (record() | {"libraries": {}}, "http is missing in libraries"),
        (record() | {"libraries": {"http": PLAIN, "dio": PLAIN}}, "no manifest names it"),
    ],
)
def test_the_file_itself(book, said):
    assert any(said in one for one in lib.file_gaps(book, {KEY: "1.7.0"}, TODAY))


def test_the_manifests_and_locks_are_read():
    text = "dependencies:\n  flutter:\n    sdk: flutter\n  http: 1.7.0  # why\n\ndev_dependencies:\n  lints: ^6.0.0\n\nflutter:\n  generate: true\n"
    assert lib.app_packages(text) == {"http": "1.7.0", "lints": "^6.0.0"}
    lock = (ROOT / lib.LOCKS[0]).read_text(encoding="utf-8")
    assert len(lib.locked(lib.LOCKS[0], lock)) == lock.count("source: hosted")


def test_the_real_file_is_complete():
    book = json.loads((ROOT / lib.RECORD).read_text(encoding="utf-8"))
    now = lib.direct(lambda p: (ROOT / p).read_text(encoding="utf-8"))
    assert lib.file_gaps(book, now, lib.day(book["reviews"][-1]["date"])) == []
    assert "check_library_changes.py --base" in (ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8")
