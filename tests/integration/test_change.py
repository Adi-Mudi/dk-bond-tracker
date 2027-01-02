"""Every change has its issue, its filled form, a clear approval and the right size: each rule with a planted mistake."""

import importlib.util
import sys
from datetime import date, datetime
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_change", ROOT / "config/scripts/check_change.py")
change = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(change)
sys.path.append(str(ROOT / "config/scripts"))  # check_change.py asks check_records.py for the records of an emergency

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
    "Date of the approval": "2027-01-05 14:00",
}


def body(**new):
    form = GOOD | {k.replace("_", " "): v for k, v in new.items()}
    return "\n\n".join(f"### {k}\n\n{v}" for k, v in form.items())


def commit(day=6, text="feat(watchlist): show the next payment (#570)", hour=12):
    at = datetime(2027, 1, day, hour, tzinfo=change.INDIA)
    return {"id": "abcdef1234", "at": at, "day": at.date(), "text": text}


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


@pytest.mark.parametrize("day", ["not yet", "2027-01-05", "2027-01-05 25:00", "5 January 14:00"])
def test_no_day_and_time_is_no_approval(day):
    assert any("not approved" in one for one in change.form_gaps(GOOD | {change.DATE: day}, ROWS))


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
    assert "approval comes first" in pull({"Way": "Emergency"}, commits=[commit(day=4)])[0]
    assert "approval comes first" in pull(commits=[commit(day=5, hour=9)])[0]  # the morning before the approval
    assert pull(commits=[commit(day=5, hour=15)]) == []


def test_work_before_the_issue():
    opened = datetime(2027, 1, 6, 13, tzinfo=change.INDIA)
    assert "the issue comes first" in change.pull_gaps(GOOD, 570, [commit(hour=12)], ["a"], "", opened)[0]
    assert change.pull_gaps(GOOD, 570, [commit(hour=14)], ["a"], "", opened) == []


def test_the_label_and_the_way_say_the_same():
    assert change.label_gaps(GOOD, 570, {"dart"}) == []
    assert "emergency is wrong" in change.label_gaps(GOOD, 570, {"emergency"})[0]
    assert "emergency is missing" in change.label_gaps(GOOD | {"Way": "Emergency"}, 570, set())[0]
    assert "standard-change is missing" in change.label_gaps(GOOD | {"Way": "Standard"}, 570, set())[0]
    assert change.label_gaps(GOOD | {"Way": "Standard: x"}, 570, {"standard-change"}) == []


def test_a_postponed_row_starts_only_with_its_number_and_an_approval():
    before = "ID,Status\nPF-12,Deferred\nPF-13,Deferred\n"
    after = "ID,Status\nPF-12,Draft\nPF-13,Deferred\n"
    row = {change.ROW: "PF-12"}
    assert "was postponed" in change.deferred_gaps(GOOD, 570, before, after)[0]
    assert change.deferred_gaps(GOOD | row, 570, before, after) == []
    assert "only with the approval" in change.deferred_gaps(GOOD | row | {"Way": "Standard"}, 570, before, after)[0]
    assert "only with the approval" in change.deferred_gaps(GOOD | row | {change.DATE: "not yet"}, 570, before, after)[0]
    assert change.deferred_gaps(GOOD, 570, before, before) == []


def test_a_standard_change_holds_no_app_code():
    way = {"Way": "Standard", "Users are told": "No, because nothing changes for them"}
    assert "no standard change" in pull(way)[0]
    assert "no standard change" in pull(way, files=["docs/planning/locks/x.json"])[0]
    assert "no standard change" in pull(way, files=["docs/planning/dk_bond_tracker_global_prd_20261130.json"])[0]
    assert "no standard change" in pull(way, files=["docs/planning/feature-inventory.json"])[0]
    for rule in ("tools/stack/check_stack.py", "Makefile", "AGENTS.md", ".agents/guards/run.py", "docs/source-policy.json",
                 "docs/build/change-rules.json", "apps/frontend/assets/a.png", "design/frontend/themes.json", "tests/conftest.py"):
        assert any("no standard change" in one for one in pull(way, files=[rule])), rule
    assert pull(way, files=["docs/README.md"]) == []
    assert pull(way, files=["tests/integration/test_change.py", "docs/user/watchlist.md"]) == []
    assert pull(way, files=["apps/backend/requirements.txt", "apps/frontend/pubspec.lock"]) == []


