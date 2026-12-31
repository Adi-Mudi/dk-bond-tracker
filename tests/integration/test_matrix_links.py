"""The matrix is filled from links only: tests, issues, pull requests and releases; nothing is typed in by hand."""

import importlib.util
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


links, matrix = load("config/scripts/gen_change_links.py"), load("docs/reviews/requirements/gen_traceability.py")
KNOWN = {"FEAT-010", "FEAT-012", "FEAT-014", "WL-C1"}


def issue(number, title, body="", state="open", labels=()):
    return {"number": number, "title": title, "body": body, "state": state, "labels": list(labels)}


def pull(number, text, release="1.0.0+x"):
    return {"pull_request": number, "text": text, "release": release, "day": "2027-01-05"}


def test_each_merge_gets_the_release_that_came_after_it():
    log = "e\t2027-01-06\tMerge pull request #9 from a\nd\t2027-01-05\tchore(release): 1.2.0+x-y\nc\t2027-01-05\tMerge pull request #8 from b\nb\t2027-01-04\tdocs: x"
    assert [(p["pull_request"], p["release"]) for p in links.merges(log)] == [(9, None), (8, "1.2.0+x-y")]


def test_issues_defects_and_the_newest_pull_request():
    issues = [
        issue(1, "FEAT-010, 012, 014 prove and close", state="closed"),
        issue(2, "FEAT-010 wrong day", labels=["type:bug"]),
        issue(3, "FEAT-010 old mistake", labels=["type:bug"], state="closed"),
        issue(4, "Change", "### Row of the traceability matrix\n\nWL-C1\n\n### Tests"),
    ]
    out = links.links([pull(9, "feat: FEAT-010 b"), pull(8, "feat: FEAT-010 a")], issues, KNOWN)
    assert out["FEAT-010"] == {"issues": [1], "defects": [2], "pull_request": 9, "release": "1.0.0+x", "day": "2027-01-05"}
    assert out["FEAT-014"] == {"issues": [1]}
    assert out["WL-C1"] == {"issues": [4]}


def test_a_merge_that_waits_too_long():
    pulls = [{"pull_request": 9, "day": "2027-01-05"}, {"pull_request": 8, "day": "2027-01-01"}]
    assert links.late(pulls, 8, date(2027, 1, 7)) == []
    assert links.late(pulls, 8, date(2027, 1, 8)) == [9]


def test_a_feature_is_found_in_every_way_a_test_writes_it():
    for text in ("test_feat240_x.py", "def test_FEAT240_XC1", "FEAT-240 TC-1", "feat240_cases"):
        assert re.findall(r"FEAT-\d{3}", matrix.fids(text)) == ["FEAT-240"]


def test_a_requirement_gets_the_tests_of_its_test_cases():
    spec = "| FEAT-009.XC-1 | WL-C5 says so |\n| FEAT-009.TC-1 | XC-1 | a case |"
    known = {"FEAT-009", "WL-C5"}
    assert "WL-C5" not in {k for k, v in matrix.tests_by_number({"FEAT-009"}, [spec]).items() if v}
    assert matrix.tests_by_number(known, [spec])["WL-C5"]
    assert matrix.linked_requirements(["| Linked requirements | FEAT-009: WL-C5, DS-04 · FEAT-010: WL-C6 |"]) == {
        "FEAT-009": {"WL-C5", "DS-04"},
        "FEAT-010": {"WL-C6"},
    }


def test_the_real_matrix_names_only_files_that_exist_and_is_current():
    rows = matrix.build()
    assert matrix.to_csv(rows) == matrix.rt.text(ROOT / matrix.OUT)
    named = {f for r in rows for f in r["Test file"].split("; ") if f != "—"}
    assert named
    assert [f for f in named if not (ROOT / f).is_file()] == []


def test_a_test_file_gets_the_newest_release_that_changed_it():
    one, two = "apps/backend/tests/test_a.py", "apps/frontend/test/b_test.dart"
    pulls = [
        {**pull(9, "", release=None), "files": {one}},
        {**pull(8, "", release="1.2.0+x"), "files": {one}},
        {**pull(7, "", release="1.1.0+x"), "files": {one, two, "tests/gone_test.dart"}},
    ]
    out = links.released_tests(pulls, {one, two})
    assert {k: v["release"] for k, v in out.items()} == {one: "1.2.0+x", two: "1.1.0+x"}


def test_a_built_function_has_test_and_release_and_no_invented_status():
    order = {f["feature"]: f["status"] for f in json.loads((ROOT / "docs/build/feature-order.json").read_text(encoding="utf-8"))["features"]}
    for row in matrix.build():
        if row["Kind"] != "feature":
            assert row["Status"] not in ("Implemented", "Partial"), row["ID"]
        elif order[row["ID"]] in ("done", "in build"):
            assert row["Test file"] != "—" and row["Build/Commit"] != "—" and row["Test result date"] != "—", row["ID"]
            assert row["Status"] in ("Implemented", "Partial", "Verified"), row["ID"]
        else:
            assert row["Status"] in ("Draft", "Deferred", "Retired"), row["ID"]


def test_the_links_file_is_written_by_the_program():
    assert json.loads((ROOT / links.FILE).read_text(encoding="utf-8"))["generated_by"] == "config/scripts/gen_change_links.py"
    assert "gen_change_links.py --late" in (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")


def test_a_planted_number_proves_no_requirement():
    rows = json.loads((ROOT / "docs/planning/traceability-matrix.json").read_text(encoding="utf-8"))["rows"]
    found = matrix.tests_by_number({row[0] for row in rows}, matrix.specs())
    planted = {f"tests/integration/test_{name}.py" for name in ("feature_checklists", "stack_checks", "matrix_links", "tracking", "planted_mistakes", "change")}
    assert {number: files & planted for number, files in found.items() if files & planted} == {}
    assert matrix.PLANTED <= set(matrix.TEST_EXEMPT)
    assert all((ROOT / name).is_file() for name in matrix.PLANTED)


def test_the_outline_of_every_feature_can_be_made():
    outline = load("docs/reviews/requirements/gen_feature_spec.py")
    source = outline.load()
    assert outline.check_all(source) == []
    retired = next(number for number, row in source["inv"].items() if row["Status"] == "Retired")
    said = outline.render(retired, source)
    assert "| Status | Retired |" in said
    assert outline.TODO not in said
