"""The version robot goes through a pull request, and only its exact release passes the checks as one (kit: Adding a Feature Later 2.7)."""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("robot", ROOT / "tools/versioning/robot.py")
robot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(robot)


@pytest.fixture
def copy(tmp_path):
    """A small project with one version, then a merged change that raises a document."""

    def git(*command):
        return subprocess.run(
            ["git", *command], cwd=tmp_path, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(path, text, message):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", message)

    git("init", "-b", "feat")
    git("config", "user.name", "a test")
    git("config", "user.email", "test@example.invalid")
    shutil.copytree(
        ROOT / "tools/versioning", tmp_path / "tools/versioning", ignore=shutil.ignore_patterns("__pycache__")
    )
    for name in ("gen_docs", "config_audit"):
        write(f"tools/db-design/{name}.py", "", f"chore: add {name}")
    write("design/db/a.txt", "a", "chore: add a list")
    write("docs/a.json", json.dumps({"id": "a", "version": "1.0.0+first-form"}, indent=1), "docs: add a record")
    write(
        "CHANGELOG.md",
        "# Changelog\n\n## [1.0.0] - 2027-01-01 — 1.0.0+first-form\n",
        "chore(release): 1.0.0+first-form",
    )
    write(
        "docs/a.json",
        json.dumps({"id": "a", "version": "1.1.0-dev.2+second-form"}, indent=1),
        "feat: add the second form of the record",
    )
    git("branch", "base")
    return tmp_path, git, write


def release(folder, *words):
    return subprocess.run(
        [sys.executable, "-B", "tools/versioning/release.py", *words],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
    )


def made(folder):
    out = release(folder, "--apply", "--since-release", "--no-tag", "--notes-file", str(folder.parent / "notes.md"))
    assert out.returncode == 0, out.stderr


def test_the_release_of_the_program_is_known_as_one(copy):
    folder, git, _ = copy
    git("commit", "--allow-empty", "-m", "chore(release): begin")
    made(folder)
    assert git("log", "-1", "--format=%s") == "chore(release): 1.1.0+add-the-second-form"
    assert json.loads((folder / "docs/a.json").read_text(encoding="utf-8"))["version"] == "1.1.0+second-form"
    assert git("tag") == ""  # the tag comes after the merge
    assert release(folder, "--is-release", "base").returncode == 0
    assert git("status", "--porcelain") == ""


@pytest.mark.parametrize("path", ["docs/a.json", "CHANGELOG.md", "new.py", "tools/versioning/release.py"])
def test_one_changed_letter_makes_it_a_normal_change(copy, path):
    folder, _, write = copy
    made(folder)
    file = folder / path
    write(
        path,
        (file.read_text(encoding="utf-8") if file.is_file() else "") + "\n",
        "chore(release): 1.1.0+add-the-second-form",
    )
    assert release(folder, "--is-release", "base").returncode == 1


def test_a_change_with_the_title_of_a_release_is_none(copy):
    folder, _, write = copy
    write("docs/b.txt", "b", "chore(release): 1.1.0+add-the-second-form")
    assert release(folder, "--is-release", "base").returncode == 1
    assert release(folder, "--is-release", "HEAD").returncode == 1


def say(state="BLOCKED", waited=0, opened="OPEN", **checks):
    return robot.decide(
        {"state": opened, "mergeStateStatus": state}, [{"name": n, "bucket": b} for n, b in checks.items()], waited
    )


def test_the_robot_merges_only_when_github_lets_it():
    assert say("CLEAN", test="pass") == "merge"
    assert say(test="pending") == say() == say("UNKNOWN") == say(test="pass") == "wait"
    assert "red: test" in say(test="fail", code="pass")
    assert "red: test" in say("CLEAN", test="cancel")
    assert "moved on" in say("BEHIND", test="pass")
    assert "closed" in say(opened="CLOSED")
    assert "rules of the branch" in say(test="pass", waited=11)


def test_exactly_one_way_releases_and_the_old_one_is_the_default():
    jobs = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))["jobs"]
    ways = [jobs["release"]["if"], jobs["release-by-pull-request"]["if"]]
    assert ways == ["vars.RELEASE_BY_PULL_REQUEST != 'true'", "vars.RELEASE_BY_PULL_REQUEST == 'true'"]
    assert all(
        jobs[name]["needs"] == "look" and jobs[name]["environment"] == "version-robot"
        for name in ("release", "release-by-pull-request")
    )
    assert "release-by-pull-request" in jobs["reminder"]["needs"]


def test_the_check_of_the_records_is_ready_to_be_asked_for():
    """An asked check that does not run blocks every merge for ever: no filter of files or branches, one job of that name."""
    book = yaml.safe_load((ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8"))
    assert set(book[True]["pull_request"]) == {"types"}
    assert "if" not in book["jobs"]["tracking-check"]
    text = (ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8")
    assert re.search(r"PROMOTION: .*head.repo.full_name == github.repository", text)