def test_locked_records_and_design_files_stand_in_the_form():
    assert pull(files=["design/nfr/lock-record.json", "design/nfr/nfr-design.json"]) == []
    assert "locked record" in pull(files=["design/db/locks/01.md"])[0]
    assert "design file" in pull(files=["design/security/security-design.json"])[0]
    assert "design file" in pull({change.TOUCHES: "design/"}, files=["design/security/risks.json"])[0]
    assert pull({change.TOUCHES: "design/security/"}, files=["design/security/risks.json"]) == []


def test_what_users_see_gets_a_line_in_the_changelog():
    assert "CHANGELOG.md" in pull(commits=[commit(text="docs: words\n\n#570")])[0]


def test_a_repair_brings_its_test():
    repair, fix = {"Kind": "Repair of a mistake"}, [commit(text="fix(watchlist): the next payment is right (#570)")]
    assert "test that shows the mistake" in pull(repair, fix)[0]
    assert "test that shows the mistake" in pull(repair, fix, files=["tests/integration/README.md"])[0]
    assert pull(repair, fix, files=["apps/backend/tests/unit/test_x.py"]) == []
    hidden = [commit(text="refactor(watchlist): the next payment (#570)")]
    told = pull(repair | {"Users are told": "No, inside"}, hidden, files=["apps/backend/tests/unit/test_x.py"])
    assert "has a fix commit" in told[0]


def test_the_moment_when_the_approval_was_typed_counts():
    start = datetime(2027, 1, 5, 9, 0, tzinfo=change.INDIA)
    late = datetime(2027, 1, 6, 18, 0, tzinfo=change.INDIA)
    empty = body(**{change.DATE: ""})
    assert change.written(GOOD, [(start, body())]) == start
    assert change.written(GOOD, [(start, empty), (late, body())]) == late
    assert change.written(GOOD, [(start, empty)]) is None
    other = body(**{"Request in the Developer's own words": "I want to see the yield of each bond"})
    assert change.written(GOOD, [(start, other), (late, body())]) == late  # another wish with the same time
    told = change.pull_gaps(GOOD, 570, [commit(day=6, hour=12)], ["a"], "", start, late)
    assert "after the first commit" in told[0]
    assert change.pull_gaps(GOOD, 570, [commit(day=6, hour=12)], ["a"], "", start, start) == []


def test_no_app_code_for_a_postponed_feature():
    matrix = "ID,Status\nFEAT-238,Deferred\n"
    named = [commit(text="feat(sync): FEAT-238 fetch alone (#570)")]
    app = ["apps/backend/src/features/sync/round.py"]
    assert "is postponed in the matrix" in change.deferred_gaps(GOOD, 570, matrix, matrix, named, app)[0]
    assert "is postponed" in change.deferred_gaps(GOOD | {change.ROW: "FEAT-238"}, 570, matrix, matrix, [commit()], app)[0]
    assert change.deferred_gaps(GOOD, 570, matrix, matrix, named, ["docs/specs/FEAT-238.json"]) == []
    table = "ID,Status\nDBC-H1,Deferred\n"
    assert "DBC-H1 is postponed" in change.deferred_gaps(GOOD | {change.ROW: "DBC-H1"}, 570, table, table, [commit()], app)[0]
    assert change.deferred_gaps(GOOD | {change.ROW: "DBC-H12"}, 570, table, table, [commit()], app) == []
    assert change.deferred_gaps(GOOD, 570, matrix, matrix, [commit()], app) == []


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


