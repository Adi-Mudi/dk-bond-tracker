"""The test of a repair must be red on the code before it: tried in a small project of its own."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_red_first", ROOT / "config/scripts/check_red_first.py")
red = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(red)

CODE, TEST = "apps/engine.py", "tests/test_engine.py"
PLACES = {"code": CODE, "test": TEST, "me": red.ME}
LOOK = "import pathlib, runpy\nadd = runpy.run_path(str(pathlib.Path(__file__).parents[1] / 'apps/engine.py'))['add']\n"
GOOD = "def add(a, b):\n    return a + b\n"
OWN = [
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.com",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "commit.gpgsign=false",
]


@pytest.fixture
def project(tmp_path):
    def git(*args):
        return subprocess.run(
            ["git", *OWN, *args], cwd=tmp_path, capture_output=True, text=True, check=True
        ).stdout.strip()

    def commit(subject, **files):
        for name, text in files.items():
            path = tmp_path / PLACES[name]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", subject)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "feat")
    base = commit("chore: start", code="def add(a, b):\n    return a - b\n", me="x\n")
    return tmp_path, base, commit


def test_a_test_that_was_red_passes(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test=f"{LOOK}def test_add():\n    assert add(1, 2) == 3\n")
    assert red.problems(root, base, "python") == []


def test_a_test_that_was_green_before_is_refused(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test=f"{LOOK}def test_add():\n    assert add(1, 0) == 1\n")
    assert "green on the old code too" in red.problems(root, base, "python")[0]


def test_a_test_that_lacks_a_file_in_a_clean_copy_proves_nothing(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test="import missing_part\n\n\ndef test_add():\n    assert missing_part\n")
    assert "red on the repaired code too" in red.problems(root, base, "python")[0]


def test_a_test_that_a_later_commit_mended_counts(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test="def test_add():\n    assert False\n")
    commit("test: the test is right now", test=f"{LOOK}def test_add():\n    assert add(1, 2) == 3\n")
    assert red.problems(root, base, "python") == []
    commit("test: now it says nothing", test=f"{LOOK}def test_add():\n    assert add(1, 0) == 1\n")
    assert "green on the old code too" in red.problems(root, base, "python")[0]


WRONG = "def test_add():\n    assert False\n"
RIGHT = f"{LOOK}def test_add():\n    assert add(1, 2) == 3\n"


def test_a_mended_test_must_pass_on_the_repair_itself(project):
    """The repair repaired nothing; only the later code makes the mended test green."""
    root, base, commit = project
    commit("fix: add adds", code="def add(a, b):\n    return a * b\n", test=WRONG)
    commit("feat: add really adds", code=GOOD, test=RIGHT)
    assert "red on the repaired code too" in red.problems(root, base, "python")[0]


def test_another_test_in_the_same_file_does_not_save_a_useless_one(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test="def test_nothing():\n    assert False\n")
    commit("test: more", test=f"{RIGHT}\n\ndef test_nothing():\n    pass\n")
    assert "red on the repaired code too" in red.problems(root, base, "python")[0]


def test_a_right_test_beside_the_wrong_one_is_the_proof(project):
    """The repair brought two tests; the later commit mends the wrong one, and the right one showed the mistake already."""
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test=f"{RIGHT}\n\ndef test_zero():\n    assert add(0, 0) == 1\n")
    commit("test: zero", test=f"{RIGHT}\n\ndef test_zero():\n    assert add(0, 0) == 0\n")
    assert red.problems(root, base, "python") == []


def test_a_later_test_of_a_new_function_does_not_count_against_the_mended_one(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test=WRONG)
    more = f"{RIGHT}\n\ndef test_two():\n    assert (pathlib.Path(__file__).parents[1] / 'apps/two.py').exists()\n"
    PLACES["two"] = "apps/two.py"
    commit("feat: two", two="x = 2\n", test=more)
    assert red.problems(root, base, "python") == []


@pytest.mark.parametrize("nothing", ["test('nothing', () {});\n", ""])
def test_a_wrong_test_of_the_app_is_not_saved_later(project, monkeypatch, nothing):
    """Emptied or taken out, with a right test beside it: both ways stay red. A small stand-in runs the tests."""
    root, base, commit = project
    PLACES["app"], PLACES["dart"] = "apps/frontend/lib/a.dart", "apps/frontend/test/a_test.dart"
    call = ["bash", "-c", "! grep -q ALWAYS_RED test/a_test.dart && grep -q RIGHT lib/a.dart"]
    monkeypatch.setattr(red, "command", lambda *_: (call, "apps/frontend"))
    commit("chore: the app", app="old\n")
    commit("fix: add adds", app="RIGHT\n", dart="test('nothing', () { ALWAYS_RED });\n")
    commit("test: more", dart=f"{nothing}test('add', () {{ expect(add(1, 2), 3); }});\n")
    assert "red on the repaired code too" in red.problems(root, base, "app")[0]


def test_the_clean_copy_has_the_python_of_the_check(project):
    root, base, commit = project
    test = (
        f"{LOOK}import subprocess\n\n\ndef test_add():\n"
        "    python = pathlib.Path(__file__).parents[1] / '.venv/bin/python'\n"
        "    assert subprocess.run([python, '-c', 'import pytest']).returncode == 0\n"
        "    assert add(1, 2) == 3\n"
    )
    commit("fix: add adds", code=GOOD, test=test)
    assert red.problems(root, base, "python") == []


@pytest.fixture
def shelf(monkeypatch):
    """Stands in for the installation: each line "name value" of a lock file becomes a small package with that VALUE."""
    PLACES["lock"], made = red.LOCK, []

    def install(lock, folder):
        made.append(lock.read_text(encoding="utf-8"))
        place = red.modules(folder)
        place.mkdir(parents=True)
        for line in made[-1].splitlines():
            name, value = line.split()
            (place / f"{name}.py").write_text(f"VALUE = {value}\n", encoding="utf-8")
        python = folder / "bin/python"
        python.parent.mkdir()
        python.write_text(
            f'#!/bin/bash\nPYTHONPATH="$PYTHONPATH:{place}" exec {sys.executable} "$@"\n', encoding="utf-8"
        )
        python.chmod(0o755)

    monkeypatch.setattr(red, "install", install)
    return made


@pytest.mark.parametrize("part, good", [("old_part", True), ("never_there", False)])
def test_old_code_runs_with_the_packages_of_its_own_day(project, shelf, part, good):
    root, base, commit = project
    commit("chore: the list", lock="old_part 1\n")
    commit("fix: add adds", code=GOOD, test=f"import {part}\n{RIGHT}")
    commit("chore: the part leaves", lock="later 1\n")
    found = red.problems(root, base, "python")
    assert shelf == ["old_part 1\n"], "one time for one list, and never for the list of today"
    assert (found == []) is good, found


USES = "import {0}\n\n\ndef add(a, b):\n    return a {1} b\n"
ONLY_IMPORT = "import new_part\n\n\ndef test_add():\n    assert new_part\n"
IMPORT_INSIDE = "def test_add():\n    import new_part\n\n    assert new_part\n"
ASKS_ONLY = "import importlib.util\n\n\ndef test_add():\n    assert importlib.util.find_spec('new_part')\n"
IMPORT_TRIED = (
    "try:\n    import new_part\nexcept ImportError:\n    new_part = None\n\n\ndef test_add():\n    assert new_part\n"
)
START_ONLY = f"import new_part\n{LOOK}def test_add():\n    assert new_part and add(1, 0) == 1\n"
NEW_VALUE = "import old_part\n\n\ndef test_add():\n    assert old_part.VALUE == 2\n"


@pytest.mark.parametrize(
    "repair, good",
    [
        ({"lock": "old_part 1\nnew_part 1\n", "code": USES.format("old_part", "+"), "test": ONLY_IMPORT}, False),
        ({"lock": "old_part 1\nnew_part 1\n", "code": USES.format("old_part", "+"), "test": IMPORT_INSIDE}, False),
        ({"lock": "old_part 1\nnew_part 1\n", "code": USES.format("old_part", "+"), "test": ASKS_ONLY}, False),
        ({"lock": "old_part 1\nnew_part 1\n", "code": USES.format("old_part", "+"), "test": IMPORT_TRIED}, False),
        ({"lock": "new_part 1\n", "code": USES.format("new_part", "+"), "test": START_ONLY}, False),
        ({"lock": "new_part 1\n", "code": USES.format("new_part", "+"), "test": f"import new_part\n{RIGHT}"}, True),
        ({"lock": "old_part 2\n", "code": USES.format("old_part", "+"), "test": NEW_VALUE}, True),
    ],
    ids=[
        "only an import",
        "an import inside",
        "only asks for it",
        "an import that may fail",
        "one part for another",
        "a real mistake",
        "the raised part heals it",
    ],
)
def test_a_new_or_a_gone_package_alone_proves_nothing(project, shelf, repair, good):
    root, base, commit = project
    commit("chore: the list", lock="old_part 1\n", code=USES.format("old_part", "-"))
    commit("fix: add adds", **repair)
    commit("chore: later", lock="later 1\n")
    found = red.problems(root, base, "python")
    assert (found == []) is good, found
    assert good or "green on the old code too" in found[0]


NAMED = {
    "9c0882396": ["app"],
    "e4afbc27b": ["app"],
    "c663299ac": ["python", "app", "tracking"],
    "061579fc4": ["python"],
    "cbc062123": ["app"],
}


def test_the_list_of_named_repairs_never_grows():
    """The Developer named these five on 2026-12-31, and no other one: a new repair brings a test that shows its mistake."""
    rows = json.loads((ROOT / red.EXCUSED).read_text(encoding="utf-8"))["commits"]
    assert {row["commit"][:9]: row["checks"] for row in rows} == NAMED
    for row in rows:
        assert len(row["commit"]) == 40
        assert row["day"] == "2026-12-31"
        assert len(row["reason"]) > 40


def test_a_named_repair_passes_only_in_its_own_check(project):
    root, base, commit = project
    named = commit("fix: add adds", code=GOOD)
    PLACES["book"] = red.EXCUSED
    commit("docs: name it", book=json.dumps({"commits": [{"commit": named, "checks": ["app"]}]}))
    assert red.problems(root, base, "app") == []
    assert "brings the test" in red.problems(root, base, "python")[0]
    commit("fix: the next one", code=f"{GOOD}\n")
    assert len(red.problems(root, base, "app")) == 1


def test_a_repair_without_a_test_is_refused_for_every_kind(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD)
    for kind in red.TESTS:
        assert "brings the test" in red.problems(root, base, kind)[0]


def test_a_feature_and_a_repair_of_only_a_record_are_not_judged(project):
    root, base, commit = project
    commit("feat: add adds", code=GOOD)
    commit("fix: the test says it better", test="def test_x():\n    pass\n")
    assert red.problems(root, base, "python") == []


def test_a_commit_older_than_the_check_is_not_judged(project):
    root, base, _ = project
    (root / "a.txt").write_text("a", encoding="utf-8")
    assert list(red.fixes(root, f"{base}")) == []


def test_repairs_side_by_side_are_told_in_their_order_and_each_is_judged(project, capsys):
    root, base, commit = project
    commit("fix: one", code=GOOD, test=RIGHT)
    commit("fix: two", code=f"{GOOD}\n\nX = 1\n", test=f"{RIGHT}\n\ndef test_more():\n    assert add(1, 0) == 1\n")
    commit(
        "fix: three",
        code=f"{GOOD}\n\nX = 2\n",
        test=f"{RIGHT}\n\ndef test_x():\n    assert 'X = 2' in (pathlib.Path(__file__).parents[1] / {CODE!r}).read_text()\n",
    )
    found = red.problems(root, base, "python")
    assert red.AT_ONCE["python"] > 1
    assert len(found) == 1 and "fix: two: green on the old code too" in found[0]
    said = capsys.readouterr().out
    assert said.index("fix: one") < said.index("fix: three")


def test_the_project_folder_is_not_touched(project):
    root, base, commit = project
    commit("fix: add adds", code=GOOD, test=f"{LOOK}def test_add():\n    assert add(1, 2) == 3\n")
    red.problems(root, base, "python")
    assert (root / CODE).read_text(encoding="utf-8") == GOOD
    status = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True)
    assert status.stdout == ""


def test_both_kinds_run_on_every_pull_request():
    tracking = yaml.safe_load((ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8"))
    steps = tracking["jobs"]["tracking-check"]["steps"]
    assert any("check_red_first.py --kind python" in str(step.get("run")) for step in steps)
    code = yaml.safe_load((ROOT / ".github/workflows/code-checks.yml").read_text(encoding="utf-8"))
    assert any("check_red_first.py --kind app" in str(step.get("run")) for step in code["jobs"]["app-tests"]["steps"])
