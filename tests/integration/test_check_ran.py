# traces: FEAT-236, FEAT-118
"""config/scripts/check_ran.py reads the result list of a run: a named test that did not run, was skipped or failed is red,
whatever switched it off (issue 705). The lists of pytest and Flutter here come from real small runs."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_ran", ROOT / "config/scripts/check_ran.py")
check_ran = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_ran)

BAIT = (ROOT / "tests/integration/test_this_run.py").read_text(encoding="utf-8")
GOOD = """import pytest

@pytest.mark.parametrize("bank", ["SBI [1]", "PNB", "BOB"])
def test_bank(bank):
    assert bank
"""


def book(file="tests/integration/test_a.py", name="test_bank", check="test", **more):
    return {"faults": [{"id": "1", "state": "guarded", "tests": [{"file": file, "name": name, "check": check, **more}]}]}


@pytest.fixture
def run(tmp_path):
    """A real run of pytest over a small project; what the program says about its list."""
    place = tmp_path / "tests/integration"
    place.mkdir(parents=True)
    (tmp_path / "tests/pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (place / "test_this_run.py").write_text(BAIT, encoding="utf-8")

    def one(text=GOOD, *words, python=(), faults=None, **files):
        (place / "test_a.py").write_text(text, encoding="utf-8")
        for name, words_of_it in files.items():
            (place / name.replace("_py", ".py")).write_text(words_of_it, encoding="utf-8")
        ran = tmp_path / "ran.xml"
        subprocess.run(
            [sys.executable, *python, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "junit_family=xunit1", f"--junitxml={ran}", "tests", *words],
            cwd=tmp_path,
            env={k: v for k, v in os.environ.items() if not k.startswith("PYTEST")},
            capture_output=True,
            timeout=60,
            check=False,
        )
        return check_ran.judge("test", ran, faults or book(cases=3), tmp_path)

    return one


def test_an_honest_run_is_green(run):
    assert run() == []
    assert run(GOOD + "\n@pytest.mark.skip\ndef test_of_nobody(): ...\n") == [], "only a named test may not be skipped"


TEST = "tests/integration/test_a.py: 'test_bank'"


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ('["SBI [1]", "PNB", "BOB"]', "[]", f"{TEST} was skipped"),
        ('"PNB", "BOB"', "", f"{TEST} has 1 passed cases, not 3"),
        ("    assert bank", "    pytest.skip('x')", f"{TEST} was skipped"),
        ("    assert bank", "    pytest.xfail('x')", f"{TEST} was skipped"),
        ("@pytest", "@pytest.mark.skip\n@pytest", f"{TEST} was skipped"),
        ("@pytest", "@pytest.mark.xfail\n@pytest", None),  # it ran and passed
        ("def test_bank", "def bank", f"{TEST} did not run"),
        ("def test_bank(bank):\n    assert bank", "class TestA:\n    def test_bank(self, bank): ...", f"{TEST} did not run"),
        ("    assert bank", "    assert not bank", "tests/integration/test_a.py: test_bank[PNB] failed"),
        ("import pytest", "import pytest, nothing_like_this", "failed"),
    ],
)
def test_a_named_test_that_did_not_pass_is_red(run, old, new, said):
    assert GOOD.count(old) >= 1
    bad = run(GOOD.replace(old, new, 1))
    assert (said is None and bad == []) or any(said in one for one in bad), bad


@pytest.mark.parametrize(
    "words",
    [["--ignore=tests/integration/test_a.py"], ["--deselect", "integration/test_a.py::test_bank"], ["-k", "this_run"], ["--setup-only"]],
)
def test_a_word_of_the_command_that_takes_out_a_test_is_red(run, words):
    """34-6 and 29-8: nobody reads the words any more, the list shows it."""
    assert any("did not run" in one or "did not run its tests" in one for one in run(GOOD, *words))


@pytest.mark.parametrize(
    "conftest",
    [
        "collect_ignore = ['test_a.py']\n",
        "def pytest_collection_modifyitems(items):\n    items[:] = [one for one in items if 'bank' not in one.name]\n",
        "def pytest_pyfunc_call(pyfuncitem):\n    return True\n",
        "import pytest\n@pytest.fixture(autouse=True)\ndef off(request):\n    if 'bank' in request.node.name:\n        pytest.skip()\n",
    ],
)
def test_a_conftest_that_switches_off_a_test_is_red(run, conftest):
    """34-5."""
    assert run(conftest_py=conftest) != []


def test_a_run_without_asserts_is_red(run):
    """python -O leaves out each plain assert, so an emptied check passes."""
    assert run(python=("-O",)) != []
    assert run(GOOD, "--assert=plain", python=("-O",)) != []


@pytest.mark.parametrize("python", ["3.13", "3.14"])
@pytest.mark.parametrize("group", ["", ".TestAll"])
def test_a_test_that_a_library_makes_stands_under_our_own_file(python, group):
    """schemathesis makes the tests of the generated requests, and pytest names the file of the library: with
    another Python the same 15 tests were "missing in the run"."""
    library = f"../../.venv/lib/python{python}/site-packages/schemathesis/generation/hypothesis/builder.py"
    made = f'<testcase classname="tests.test_made{group}" name="test_it[GET /bonds]" file="{library}"/>'
    found, _ = check_ran.of_pytest("engine-tests", f"<testsuites>{made}</testsuites>")
    assert found == [("apps/backend/tests/test_made.py", "test_it[GET /bonds]", group.strip("."), "passed")]


@pytest.mark.parametrize("text", [None, "", "<testsuites", "<testsuites/>", "{}"])
def test_a_list_that_is_missing_empty_or_broken_is_red(tmp_path, text):
    ran = tmp_path / "ran.xml"
    if text is not None:
        ran.write_text(text, encoding="utf-8")
    for check in ("test", "engine-tests", "app-tests"):
        assert check_ran.judge(check, ran, book(check=check), tmp_path) != []


DART = "apps/frontend/test/a_test.dart"


def flutter_list(top, *tests, end=True, groups=("",)):
    """The lines of Flutter 3.47.9, as the real run below writes them. tests: (name, result, skipped)."""
    lines = [{"type": "suite", "suite": {"id": 0, "platform": "vm", "path": str(top / DART)}}]
    lines += [{"type": "testStart", "test": {"id": 1, "name": f"loading {top / DART}", "suiteID": 0, "groupIDs": []}}]
    lines += [{"type": "testDone", "testID": 1, "result": "success", "skipped": False, "hidden": True}]
    lines += [{"type": "group", "group": {"id": 10 + n, "suiteID": 0, "name": name}} for n, name in enumerate(groups)]
    for number, (name, result, skipped) in enumerate(tests, 50):
        whole = f"{groups[-1]} {name}".strip()
        ids = [10 + n for n in range(len(groups))]
        lines += [{"type": "testStart", "test": {"id": number, "name": whole, "suiteID": 0, "groupIDs": ids}}]
        lines += [{"type": "testDone", "testID": number, "result": result, "skipped": skipped, "hidden": False}]
    lines += [{"type": "done", "success": end}] if end is not None else []
    return "\n".join(map(json.dumps, lines)) + "\n"


def flutter(top, text, name="it is $one", **more):
    (top / "ran.json").write_text(text, encoding="utf-8")
    (top / "ran.release").write_text(f"{check_ran.LOCK} real\n{check_ran.LOCK} trial\n", encoding="utf-8")
    return check_ran.judge("app-tests", top / "ran.json", book(DART, name, "app-tests", **more), top)


OK = ("success", False)


@pytest.mark.parametrize(
    ("tests", "name", "more", "said"),
    [
        ([("it is a", *OK), ("it is b", *OK)], "it is $one", {"cases": 2}, None),
        ([("it is a", *OK), ("it is b", *OK)], "it is $one", {"cases": 3}, "has 2 passed cases, not 3"),
        ([("it is a", *OK)], "it is ${one.name}", {}, None),
        ([("5 $ (or [more])", *OK)], r"5 \$ (or [more])", {}, None),
        ([("it is a", "success", True)], "it is $one", {}, "was skipped"),
        ([("it is a", "failure", False)], "it is $one", {}, "failed"),
        ([("it is a", "error", False)], "it is $one", {}, "failed"),
        ([("but it is a", *OK)], "it is $one", {}, "did not run"),
        ([("it", *OK), ("it", *OK)], "it", {}, "two tests have this name"),
        ([], "it", {}, "not one test ran"),
    ],
)
def test_the_list_of_flutter(tmp_path, tests, name, more, said):
    bad = flutter(tmp_path, flutter_list(tmp_path, *tests), name, **more)
    assert (said is None and bad == []) or any(said in one for one in bad), bad


def test_the_names_of_the_groups_stand_in_front(tmp_path):
    for groups in (("", "all"), ("", "all", "all of it")):
        assert flutter(tmp_path, flutter_list(tmp_path, ("it", *OK), groups=groups), "it") == []
        assert flutter(tmp_path, flutter_list(tmp_path, ("it", *OK), groups=groups), "all it") != []


@pytest.mark.parametrize("end", [None, False])
def test_a_run_of_flutter_that_did_not_end_well_is_red(tmp_path, end):
    assert flutter(tmp_path, flutter_list(tmp_path, ("it", *OK), end=end), "it") != []
    assert flutter(tmp_path, flutter_list(tmp_path, ("it", *OK))[:-20], "it") != [], "a line that breaks off"


@pytest.mark.parametrize("lines", ["", f"{check_ran.LOCK} real\n", f"{check_ran.LOCK} trial\n", "test/b_test.dart real\ntest/b_test.dart trial\n"])
def test_the_lock_tests_run_as_a_release_in_both_apps(tmp_path, lines):
    assert flutter(tmp_path, flutter_list(tmp_path, ("it", *OK)), "it") == []
    (tmp_path / "ran.release").write_text(lines, encoding="utf-8")
    assert any("as a release" in one for one in check_ran.judge("app-tests", tmp_path / "ran.json", book(DART, "it", "app-tests"), tmp_path))


@pytest.mark.skipif(shutil.which("flutter") is None, reason="the job of these tests has no Flutter; the lists above are saved ones")
def test_a_real_run_of_flutter_with_a_skipped_test(tmp_path):
    """skip: true ends as "success" and "skipped", and the words of the group stand in front."""
    here = ROOT / "apps/frontend/build/check_ran"
    here.mkdir(parents=True, exist_ok=True)
    words = "import 'package:flutter_test/flutter_test.dart';\nvoid main() {{ group('all', () {{\n  for (final one in ['a', 'b']) {{ test('it is $one', () {{}}, skip: {off}); }}\n}}); }}\n"
    for off, said in (("false", None), ("one == 'a'", "was skipped")):
        (here / "a_test.dart").write_text(words.format(off=off), encoding="utf-8")
        ran = tmp_path / "ran.json"
        subprocess.run(
            ["flutter", "test", "--no-pub", "--file-reporter", f"json:{ran}", "build/check_ran/a_test.dart"],
            cwd=ROOT / "apps/frontend", capture_output=True, timeout=200, check=True,
        )
        (tmp_path / "ran.release").write_text(f"{check_ran.LOCK} real\n{check_ran.LOCK} trial\n", encoding="utf-8")
        bad = check_ran.judge("app-tests", ran, book("apps/frontend/build/check_ran/a_test.dart", "it is $one", "app-tests", cases=2), ROOT)
        assert (said is None and bad == []) or any(said in one for one in bad), bad


def test_only_the_named_tests_of_this_check_are_asked_for(run):
    other = book("apps/frontend/test/b_test.dart", "other", "app-tests")["faults"][0]
    waits = {**book(name="test_gone")["faults"][0], "state": "waiting"}
    assert run(faults={"faults": [*book()["faults"], other, waits]}) == []


def test_the_command_says_red_and_runs_the_look_of_the_fault_list(tmp_path):
    def call(*args):
        return subprocess.run(
            [sys.executable, "-I", "-B", ROOT / "config/scripts/check_ran.py", *args], cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False
        )

    done = call("test", tmp_path / "ran.xml")
    assert done.returncode == 1 and re.search(r"^RED .*ran\.xml", done.stdout, re.MULTILINE), done.stdout + done.stderr
    assert "faults: " in done.stdout, "check_fault_list.py ran too"
    for words in ((), ("test",), ("other", tmp_path / "ran.xml")):
        assert call(*words).returncode == 2


def test_each_run_of_pytest_holds_its_bait():
    for check, (file, name) in check_ran.BAITS.items():
        assert f"def {name}(" in (ROOT / file).read_text(encoding="utf-8"), check


def make(top, target, **words):
    """The real recipe of the Makefile with small tools in place of pytest and flutter that write down their words."""
    tool = top / "tool"
    tool.write_text(f'#!/bin/bash\necho "${{DKBT_RELEASE_RAN:-}} ${{0##*/}} $*" >> {top}/asked\n', encoding="utf-8")
    tool.chmod(0o755)
    for name in ("flutter", "bash"):
        shutil.copy(tool, top / name)
    text = (ROOT / "Makefile").read_text(encoding="utf-8").replace("export TMPDIR :=", "export TMPDIR ?=")
    (top / "Makefile").write_text(text, encoding="utf-8")
    (top / "apps/frontend").mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PATH": f"{top}:{os.environ['PATH']}", "TMPDIR": str(top)}
    subprocess.run(["make", "-s", target, f"PY={tool}", *(f"{k}={v}" for k, v in words.items())], cwd=top, env=env, check=True, timeout=60)
    return (top / "asked").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("target", "word"),
    [("coverage-engine", "--junitxml=/x/ran.xml -o junit_family=xunit1"), ("coverage-app", "--file-reporter json:/x/ran.xml")],
)
def test_the_makefile_writes_the_list_only_when_it_is_asked(tmp_path, target, word):
    assert "ran." not in make(tmp_path, target)
    assert word in make(tmp_path, target, RAN="/x/ran.xml")


def test_the_release_run_gets_a_list_of_its_own(tmp_path):
    line = [one for one in make(tmp_path, "coverage-app", RAN="/x/ran.json").splitlines() if "release_tests.sh" in one]
    assert line == [f"/x/ran.release bash config/scripts/release_tests.sh {check_ran.LOCK}"]


@pytest.mark.parametrize(("said", "lines"), [("+2: All tests passed!", ["real", "trial"]), ("+2 -1: Some tests failed.", [])])
def test_only_a_green_release_run_writes_its_line(tmp_path, said, lines):
    """The real script with a small Flutter: a line of an older run is gone, a red run writes none."""
    sdk, ran = tmp_path / "sdk", tmp_path / "ran.release"
    for name, words in {
        "bin/flutter": ":",
        "bin/cache/dart-sdk/bin/dartaotruntime": ":",
        "bin/cache/artifacts/engine/linux-x64/flutter_tester": f"echo '{said}'",
    }.items():
        (sdk / name).parent.mkdir(parents=True, exist_ok=True)
        (sdk / name).write_text(f"#!/bin/bash\n{words}\n", encoding="utf-8")
        (sdk / name).chmod(0o755)
    ran.write_text("an older line\n", encoding="utf-8")
    env = {**os.environ, "PATH": f"{sdk / 'bin'}:{os.environ['PATH']}", "DKBT_RELEASE_RAN": str(ran)}
    done = subprocess.run(
        ["bash", ROOT / "config/scripts/release_tests.sh", check_ran.LOCK], env=env, capture_output=True, text=True, timeout=60, check=False
    )
    assert (done.returncode == 0) is bool(lines), done.stdout + done.stderr
    assert ran.read_text(encoding="utf-8").splitlines() == [f"{check_ran.LOCK} {one}" for one in lines]


# the report of a run, and its comparison with docs/build/test-report-base.json
REPORTS = importlib.util.spec_from_file_location("compare_reports", ROOT / "config/scripts/compare_reports.py")
compare_reports = importlib.util.module_from_spec(REPORTS)
REPORTS.loader.exec_module(compare_reports)
A, B = "tests/integration/test_a.py", "tests/integration/test_b.py"
TESTS = [(A, "test_1[x|y]", "", "passed"), (A, "test_2", "TestC", "failed"), (B, "test_3", "", "skipped"), (B, "test_4", "", "passed")]
AROUND = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "77", "GITHUB_RUN_ATTEMPT": "2"}


def test_a_report_holds_names_results_numbers_and_nothing_else():
    made = check_ran.report("test", TESTS, None, AROUND, "2027-01-02")
    assert made == {
        "check": "test", "android": None, "commit": "a" * 40, "run": "77-2", "day": "2027-01-02", "broken": None,
        "sums": {"passed": 2, "failed": 1, "skipped": 1},
        "files": {
            A: {"passed": ["test_1[x|y]"], "failed": ["TestC test_2"], "skipped": []},
            B: {"passed": ["test_4"], "failed": [], "skipped": ["test_3"]},
        },
    }  # fmt: skip
    assert check_ran.report("phone-first", TESTS, None, {**AROUND, "API": "28"}, "2027-01-02")["android"] == 28


def test_no_error_no_reason_and_no_path_of_a_computer_gets_into_the_report(run, tmp_path):
    run(GOOD + "\ndef test_bad():\n    assert 'secret words'.isdigit()\n\n@pytest.mark.skip('my reason')\ndef test_off(): ...\n")
    tests, _ = check_ran.read("test", tmp_path / "ran.xml", tmp_path)
    text = json.dumps(check_ran.report("test", tests, None, {}, "2027-01-02"))
    assert "test_bad" in text and "test_off" in text
    assert not re.search(rf"secret|my reason|{re.escape(str(tmp_path))}|{os.uname().nodename}\b", text)
    (tmp_path / "ran.json").write_text(flutter_list(tmp_path, (f"reads {tmp_path}/a.txt", *OK)), encoding="utf-8")
    assert str(tmp_path) not in json.dumps(check_ran.read("app-tests", tmp_path / "ran.json", tmp_path)[0])


def test_the_page_of_the_run_gets_clean_names():
    made = check_ran.report("test", [(A, "test_1[@all | <b>\n# x`]", "", "failed")], None, AROUND, "2027-01-02")
    lines = check_ran.table(made).splitlines()
    assert "| test | 0 | 1 | 0 |" in lines
    red = next(one for one in lines if "test_1" in one)
    assert not re.search(r"[@|<>`]", red), red
    assert "no finished result list" in check_ran.table(check_ran.report("test", [], "no finished result list", AROUND, "2027-01-02"))


NUMBERS = {"tests/a.py": 3, "tests/b.py": 2}


@pytest.mark.parametrize(
    ("now", "changed", "said"),
    [
        (NUMBERS, [], []),
        ({**NUMBERS, "tests/a.py": 4}, [], []),  # more is green in a file that nobody changed
        ({**NUMBERS, "tests/a.py": 2}, [], ["tests/a.py has 2 passed tests, not 3"]),
        ({"tests/b.py": 2}, [], ["tests/a.py is missing"]),
        ({**NUMBERS, "tests/c.py": 1}, [], []),
        ({**NUMBERS, "tests/a.py": 4}, ["tests/a.py"], ["tests/a.py has 4 passed tests, not 3"]),
        ({**NUMBERS, "tests/c.py": 1}, ["tests/c.py"], ["tests/c.py has 1 passed tests and no line"]),
        ({"tests/b.py": 2}, ["tests/a.py"], ["tests/a.py is missing"]),
        (NUMBERS, ["tests/a.py", "README.md"], []),
        ({}, [], ["tests/a.py is missing", "tests/b.py is missing"]),
    ],
)
def test_the_numbers_are_compared_with_the_last_accepted_state(now, changed, said):
    bad = check_ran.compared(now, NUMBERS, changed)
    assert len(bad) == len(said) and all(words in one for words, one in zip(said, bad, strict=True)), bad
    if any("passed tests" in one for one in said):
        assert '"passed": ' in bad[0], "it prints the line to write"


def test_renew_changes_only_the_files_of_the_report(tmp_path):
    base = tmp_path / "base.json"
    book = {"version": "0.1.0", "versionStage": "dev.1", "checks": {"test": {A: {"passed": 1}, "tests/z.py": {"passed": 9}}, "app-tests": {"x": {"passed": 1}}}}
    base.write_text(json.dumps(book), encoding="utf-8")
    report = tmp_path / "test-report.json"
    good = [one for one in TESTS if one[3] != "failed"]
    report.write_text(json.dumps(check_ran.report("test", good, None, AROUND, "2027-01-02")), encoding="utf-8")
    assert check_ran.renew(report, base) == 0
    now = json.loads(base.read_text(encoding="utf-8"))
    assert now["checks"] == {"app-tests": {"x": {"passed": 1}}, "test": {A: {"passed": 1}, B: {"passed": 1}, "tests/z.py": {"passed": 9}}}
    assert f'  "{A}": {{\n    "passed": 1\n   }},\n' in base.read_text(encoding="utf-8")
    for tests, broken in ((TESTS, None), ([], "no finished result list")):
        report.write_text(json.dumps(check_ran.report("test", tests, broken, AROUND, "2027-01-02")), encoding="utf-8")
        before = base.read_text(encoding="utf-8")
        assert check_ran.renew(report, base) == 1, "a red run is no accepted state"
        assert base.read_text(encoding="utf-8") == before


def test_what_a_reader_must_see_is_printed():
    old, new = book(cases=3, sha256="1"), book(cases=3, sha256="1")
    assert check_ran.weaker(old, new, {"test": {A: {"passed": 3}}}, {"test": {A: {"passed": 3}}}) == []
    one = new["faults"][0]["tests"][0]
    one |= {"cases": 2, "sha256": "2"}
    said = check_ran.weaker(old, new, {"test": {A: {"passed": 3}, B: {"passed": 1}}}, {"test": {A: {"passed": 2}}})
    for words in ("'test_bank' has a new sum", "'test_bank' has 2 cases, before 3", f"{A}: 2 passed tests, before 3", f"{B}: no line any more, before 1"):
        assert any(words in one for one in said), (words, said)
    assert any("'test_bank' left the list" in one for one in check_ran.weaker(old, {"faults": []}, {}, {}))
    new["faults"][0]["state"] = "open"
    assert any("is no longer guarded" in one for one in check_ran.weaker(old, new, {}, {}))
    assert any("conftest.py has a new sum" in one for one in check_ran.weaker({**old, "beside": {"tests/conftest.py": "1"}}, old, {}, {}))


@pytest.mark.parametrize("text", [None, "{"])
def test_the_report_and_the_table_are_written_before_the_judgement(tmp_path, text):
    ran, page = tmp_path / "ran.xml", tmp_path / "page.md"
    if text:
        ran.write_text(text, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-I", "-B", ROOT / "config/scripts/check_ran.py", "test", ran],
        env={"PATH": os.environ["PATH"], **AROUND, "GITHUB_STEP_SUMMARY": str(page)}, capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    assert done.returncode == 1
    made = json.loads((tmp_path / "test-report.json").read_text(encoding="utf-8"))
    assert made["broken"].startswith("no finished result list") and made["files"] == {}
    assert "no finished result list" in page.read_text(encoding="utf-8")


def test_two_reports_are_compared(tmp_path):
    old = check_ran.report("test", [(A, "one", "", "passed"), (A, "two", "", "passed"), (A, "gone", "", "passed")], None, AROUND, "2027-01-01")
    new = check_ran.report("test", [(A, "one", "", "failed"), (A, "two", "", "skipped"), (B, "more", "", "passed")], None, {"GITHUB_SHA": "b" * 40}, "2027-01-02")
    for name, made in (("old", old), ("new", new), ("app", {**new, "check": "app-tests"}), ("phone", {**new, "android": 28})):
        (tmp_path / name).write_text(json.dumps(made), encoding="utf-8")
    assert compare_reports.differences(old, new) == {
        "new": [f"{B}: more"], "gone": [f"{A}: gone"], "newly red": [f"{A}: one"], "newly skipped": [f"{A}: two"],
    }  # fmt: skip
    assert not any(compare_reports.differences(old, old).values())

    def call(*names):
        words = [sys.executable, "-I", "-B", ROOT / "config/scripts/compare_reports.py", *(tmp_path / one for one in names)]
        return subprocess.run(words, capture_output=True, text=True, timeout=60, check=False)

    done = call("old", "new")
    assert done.returncode == 0 and "a" * 40 in done.stdout and "b" * 40 in done.stdout and f"newly red: {A}: one" in done.stdout
    for other in ("app", "phone"):
        refused = call("old", other)
        assert refused.returncode == 2 and "not the same" in refused.stdout
