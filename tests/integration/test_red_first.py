"""The test of a repair must be red on the code before it: tried in a small project of its own."""

import importlib.util
import subprocess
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
OWN = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]


@pytest.fixture
def project(tmp_path):
    def git(*args):
        return subprocess.run(["git", *OWN, *args], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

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
