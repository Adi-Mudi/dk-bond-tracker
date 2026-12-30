"""Code and its records change together: every rule of docs/build/change-rules.json with a planted mistake."""

import copy
import importlib.util
import json
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_records", ROOT / "config/scripts/check_records.py")
records = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(records)

BOOK = json.loads(records.RULES.read_text(encoding="utf-8"))
RULES = {rule["id"]: rule for rule in BOOK["rules"]}
HEAD = "1a2b3c4d5e6f7a8b9c0d1a2b3c4d5e6f7a8b9c0d"
APP = "apps/backend/src/features/watchlist/rules.py"
LINE = {"events": '+    log.event("new_event", jobType="x")'}


@pytest.fixture(scope="module")
def tracked():
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()


def gaps(files, body="", patch="", changed=(), subjects=()):
    return records.change_gaps(BOOK, body, HEAD, list(files), patch, list(changed), list(subjects))


def test_the_rule_file_fits_the_project(tracked):
    assert records.rule_gaps(BOOK, tracked) == []


@pytest.mark.parametrize("name", RULES)
def test_code_without_its_record_is_found(name, tracked):
    rule = RULES[name]
    one = next(f for f in tracked if records.fits(f, rule["when"]) and not records.fits(f, rule["records"]))
    patch = f"diff --git a/{one} b/{one}\n{LINE.get(name, '+x')}\n"
    others = [RULES[other]["records"][0] for other in records.met(BOOK, [one], patch) if other != name]
    others = [next(f for f in tracked if fnmatchcase(f, path)) for path in others]
    if not any(records.fits(f, rule["records"]) for f in others):
        assert any(one in gap and rule["why"] in gap for gap in gaps([one, *others], patch=patch))
    record = next(f for f in tracked if records.fits(f, rule["records"]))
    assert not any(rule["why"] in gap for gap in gaps([one, record], patch=patch))


def test_an_event_counts_only_when_its_line_changed():
    one = "apps/backend/src/features/sync/round.py"
    spec = "docs/specs/FEAT-237.md"
    assert gaps([one, spec], patch=f"diff --git a/{one} b/{one}\n+    x = 1\n") == []
    assert len(gaps([one, spec], patch=f"diff --git a/{one} b/{one}\n{LINE['events']}\n")) == 1


def test_a_rule_that_fits_no_file_is_found(tracked):
    book = copy.deepcopy(BOOK)
    book["rules"][0]["when"].append("apps/frontend/lib/features/gone/*")
    book["rules"][0]["records"].append("docs/gone.md")
    assert len(records.rule_gaps(book, tracked)) == 2


@pytest.mark.parametrize("path", ["apps/backend/src/jobs/new.py", "apps/frontend/lib/other/new.dart", "worker/new.py"])
def test_a_new_code_folder_without_a_rule_is_found(tracked, path):
    assert len(records.rule_gaps(BOOK, [*tracked, path])) == 1


def test_a_true_reason_passes():
    assert gaps([APP], f"Records: none, no visible change, read at {HEAD[:7]}") == []
    assert gaps(["config/scripts/run.sh"], f"x\r\nRecords: none, build or pipeline only, read at {HEAD[:9]}.\r\n") == []


@pytest.mark.parametrize(
    ("body", "files", "more"),
    [
        ("Records: none, not needed, read at 1a2b3c4", [APP], {}),
        ("Records: none, no visible change", [APP], {}),
        ("Records: none, no visible change, read at 9999999", [APP], {}),
        ("Records: none, tests only, read at 1a2b3c4", [APP], {}),
        ("Records: none, build or pipeline only, read at 1a2b3c4", ["apps/frontend/pubspec.lock"], {}),
        ("Records: none, record typo only, read at 1a2b3c4", ["config/scripts/run.sh"], {}),
        ("Records: none, no visible change, read at 1a2b3c4", [APP], {"changed": ["apps/backend/tests/test_x.py"]}),
        ("Records: none, no visible change, read at 1a2b3c4", [APP], {"subjects": ["feat(x): new"]}),
        ("Records: none, tests only\nRecords: none, no visible change", [APP], {}),
        ("<!-- Records: none, no visible change, read at 1a2b3c4 -->", [APP], {}),
    ],
    ids=["other", "no commit", "older commit", "app", "app files", "code", "old test", "feat", "two", "hidden"],
)
def test_a_wrong_reason_fails(body, files, more):
    assert gaps(files, body, **more)


def merged(number, body, title="fix(app): FEAT-242 x"):
    return {"number": number, "title": title, "body": body}


def test_the_release_list_names_issue_records_reason_and_counts():
    spec = "docs/specs/FEAT-242.md"
    rows = [
        records.told(BOOK, merged(570, "Closes #569"), [APP, spec], "", []),
        records.told(BOOK, merged(571, "Records: none, tests only, read at 1a2b3c4"), ["tests/x.py"], "", []),
        records.told(BOOK, merged(572, "Closes #569", "docs: late"), [spec], "", ["one is missing"]),
    ]
    text = records.summary(rows, 1)
    assert f"- #570 fix(app) · issue #569 · {spec}" in text
    assert "- #571 fix(app) · no issue · no record: tests only" in text
    assert "MISSING: one is missing" in text
    assert (
        "3 changes · without a record, by reason: tests only 1 · records that came later: 1 · records missing: 1"
        in text
    )


def test_the_checks_run_where_they_are_needed():
    flow = yaml.safe_load((ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8"))
    assert any("check_records.py --pull" in str(step.get("run")) for step in flow["jobs"]["tracking-check"]["steps"])
    release = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))["jobs"]
    assert any("check_records.py --release" in str(step.get("run")) for step in release["look"]["steps"])
    assert any("records.md" in str(step.get("run")) for step in release["release"]["steps"])
    assert "check_records.py --rules" in (ROOT / "Makefile").read_text(encoding="utf-8")
