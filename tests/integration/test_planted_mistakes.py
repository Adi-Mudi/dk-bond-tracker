"""Every mistake that the auditors planted in the checks of a change stays here, so no repair opens an old hole again.

Kit audit 2026-12-30 and 2026-12-31, lines 1, 2, 15 and 16. A case is never taken out; a new hole adds its case. The holes
of single programs stand beside the other tests of the program: test_security_script.py, test_supply_chain.py,
test_library_changes.py, test_settings_list.py and test_origin.py. The one of point 3.1 waits for the Developer.
"""

import importlib.util
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))


def program(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"config/scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


change, records, supply = program("check_change"), program("check_records"), program("check_supply_chain")
BOOK = records.rt.load(records.RULES)
SHA = "b" * 40
PAGE = "apps/frontend/lib/features/watchlist/presentation/pages/a.dart"
NONCE = "apps/backend/src/shared/http/nonce.py"
SETTING = "config/settings/app/app-settings.json"
ROUND = "apps/backend/src/features/sync/round.py"
MATRIX = "ID,Status\nFEAT-238,Deferred\nDBC-H1,Deferred\nDBC-H4,Deferred\n"


def patch(path, *plus, new=False):
    old = "/dev/null" if new else f"a/{path}"
    return f"diff --git a/{path} b/{path}\n--- {old}\n+++ b/{path}\n@@\n" + "".join(f"+{line}\n" for line in plus)


def form(**given):
    filled = dict.fromkeys(change.FIELDS, "none, because nothing of it changes")
    filled |= {"Kind": "Change of a feature", "Class": "Perfective", "Size": "S", "Way": "Normal", "Users are told": "No, inside"}
    filled |= {"What it touches": "design/", change.DATE: "2026-12-31 10:30", change.ROW: "none, because it is new"}
    filled |= dict.fromkeys((n for n in change.APPROVAL if n != change.DATE), "The Developer wishes the list to show more")
    return filled | given


def body(**given):
    return "".join(f"### {name}\n\n{words}\n\n" for name, words in form(**given).items())


def at(hour, minute=0):
    return datetime(2026, 12, 31, hour, minute, tzinfo=change.INDIA)


def commit(hour, text="feat: x\n\n#570"):
    return {"id": "a" * 40, "at": at(hour), "day": at(hour).date(), "text": text}


@pytest.mark.parametrize(
    ("path", "line", "new"),
    [
        ("apps/frontend/lib/features/a/presentation/pages/b_page.dart", "x", True),
        ("apps/frontend/lib/features/a/presentation/pages/details.dart", "x", True),
        ("design/db/governance/classification.json", '  ["owner", "phone_number", "restricted", "yes", "new"],', False),
        (SETTING, '  "abc": 3,', False),
        ("db/on-device/v9/a.sql", "CREATE TABLE x (", False),
    ],
)
def test_a_big_change_is_never_size_s(path, line, new):
    assert change.size_gaps("S", [path], patch(path, line, new=new), 1)


def test_two_pull_requests_of_one_small_issue_on_two_days():
    code = ["apps/backend/src/x.py", "tests/t.py"]
    pulls = [{"number": 571 + n, "body": "Closes #570", "day": date(2026, 12, 28 + n), "files": code, "patch": ""} for n in range(2)]
    found = change.after_gaps(pulls, {570: {"body": body(), "finished": True}}, date(2026, 12, 31), lambda f, p: [])
    assert any("work on 2 days" in one for one in found)


@pytest.mark.parametrize(
    "path",
    [
        "tools/stack/check_library_changes.py",
        "Makefile",
        ".agents/guards/run.py",
        "AGENTS.md",
        "apps/frontend/assets/a.png",
        "apps/backend/run_dev.py",
        "apps/backend/requirements.lock",
        "docs/stack/stack-register.json",
        "docs/stack/lock-record.json",
        "docs/planning/security-requirements.json",
        "design/frontend/stitch/confirmed/watchlist/a.html",
    ],
)
def test_a_standard_change_is_only_what_the_list_allows(path):
    assert any("standard" in one for one in change.pull_gaps(form(Way="Standard"), 570, [commit(11)], [path], ""))


def test_an_approval_with_a_time_that_was_typed_later():
    assert change.pull_gaps(form(), 570, [commit(11)], ["docs/a.md"], "", at(10), at(18))


def test_the_approval_of_another_wish_is_no_approval():
    other = {n: "The Developer said yes to something quite different" for n in change.APPROVAL if n != change.DATE}
    typed = change.written(form(), [(at(10), body(**other)), (at(18), body())])
    assert typed == at(18)
    assert change.pull_gaps(form(), 570, [commit(11)], ["docs/a.md"], "", at(9), typed)


def test_the_robot_and_a_text_without_one_issue(monkeypatch):
    for words in ("Bumps x", "about #570", "Closes #570, closes #571"):
        robot = {"body": words, "user": {"type": "Bot", "login": "dependabot[bot]"}, "labels": [], "head": {"sha": SHA}}
        monkeypatch.setattr(change, "github", lambda path, robot=robot: robot)
        assert "exactly one issue" in change.check_pull(600, "origin/feat")[0]


def test_a_page_in_a_test_folder_is_no_test():
    repair = form(Kind="Repair of a mistake")
    files = ["apps/backend/src/a.py", "tests/integration/README.md"]
    assert any("test" in one for one in change.pull_gaps(repair, 570, [commit(11, "fix: x\n\n#570")], files, "", at(9)))
    outcome = {change.OUTCOME: "The app opens again", change.STOPGAP: "none, because it is final"}
    quick = body(Kind="Repair of a mistake", Way="Emergency", **outcome)
    pull = {"number": 571, "body": "Closes #570", "day": date(2026, 12, 14), "files": files, "patch": ""}
    found = change.after_gaps([pull], {570: {"body": quick, "finished": True}}, date(2026, 12, 31), lambda f, p: [])
    assert any("test" in one for one in found)


@pytest.mark.parametrize(
    ("row", "text"),
    [
        ("FEAT-238", "feat: x\n\n#570"),
        ("none, because it is new", "feat: FEAT-238 auto fetch\n\n#570"),
        ("DBC-H1", "feat: x\n\n#570"),
        ("DBC-H4", "feat: x\n\n#570"),
    ],
)
def test_code_for_a_postponed_row(row, text):
    code = ["apps/backend/src/a.py"]
    assert change.deferred_gaps(form(**{change.ROW: row}), 570, MATRIX, MATRIX, [commit(11, text)], code)


def record_gaps(files, words="", text="Closes #570", labels=(), changed=(), subjects=()):
    pull = {"body": text, "head": {"sha": SHA}, "labels": [{"name": one} for one in labels]}
    return records.change_gaps(BOOK, pull, files, words, list(changed), list(subjects))


SPEC = "docs/specs/FEAT-009.json"
OWN = patch(SPEC, '"FEAT-009.TC-1", "x"')
ALL_OF_A_PAGE = [PAGE, "docs/user/a.md", "design/frontend/a.html", "docs/planning/component-inventory.json", SPEC]
OTHER_TEST = "tests/integration/test_nodes.py"


@pytest.mark.parametrize(
    ("files", "words", "subjects"),
    [
        ([PAGE], patch(PAGE, "Text()"), ()),
        (ALL_OF_A_PAGE, patch(PAGE, "Text()") + OWN, ["fix: FEAT-242 x"]),
        ([SETTING, "design/frontend/a.png"], patch(SETTING, '"abc": 3,'), ()),
        ([SETTING, "docs/stack/trials.json"], patch(SETTING, '"abc": 3,'), ()),
        (["observability/alerts/a.json", "observability/dashboards/x.json"], "", ()),
        ([NONCE, OTHER_TEST, "docs/security/supply-chain.json"], patch(NONCE, "x=1"), ()),
        ([NONCE, "docs/adr/x.json", OTHER_TEST, "docs/security/supply-chain.json"], patch(NONCE, "x=1"), ()),
        ([NONCE, "docs/adr/x.json", "design/security/risks.json", OTHER_TEST], patch(NONCE, "x=1"), ()),
        ([ROUND], patch(ROUND, "    log.event(", '        "brand_new_event",'), ()),
        ([ROUND], patch(ROUND, "self._x = Job(", '    db, "newJob")'), ()),
    ],
)
def test_a_record_that_is_missing_or_belongs_to_something_else(files, words, subjects):
    assert record_gaps(files, words, subjects=subjects)


@pytest.mark.parametrize("reason", ["build or pipeline only", "tests only"])
@pytest.mark.parametrize(
    "path",
    [
        "apps/backend/constraints-android.txt",
        "apps/backend/python-android.sha256",
        "apps/backend/pyproject.toml",
        "apps/frontend/lib/main.dart",
        "contracts/third_party_contract.json",
    ],
)
def test_what_belongs_to_the_app_has_no_easy_reason(reason, path):
    assert record_gaps([path], text=f"Closes #570\nRecords: none, {reason}, read at {SHA[:7]}", labels=["no-docs"])


def test_no_visible_change_is_said_too_easily():
    words = f"Closes #570\nRecords: none, no visible change, read at {SHA[:7]}"
    code = "apps/backend/src/a.py"
    assert record_gaps(["contracts/openapi.yaml"], text=words, labels=["no-docs"], subjects=["refactor: x"])
    assert record_gaps([code, "tests/a.py"], text=words, labels=["no-docs"], changed=["tests/a.py"], subjects=["refactor: x"])
    assert record_gaps([code], text=words, subjects=["refactor: x"])


@pytest.mark.parametrize(
    "files",
    [["docs/a.json"], ["contracts/changelog.json"], ["apps/backend/.env.example", "design/backend/settings.json"]],
)
def test_records_that_come_after_their_code(files):
    pull = {"body": "Closes #570", "head": {"sha": SHA}, "labels": []}
    assert records.late_gaps(pull, files, {"570": "abc"})


@pytest.mark.parametrize(
    ("version", "span", "inside"),
    [
        ("3.5.0", ">= 1.0.0, < 2.0.0 || >= 3.0.0, < 4.0.0", True),
        ("9.9", ">= 9.9.0, < 9.9.3", None),
        ("21", ">= 21.0.0, <= 21.0.4", None),
        ("3.45.0.0", "3.6.14.1-3.41.2.1", False),
    ],
)
def test_the_versions_of_a_warning(version, span, inside):
    assert supply.touches(version, span) is inside


def test_old_lonely_and_given_up_packages(monkeypatch):
    monkeypatch.setattr(supply, "issue_is_open", lambda number: True)
    day = supply.TODAY.isoformat()
    released = {"old": "2021-01-01", "one": day, "good": day}
    found = supply.without_release(released, {"replacement_issues": []}, {"one": "one maker alone"})
    assert [one.split(":")[0] for one in found] == ["old", "one"]
    assert {"npm:glob", "npm:inflight"} <= supply.given_up().keys()
