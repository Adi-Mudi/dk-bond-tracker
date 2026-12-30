"""Code and its records change together: every rule of docs/build/change-rules.json with a planted mistake."""

import copy
import importlib.util
import json
import subprocess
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


def pull_of(body="", labels=()):
    return {"body": body, "head": {"sha": HEAD}, "labels": [{"name": one} for one in labels]}


def gaps(files, body="", patch="", changed=(), subjects=(), labels=None):
    found = labels if labels is not None else ["no-docs"] if "Records: none" in body else []
    return records.change_gaps(BOOK, pull_of(body, found), list(files), patch, list(changed), list(subjects))


def patch_of(path, line="+x"):
    return f"diff --git a/{path} b/{path}\n{line}\n"


def record_of(group, tracked):
    """A changed record of this group, with a changed line that counts."""
    one = next(f for f in tracked if records.fits(f, group["one_of"]))
    return one, patch_of(one, "+| FEAT-242.TC-1 | x |")


def test_the_rule_file_fits_the_project(tracked):
    assert records.rule_gaps(BOOK, tracked) == []


@pytest.mark.parametrize("name", RULES)
def test_code_without_its_record_is_found(name, tracked):
    rule = RULES[name]
    one = next(f for f in tracked if records.fits(f, rule["when"]) and not records.fits(f, records.named(rule)))
    code = patch_of(one, LINE.get(name, "+x"))
    all_of_them = [record_of(group, tracked) for group in rule["records"]]
    for left_out in range(len(all_of_them)):
        others = [pair for n, pair in enumerate(all_of_them) if n != left_out]
        if any(records.fits(f, rule["records"][left_out]["one_of"]) for f, _ in others):
            continue
        found = gaps([one, *(f for f, _ in others)], patch=code + "".join(p for _, p in others))
        assert any(one in gap and " or ".join(rule["records"][left_out]["one_of"]) in gap for gap in found)
    found = gaps([one, *(f for f, _ in all_of_them)], patch=code + "".join(p for _, p in all_of_them))
    assert not any(rule["why"] in gap for gap in found)


def test_a_criterion_counts_only_when_its_line_changed():
    spec = "docs/specs/FEAT-242.md"
    assert gaps([APP, spec], patch=patch_of(APP) + patch_of(spec, "+a word")) != []
    assert gaps([APP, spec], patch=patch_of(APP) + patch_of(spec, "+| FEAT-242.AC-3 | says more |")) == []


def test_only_other_imports_change_nothing():
    assert gaps([APP], patch=patch_of(APP, "-from flask import g\n+from backend.src.shared.web import g")) == []
    assert gaps([APP], patch=patch_of(APP, "-import a\n+A = 1")) != []


def test_the_kit_rows_each_need_every_record():
    names = {name: len(rule["records"]) for name, rule in RULES.items()}
    assert names["screen"] == names["database"] == 3
    assert names["guide"] == names["contract"] == names["websites"] == names["access"] == names["error-codes"] == names["start-settings"] == 2
    assert RULES["architecture"]["records"][0]["one_of"][0] == "docs/adr/*"


def test_an_event_counts_only_when_its_line_changed():
    one = "apps/backend/src/features/sync/round.py"
    spec = "docs/specs/FEAT-237.md"
    told = patch_of(spec, "+| FEAT-237.TC-1 | x |")
    assert gaps([one, spec], patch=patch_of(one, "+    x = 1") + told) == []
    assert len(gaps([one, spec], patch=patch_of(one, LINE["events"]) + told)) == 1
    assert len(gaps([one, spec], patch=patch_of(one, "+    threading.Thread(target=run)") + told)) == 1


def test_a_rule_that_fits_no_file_is_found(tracked):
    book = copy.deepcopy(BOOK)
    book["rules"][0]["when"].append("apps/frontend/lib/features/gone/*")
    book["rules"][0]["records"][0]["one_of"].append("docs/gone.md")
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


def test_a_reason_and_its_label_belong_together():
    body = f"Records: none, no visible change, read at {HEAD[:7]}"
    assert "needs the label no-docs" in gaps([APP], body, labels=[])[0]
    assert "needs its reason" in gaps([APP], "", labels=["no-docs"])[0]


def test_an_emergency_brings_its_records_later():
    assert gaps([APP], labels=["emergency"]) == []
    assert gaps([APP], labels=[]) != []


def test_records_that_come_later_are_refused():
    code_of = {"570": "abc1234"}
    late = pull_of("Closes #580, the page of #570")
    assert "merged already" in records.late_gaps(late, ["docs/specs/FEAT-242.md"], code_of)[0]
    assert records.late_gaps(late, ["docs/specs/FEAT-242.md", APP], code_of) == []
    assert records.late_gaps(pull_of("Closes #580"), ["docs/specs/FEAT-242.md"], code_of) == []
    assert records.late_gaps(pull_of("Closes #570", ["emergency"]), ["docs/specs/FEAT-242.md"], code_of) == []


def test_a_pull_request_of_the_update_robot_is_judged_like_any_other(monkeypatch):
    robot = pull_of("Bumps x") | {"user": {"login": "dependabot[bot]"}}
    lock = "apps/backend/requirements.txt"
    monkeypatch.setattr(records, "pull_of", lambda number: robot)
    monkeypatch.setattr(records, "work", lambda base, head: ([lock], patch_of(lock), [lock], []))
    monkeypatch.setattr(records, "merged_code", lambda base: {})
    assert any(lock in gap for gap in records.check_pull(BOOK, 999, "origin/feat"))


def merged(number, body, title="fix(app): FEAT-242 x"):
    return pull_of(body) | {"number": number, "title": title}


def test_the_release_list_names_issue_records_reason_and_counts():
    spec = "docs/specs/FEAT-242.md"
    patch = patch_of(APP) + patch_of(spec, "+| FEAT-242.TC-1 | x |")
    rows = [
        records.told(BOOK, merged(570, "Closes #569"), [APP, spec], patch, []),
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
