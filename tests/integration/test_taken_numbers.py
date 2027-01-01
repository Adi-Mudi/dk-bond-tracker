"""A number that a release holds already is refused: tools/versioning/check_versions.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import check_versions
import record_version as rv


@pytest.mark.parametrize(("steps", "given", "good"), [
    (["1.0.1-dev.6", "1.0.2-dev.1", "1.0.2-dev.2"], ["1.0.1"], True),
    (["1.0.1-dev.6", "1.0.2-dev.1", "1.0.3-dev.1"], ["1.0.1", "1.0.2"], True),  # two releases in turn
    (["1.0.1-dev.6", "1.1.1-dev.1"], ["1.1.0"], True),  # another branch raised the minor number
    (["1.0.1-dev.6", "1.0.2-dev.3"], ["1.0.1", "1.0.2-dev.1"], True),  # feat holds the next number already
    (["1.0.1-dev.6", "1.0.2-dev.1"], [], False),  # not taken
    (["1.0.1-dev.6", "1.0.2-dev.1"], ["1.0.0"], False),
    (["0.1.0-dev.3", "0.9.0-dev.1"], ["0.1.0"], False),  # a wider jump: 0.2.0 is the next free one
    (["1.0.1-dev.6", "1.0.3-dev.1"], ["1.0.1"], False),
    (["1.0.1-dev.6", "1.0.2-dev.7"], ["1.0.1"], False),  # a new number begins with dev.1
    (["1.0.1-dev.6", "1.1.0-dev.1"], ["1.0.1"], False),  # another kind of raise
    (["1.0.2-dev.1", "1.0.1-dev.2"], ["1.0.1-dev.1"], False),  # a step back
])
def test_a_taken_number_moves_only_to_the_next_free_one(steps, given, good):
    versions, there = ([one + "+roles-named-again" for one in some] for some in (steps, given))
    assert (check_versions.check_history("docs/a.json", versions, there) == []) == good


@pytest.mark.parametrize(("version", "moves"), [
    ("1.0.1-dev.6+roles-named-again", "1.0.2-dev.1"), ("1.1.0-dev.2+roles-named-again", None), ("1.0.1+roles-named-again", None),
    ("1.0.0-dev.1+roles-named-again", "2.0.0-dev.1"),
])
def test_a_number_that_a_release_holds_is_refused(version, moves):
    """What the check names is the number that the release itself would take."""
    text = json.dumps({**rv.split(version), "x": 1})
    found = check_versions.taken_problem("docs/a.json", text, (1, 0, 1), None)
    assert (found == []) == (moves is None)
    assert moves is None or moves in found[0]
    assert check_versions.taken_problem("docs/a.json", text, None, None) == []


class Branches:
    """A small project: feat with its releases, and the branch late beside it. The check itself looks at them."""

    def __init__(self, folder):
        self.folder, self.tags, self.words = folder, [], 0
        self.git("init", "-qb", "feat")
        self.release("1.0.0")
        self.git("branch", "late")

    def git(self, *words):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *who, *words], cwd=self.folder, check=True, capture_output=True)

    def write(self, version, message="docs: one more change of the record", how=()):
        self.words += 1
        record = {"id": "a", **rv.split(f"{version}+roles-named-again"), "x": self.words}
        (self.folder / "a.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", *how, "-m", message)

    def release(self, version):
        """feat gets this version of the record, and a new line in the list of the versions."""
        self.tags.insert(0, f"## [0.1.{len(self.tags)}] - 2027-01-01 — 0.1.{len(self.tags)}+one-more-release\n")
        (self.folder / "CHANGELOG.md").write_text("# Changelog\n\n" + "\n".join(self.tags), encoding="utf-8")
        self.write(version, "chore(release): one more release")

    def on_feat(self, *steps):
        self.git("checkout", "-q", "feat")
        for version in steps:
            self.write(version) if "dev" in version else self.release(version)
        self.git("checkout", "-q", "late")

    def take_feat_in(self, version=None):
        """The clash of the record is solved with this version; without one the branch keeps its own."""
        self.git("merge", "-q", "--no-commit", "-s", "ours", "feat")
        self.git("checkout", "feat", "--", "CHANGELOG.md")
        self.git("commit", "-qm", "chore: take the newest feat in")
        if version:
            self.write(version, "chore: take the newest feat in", ["--amend"])

    def said(self):
        words = [sys.executable, "-B", str(ROOT / "tools/versioning/check_versions.py"), "--base", "feat"]
        done = subprocess.run(words, cwd=self.folder, capture_output=True, text=True, check=False)
        found = [line for line in done.stdout.splitlines() if "ERROR" in line or "::error::" in line]
        assert (done.returncode == 0) == (not found), done.stdout + done.stderr
        return found


@pytest.mark.parametrize("in_the_merge", [False, True])
def test_a_branch_moves_its_taken_number_and_goes_on(tmp_path, in_the_merge):
    """Planted: late and another branch both write 1.0.1; the other one is released first."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1")
    assert its.said() == []  # the release is not in this branch yet
    its.take_feat_in("1.0.2-dev.1" if in_the_merge else None)
    if not in_the_merge:
        assert "1.0.1 is taken" in its.said()[0]
        assert "1.0.2-dev.1" in its.said()[0]
        its.write("1.0.2-dev.1")
    for stage in (2, 3):
        its.write(f"1.0.2-dev.{stage}")
        assert its.said() == []
    for more in ("1.0.2", "1.0.3"):  # two and three releases in turn; an old right move stays right
        its.on_feat(more)
        assert its.said() == []
        its.take_feat_in()
        assert f"{more} is taken" in its.said()[0]
        its.write(f"{more[:-1]}{int(more[-1]) + 1}-dev.1")
        assert its.said() == []
    its.on_feat("1.1.0")
    assert its.said() == []


