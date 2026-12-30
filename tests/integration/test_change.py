"""Every change has its issue, its filled form, a clear approval and the right size: each rule with a planted mistake."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_change", ROOT / "config/scripts/check_change.py")
change = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(change)

ROWS = {"FEAT-010", "PF-12"}
GOOD = {
    "Kind": "Change of a feature",
    "Class": "Perfective",
    "Size": "M",
    "Way": "Normal",
    "What and why": "The list shows the next payment.",
    "What it touches": "design/nfr/nfr-design.json\napps/frontend/lib/features/watchlist/",
    "Locked records to reopen": "design/nfr/lock-record.json",
    "Row of the traceability matrix": "FEAT-010",
    "Tests, cost and days": "one new test, no cost, 2 days",
    "Released versions it affects": "all since 3.0.0",
    "Users are told": "Yes, in the release notes",
    "Risks, security and privacy": "no row changes",
    "Request in the Developer's own words": "I want to see the next payment in the list",
    "What is there today": "The list shows only the yield today",
    "What will be different": "Each card shows the day of the next payment",
    "Why the Developer wants it": "They forget when the money comes and look it up",
    "What was agreed and what was not": "The day is agreed, the amount stays out of the list",
    "Date of the approval": "2027-01-05",
}


def body(**new):
    form = GOOD | {k.replace("_", " "): v for k, v in new.items()}
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in form.items())


def commit(day=6, text="feat(watchlist): show the next payment (#570)"):
    return {"id": "abcdef1234", "day": date(2027, 1, day), "text": text}


def pull(form=None, commits=None, files=("apps/frontend/lib/x.dart",), patch=""):
    return change.pull_gaps(GOOD | (form or {}), 570, commits or [commit()], list(files), patch)


def test_a_filled_form_passes_and_reads_back():
    assert change.answers(body().replace("\n", "\r\n")) == GOOD
    assert change.form_gaps(GOOD, ROWS) == []


@pytest.mark.parametrize("name", change.FIELDS)
def test_every_field_is_needed(name):
    assert any(f'"{name}" is empty' in one for one in change.form_gaps(GOOD | {name: "_No response_"}, ROWS))
    assert any(name in one for one in change.form_gaps({k: v for k, v in GOOD.items() if k != name}, ROWS))


@pytest.mark.parametrize("name", change.APPROVAL)
@pytest.mark.parametrize("words", ["Yes", "yes, ok", "The Developer said yes, it is approved, go ahead", "all good"])
def test_an_approval_that_only_says_yes_is_none(name, words):
    assert any("not only yes" in one for one in change.form_gaps(GOOD | {name: words}, ROWS))


def test_no_day_is_no_approval():
    assert any("not approved" in one for one in change.form_gaps(GOOD | {change.DATE: "not yet"}, ROWS))


def test_wrong_choice_and_unknown_row():
    assert "must be one of" in change.form_gaps(GOOD | {"Size": "XL"}, ROWS)[0]
    assert "names no row" in change.form_gaps(GOOD | {change.ROW: "FEAT-999"}, ROWS)[0]
    assert "names no row" in change.form_gaps(GOOD | {change.ROW: "none"}, ROWS)[0]
    assert change.form_gaps(GOOD | {change.ROW: "none, because it is a tool"}, ROWS) == []


def test_the_issue_number_is_read_from_the_text_and_not_from_a_note():
    assert change.linked("Closes #570\n<!-- Closes #1 -->") == [570]
    assert change.linked("see #570") == []


def test_a_good_pull_request_passes():
    assert pull() == []


def test_a_commit_without_the_number():
    assert "does not name #570" in pull(commits=[commit(), commit(text="docs: x (#5700)")])[0]


def test_work_before_the_approval():
    assert "approval comes first" in pull(commits=[commit(day=4)])[0]
    assert pull({"Way": "Emergency"}, commits=[commit(day=4)]) == []


def test_a_standard_change_holds_no_app_code():
    way = {"Way": "Standard", "Users are told": "No, because nothing changes for them"}
    assert "no standard change" in pull(way)[0]
    assert "no standard change" in pull(way, files=["docs/planning/locks/x.json"])[0]
    assert pull(way, files=["docs/README.md"]) == []


def test_locked_records_and_design_files_stand_in_the_form():
    assert pull(files=["design/nfr/lock-record.json", "design/nfr/nfr-design.json"]) == []
    assert "locked record" in pull(files=["design/db/locks/01.md"])[0]
    assert "design file" in pull(files=["design/security/security-design.json"])[0]
    assert "design file" in pull({change.TOUCHES: "design/"}, files=["design/security/risks.json"])[0]
    assert pull({change.TOUCHES: "design/security/"}, files=["design/security/risks.json"]) == []


def test_what_users_see_gets_a_line_in_the_changelog():
    assert "CHANGELOG.md" in pull(commits=[commit(text="docs: words\n\n#570")])[0]


def test_a_repair_brings_its_test():
    repair = {"Kind": "Repair of a mistake"}
    assert "test that shows the mistake" in pull(repair)[0]
    assert pull(repair, files=["apps/backend/tests/unit/test_x.py"]) == []


def test_size_s_never_changes_contract_or_database():
    assert "never size S" in pull({"Size": "S"}, files=["contracts/openapi.yaml"])[0]
    assert "never size S" in pull({"Size": "S"}, files=["db/on-device/v006/x.sql"])[0]


@pytest.mark.parametrize(
    "patch",
    [
        "--- /dev/null\n+++ b/apps/frontend/lib/features/goals/goals_page.dart\n+x",
        "+    operationId: getGoals",
        "+CREATE TABLE goal (id INTEGER)",
        '+    <uses-permission android:name="android.permission.CAMERA"/>',
    ],
)
def test_new_page_operation_table_or_permission_is_size_l(patch):
    assert "this is size L" in pull(patch=patch)[0]
    assert pull({"Size": "L"}, patch=patch) == []


def test_a_changed_page_is_not_a_new_page():
    assert pull(patch="--- a/apps/frontend/lib/w_page.dart\n+++ b/apps/frontend/lib/w_page.dart\n+x") == []


def test_more_days_than_the_size_has():
    assert "at most 1" in pull({"Size": "S"}, commits=[commit(6), commit(7)])[0]
    assert "at most 5" in pull(commits=[commit(n) for n in range(6, 12)])[0]
    assert pull({"Size": "L"}, commits=[commit(n) for n in range(6, 20)]) == []


def merged(number, text, files=(), day=4, bot=False):
    return {"number": number, "body": text, "files": list(files), "day": date(2027, 1, day), "bot": bot}


def after(pulls, issue_body, day, finished=True):
    return change.after_gaps(pulls, {570: {"body": issue_body, "finished": finished}}, date(2027, 1, day))


def test_a_merge_without_an_issue_and_an_issue_without_a_merge():
    assert "without an issue" in after([merged(571, "")], "", 5)[0]
    assert after([merged(571, "", bot=True)], "", 5) == []
    assert "no merged pull request" in after([], body(), 5)[0]
    assert after([], body(), 5, finished=False) == []
    assert after([], "an alarm of a robot", 5) == []


def test_an_emergency_gets_its_records_in_2_and_its_test_in_5_working_days():
    text = body(Way="Emergency", Kind="Repair of a mistake")
    first = merged(571, "Closes #570", ["apps/backend/src/x.py"])  # Monday
    assert after([first], text, 6) == []
    assert "records are not written" in after([first], text, 7)[0]
    records = merged(572, "Records of #570", ["docs/x.json"], day=5)
    assert after([first, records], text, 11) == []
    assert "no test shows" in after([first, records], text, 12)[0]
    assert after([first, records, merged(573, "Test of #570", ["apps/backend/tests/test_x.py"])], text, 12) == []


def test_the_form_on_github_has_the_same_fields_and_choices():
    form = yaml.safe_load((ROOT / ".github/ISSUE_TEMPLATE/change.yml").read_text(encoding="utf-8"))
    fields = [one for one in form["body"] if one["type"] != "markdown"]
    assert [one["attributes"]["label"] for one in fields] == list(change.FIELDS)
    assert all(one["validations"]["required"] for one in fields)
    assert {f["attributes"]["label"]: tuple(f["attributes"]["options"]) for f in fields if f["type"] == "dropdown"} == change.CHOICES


def test_every_pull_request_is_checked():
    text = (ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8")
    assert "check_change.py --pull" in text
    assert "edited" in text
    assert "check_change.py --after" in (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