def lines(path, *text):
    return "\n".join([f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}", *text])


@pytest.mark.parametrize(
    "patch",
    [
        lines("design/db/governance/classification.json", "+app_settings,phone_number,confidential,yes,typed by the owner"),
        lines("design/db/governance/classification.json", '+  ["owner", "phone_number", "restricted", "yes", "typed"],'),
        lines("docs/planning/security-requirements.json", '+   ["SEC-99", "the app asks twice"],'),
        "--- /dev/null\n+++ b/apps/frontend/lib/core/storage/second_lock.dart\n+x",
        "--- /dev/null\n+++ b/apps/backend/src/features/portfolio/checkout.py\n+x",
        "+        - createTable:",
    ],
    ids=["personal data", "personal data as a record", "safety requirement", "safety file", "payment step", "table by Liquibase"],
)
def test_new_personal_data_safety_or_payment_is_size_l(patch):
    for size in ("S", "M"):
        assert "this is size L" in pull({"Size": size}, patch=patch)[0]
    assert pull({"Size": "L"}, patch=patch) == []


@pytest.mark.parametrize(
    "patch",
    [
        lines("config/settings/app/app-settings.json", '+    "new_wait_ms": 5000,'),
        lines("design/backend/settings.json", '+   "name": "DKBT_NEW",'),
    ],
)
def test_a_new_setting_is_never_size_s(patch):
    assert "a new setting: this is never size S" in pull({"Size": "S"}, patch=patch)
    assert pull(patch=patch) == []


def test_a_changed_setting_is_not_a_new_one():
    patch = lines("config/settings/app/app-settings.json", '-    "read": 5000,', '+    "read": 4000,')
    assert pull({"Size": "S"}, patch=patch) == []


def test_a_changed_page_is_not_a_new_page():
    assert pull(patch="--- a/apps/frontend/lib/w_page.dart\n+++ b/apps/frontend/lib/w_page.dart\n+x") == []


def test_more_days_than_the_size_has():
    assert "at most 1" in pull({"Size": "S"}, commits=[commit(6), commit(7)])[0]
    assert "at most 5" in pull(commits=[commit(n) for n in range(6, 12)])[0]
    assert pull({"Size": "L"}, commits=[commit(n) for n in range(6, 20)]) == []


def merged(number, text, files=(), day=4):
    return {"number": number, "body": text, "files": list(files), "day": date(2027, 1, day), "patch": ""}


def one_record(files, patch):
    """Stands for docs/build/change-rules.json: code of the engine needs docs/x.json."""
    return [] if "docs/x.json" in files or not any(f.startswith("apps/") for f in files) else ["docs/x.json"]


def test_the_days_of_all_pull_requests_of_one_issue_count():
    pulls = [merged(571, "Closes #570", day=4), merged(572, "Closes #570", day=5)]
    assert "work on 2 days in 2 pull requests, size S" in after(pulls, body(Size="S"), 5)[0]
    assert after(pulls, body(Size="M"), 5) == []
    assert after([one | {"day": date(2027, 1, 4)} for one in pulls], body(Size="S"), 5) == []


def after(pulls, issue_body, day, finished=True):
    issues = {570: {"body": issue_body, "finished": finished}}
    return change.after_gaps(pulls, issues, date(2027, 1, day), one_record)


def test_a_merge_without_an_issue_and_an_issue_without_a_merge():
    assert "without an issue" in after([merged(571, "")], "", 5)[0]
    assert "no merged pull request" in after([], body(), 5)[0]
    assert after([], body(), 5, finished=False) == []
    assert after([], "an alarm of a robot", 5) == []


def test_an_emergency_gets_its_records_in_2_and_its_test_in_5_working_days():
    text = body(Way="Emergency", Kind="Repair of a mistake")
    ended = text + "\n\n### Outcome and side effects\n\nThe list opens again and nothing else changed"
    ended += "\n\n### Stopgap\n\nnone, because the repair is the real one"
    first = merged(571, "Closes #570", ["apps/backend/src/x.py"])  # Monday
    assert after([first], text, 6) == []
    assert "records are not written" in after([first], text, 7)[0]
    other = merged(572, "Closes #570", ["docs/other.json"], day=5)
    assert "records are not written" in after([first, other], text, 7)[0]  # any other document is not enough
    records = merged(572, "Closes #570", ["docs/x.json"], day=5)
    assert after([first, records], text, 11) == []
    assert "no test shows" in after([first, records], ended, 12)[0]
    test = merged(573, "Closes #570", ["apps/backend/tests/test_x.py"])
    assert after([first, records, test], ended, 12) == []
    left = after([first, records, test], text, 12)
    assert len(left) == 2
    assert "Outcome and side effects" in left[0]
    assert "Stopgap" in left[1]


@pytest.mark.parametrize(("words", "good"), [("it stays", False), ("#570", False), ("#999", False), ("own issue #571", True)])
def test_a_stopgap_is_taken_out_or_has_its_own_issue(words, good):
    form = {change.OUTCOME: "The list opens again and nothing else changed", change.STOPGAP: words}
    found = change.emergency_gaps(570, form, 6, False, True, [], {570, 571})
    assert (found == []) is good


def invented_github(monkeypatch, **more):
    """A good issue #570 and a good pull request that closes it; a test changes one thing."""
    issue = {"body": body(), "created_at": "2027-01-04T00:00:00Z", "state": "open"}
    pull = {"body": "Closes #570", "user": {"type": "User"}, "labels": [], "merged_at": None, "head": {"ref": "570-next-payment"}} | more
    monkeypatch.setattr(change, "github", lambda path: pull if "/pulls/" in path else issue)
    monkeypatch.setattr(change, "matrix_rows", lambda: ROWS)
    monkeypatch.setattr(change, "run", lambda *a: "")
    monkeypatch.setattr(change.rt, "text_at", lambda *a: "ID,Status\n")
    monkeypatch.setattr(change, "work", lambda *a: ([commit()], ["docs/a.md"], ""))
    monkeypatch.setattr(change, "revisions_of", lambda *a: [(datetime(2027, 1, 5, 14, tzinfo=change.INDIA), body())])
    return issue, pull


def test_a_closed_issue_is_refused_until_the_merge(monkeypatch):
    """#773: a closed issue is no order for new work; after the merge GitHub has closed it itself, and that is right."""
    issue, pull = invented_github(monkeypatch)
    assert change.check_issue(570)[2] == change.check_pull(700, "origin/feat") == []
    issue["state"] = "closed"
    assert any("#570 is closed" in one for one in change.check_issue(570)[2])
    assert any("#570 is closed" in one for one in change.check_pull(700, "origin/feat"))
    pull["merged_at"] = "2027-01-06T00:00:00Z"
    assert change.check_pull(700, "origin/feat") == []


def gaps_of_the_name(monkeypatch, name, number=778, **more):
    invented_github(monkeypatch, head={"ref": name}, **more)
    return change.check_pull(number, "origin/feat")


@pytest.mark.parametrize("name", ["next-payment", "571-next-payment", "feat-570-next-payment", "5700-next", "570x"])
def test_the_branch_holds_the_number_of_the_issue_it_closes(monkeypatch, name):
    """#773: no number, or the number of another issue."""
    found = gaps_of_the_name(monkeypatch, name)
    assert len(found) == 1
    assert "does not hold the number of #570" in found[0]


@pytest.mark.parametrize("name", ["570-next-payment", "fix/570-next", "fix-issue-570-next", "570"])
def test_a_branch_with_the_right_number_passes(monkeypatch, name):
    assert gaps_of_the_name(monkeypatch, name) == []


def test_a_pull_request_that_closes_several_issues_stays_refused(monkeypatch):
    """A branch with one of the numbers does not make it right."""
    found = gaps_of_the_name(monkeypatch, "570-next", body="Closes #570, closes #571")
    assert len(found) == 1
    assert "exactly one issue" in found[0]


def test_a_pull_request_from_before_the_rule_keeps_its_branch(monkeypatch):
    assert gaps_of_the_name(monkeypatch, "next-payment", 777) == []
    assert gaps_of_the_name(monkeypatch, "next-payment", 778) != []


@pytest.mark.parametrize("name", ["version-robot-123-1", "dependabot/pip/apps/backend/x-1.2.3", "feat", "dev", "main"])
def test_the_free_branches_need_no_number(monkeypatch, name):
    assert gaps_of_the_name(monkeypatch, name) == []


def test_the_branches_of_github_from_before_the_rule_keep_their_names(monkeypatch):
    """A fixed list, docs/build/old-branches.json. The number here changes with it, so the list never grows unseen."""
    names = change.old_branches()
    assert len(names) == len(set(names)) == 137
    assert names == sorted(names)
    assert not [one for one in names if change.issue_number.name_numbers(one) or change.issue_number.is_free(one)]
    for name in ("feat-033-portfolio-goals", "two-apps-no-faults", names[0], names[-1]):
        assert name in names
        assert gaps_of_the_name(monkeypatch, name) == []
    for name in ("two-apps-no-faults-2", "feat-033", "Two-apps-no-faults", "new-work"):
        assert "does not hold the number of #570" in gaps_of_the_name(monkeypatch, name)[0]


def test_odd_characters_in_the_name_of_a_branch_are_only_data(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    name = "x$(touch\tplanted);`touch${IFS}planted`\n::error::planted\x1b[31m"
    invented_github(monkeypatch, head={"ref": name})
    assert change.main(["--pull", "778"]) == 1
    out = capsys.readouterr().out
    assert "does not hold the number of #570" in out
    assert "\n::error::" not in out  # no order to GitHub and no colour for the screen
    assert "\x1b" not in out
    assert list(tmp_path.iterdir()) == []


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
    assert "labeled" in text
    assert "check_change.py --after" in (ROOT / ".github/workflows/weekly.yml").read_text(encoding="utf-8")
