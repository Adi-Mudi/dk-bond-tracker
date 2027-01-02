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