@pytest.mark.parametrize("in_the_merge", [False, True])
def test_a_jump_over_free_numbers_is_refused(tmp_path, in_the_merge):
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1")
    its.take_feat_in("1.0.9-dev.1" if in_the_merge else None)
    if not in_the_merge:
        its.write("1.0.9-dev.1")
    assert "raise it once" in its.said()[0]


@pytest.mark.parametrize("in_the_merge", [False, True])
@pytest.mark.parametrize("there", ["1.0.2", "1.1.0"])
def test_a_branch_goes_on_with_the_number_that_feat_holds_already(tmp_path, there, in_the_merge):
    """A third branch landed with a higher number that no release has yet (the auditor's first case)."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat("1.0.1", f"{there}-dev.1")
    its.take_feat_in(f"{there}-dev.2" if in_the_merge else None)
    if not in_the_merge:
        assert f"{there}-dev.2" in its.said()[0]
        its.write(f"{there}-dev.2")
    its.write(f"{there}-dev.3")
    assert its.said() == []
    its.on_feat(there)
    assert its.said() == []


@pytest.mark.parametrize("later", ["1.0.2", "1.1.0"])
def test_a_branch_that_began_with_a_taken_number_moves_it(tmp_path, later):
    """feat held a taken number when the branch began (the auditor's second case); a later release changes nothing."""
    its = Branches(tmp_path)
    its.on_feat("1.0.1", "1.0.1-dev.6")
    its.git("merge", "-q", "--ff-only", "feat")
    its.write("1.0.1-dev.7")
    assert "1.0.2-dev.1" in its.said()[0]
    its.write("1.0.2-dev.1")
    assert its.said() == []
    its.on_feat(later)
    assert its.said() == []


@pytest.mark.parametrize(("there", "free"), [("1.1.0", "1.2.0"), ("2.0.0", "3.0.0")])
def test_a_higher_kind_of_number_taken_in_a_merge_is_a_step_too(tmp_path, there, free):
    """Planted: the only commit with 1.1.0-dev.2 is the merge; then 1.1.0 is released (history 4002 of the auditor)."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    its.on_feat(f"{there}-dev.1")
    its.take_feat_in(f"{there}-dev.2")
    assert its.said() == []
    its.on_feat(there)
    its.take_feat_in()
    assert f"{free}-dev.1" in its.said()[0]
    its.write(f"{free}-dev.1")
    assert its.said() == []


def test_a_version_of_feat_taken_whole_is_no_step_of_the_branch(tmp_path):
    """The branch gave its own words up for those of feat; after the release it raises the number anew."""
    its = Branches(tmp_path)
    its.git("checkout", "-q", "late")
    its.write("1.0.1-dev.1")
    for there in ("1.1.0-dev.1", "1.1.0"):
        its.on_feat(there)
        its.git("merge", "-q", "--no-commit", "-s", "ours", "feat")
        its.git("checkout", "feat", "--", "CHANGELOG.md", "a.json")
        its.git("commit", "-qm", "chore: take the newest feat in")
        assert its.said() == []
    its.write("1.1.1-dev.1")
    assert its.said() == []
