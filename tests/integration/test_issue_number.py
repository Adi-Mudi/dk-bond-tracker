"""Everything has its issue number (#773): commit, branch, work tree, push. Each rule with a planted mistake, and each
thing that must go on working. Real git with the real hooks, in an invented project with invented answers of GitHub."""

import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PARTS = ("tools/git-hooks", "tools/versioning", "tools/records")
FILES = ("config/scripts/issue_number.py", "config/scripts/check_change.py", "docs/planning/traceability-matrix.json")
BEFORE, AFTER = "2026-12-20T12:00:00+05:30", "2027-01-05T12:00:00+05:30"  # the rule began after 2027-01-02
GH = """#!/bin/sh
echo "$2" >> "$ANSWERS/tried"
[ ! -e "$ANSWERS/offline" ] || { echo "error connecting to api.github.com token-abc" >&2; exit 1; }
echo "$2" >> "$ANSWERS/asked"
file="$ANSWERS/${2##*/}.json"
[ -e "$file" ] || { echo "gh: Not Found (HTTP 404)" >&2; exit 1; }
cat "$file"
"""
FORM = {
    "Kind": "Settings",
    "Class": "Preventive",
    "Size": "M",
    "Way": "Normal",
    "What and why": "A lock.",
    "What it touches": "tools/git-hooks/",
    "Locked records to reopen": "none",
    "Row of the traceability matrix": "none, because it is a tool",
    "Tests, cost and days": "new tests, 1 day",
    "Released versions it affects": "none",
    "Users are told": "No, because nothing changes for them",
    "Risks, security and privacy": "none",
    "Request in the Developer's own words": "Everything should have the issue number now",
    "What is there today": "A missing number is found very late today",
    "What will be different": "A missing number is refused at once here",
    "Why the Developer wants it": "They want to follow each change to its issue",
    "What was agreed and what was not": "The hooks are agreed, the merge is not",
    "Date of the approval": "2026-12-20 10:00",
}


class Project:
    def __init__(self, folder):
        """Made once; each test gets its own copy (at)."""
        self.env = {}
        self.at(folder)
        for part in PARTS:
            shutil.copytree(ROOT / part, self.top / part, ignore=shutil.ignore_patterns("__pycache__", "check_locks.py"))
        for name in FILES:
            (self.top / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, self.top / name)
        for record in self.top.rglob("*.json"):  # an open stage of our own branch is no part of the invented project
            text = record.read_text(encoding="utf-8")
            record.write_text(re.sub(r'^ *"versionStage": "dev\.\d+",\n', "", text, flags=re.M), encoding="utf-8")
        self.answers.mkdir()
        (folder / "bin").mkdir()
        (folder / "bin/gh").write_text(GH, encoding="utf-8")
        (folder / "bin/gh").chmod(0o755)
        self.on(BEFORE)
        self.git("init", "-q", "--bare", "-b", "feat", "../server.git")
        self.git("init", "-q", "-b", "feat")
        (self.top / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-12-01 — 1.0.0+first-version-made\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "docs: start without a number")
        self.git("remote", "add", "origin", "../server.git")
        self.git("branch", "old-work")
        self.git("branch", "only-here")
        self.git("branch", "only-there")
        self.git("push", "-q", "origin", "feat", "old-work", "only-there")
        self.git("branch", "-D", "only-there")
        self.git("config", "core.hooksPath", "tools/git-hooks")
        self.issue(773)
        self.on(AFTER)

    def at(self, folder):
        self.folder, self.top, self.answers = folder, folder / "project", folder / "answers"
        # nothing of this computer's own git settings, and nothing a running hook hands over
        days = {k: v for k, v in self.env.items() if k.endswith("_DATE")}
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_"))}
        self.env |= days | {"HOME": str(folder), "GIT_CONFIG_NOSYSTEM": "1", "ANSWERS": str(self.answers), "GIT_EDITOR": "true"}
        self.env["PATH"] = f"{folder / 'bin'}:{self.env['PATH']}"
        for who in ("AUTHOR", "COMMITTER"):
            self.env |= {f"GIT_{who}_NAME": "t", f"GIT_{who}_EMAIL": "t@example.invalid"}
        return self

    def on(self, day):
        self.env |= {"GIT_AUTHOR_DATE": day, "GIT_COMMITTER_DATE": day}

    def issue(self, number, state="open", form=FORM, **more):
        text = "\n\n".join(f"### {k}\n\n{v}" for k, v in form.items())
        one = {"number": number, "state": state, "body": text, "created_at": "2026-12-20T00:00:00Z", **more}
        (self.answers / f"{number}.json").write_text(json.dumps(one), encoding="utf-8")

    def run(self, *args, where=None, given=None):
        out = subprocess.run(args, cwd=where or self.top, env=self.env, capture_output=True, text=True, input=given, check=False)
        return out.returncode, out.stdout + out.stderr

    def git(self, *args, where=None):
        """It must work."""
        code, out = self.run("git", *args, where=where)
        assert code == 0, f"git {' '.join(args)}: {out}"
        return out.strip()

    def refused(self, *args, word, where=None):
        code, out = self.run("git", *args, where=where)
        assert code != 0, f"git {' '.join(args)} went through"
        assert word in out, out
        assert "Traceback" not in out, out
        return out

    def commit(self, text="docs: a change (#773)", file="a.txt", where=None):
        (Path(where or self.top) / file).write_text(text, encoding="utf-8")
        self.git("add", file, where=where)
        self.git("commit", "-qm", text, where=where)

    def unchecked(self, text, file="a.txt"):
        """A commit that no hook saw, as one from a computer without the hooks."""
        (self.top / file).write_text(text, encoding="utf-8")
        self.git("add", file)
        self.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", text)

    def branches(self):
        return self.git("for-each-ref", "--format=%(refname:short)", "refs/heads").split()


@pytest.fixture(scope="module")
def first(tmp_path_factory):
    return Project(tmp_path_factory.mktemp("first"))


@pytest.fixture
def project(first, tmp_path):
    shutil.copytree(first.folder, tmp_path / "own", symlinks=True)
    return copy.copy(first).at(tmp_path / "own")


NO_ISSUE = "names no issue"
NO_NUMBER = "no issue number in its name"


# 1. the commit


def test_a_commit_without_a_number_is_refused(project):
    for text in ("docs: a change", "docs: a change 773", "docs: a change\n\nsee x#773 and #0 and #aa773", "docs: colour #112233"):
        project.refused("commit", "--allow-empty", "-m", text, word=NO_ISSUE)
    assert project.git("rev-list", "--count", "HEAD") == "1"


def test_a_commit_with_a_number_passes_without_internet(project):
    (project.answers / "offline").touch()
    for text in ("docs: a change (#773)", "docs: a change\n\nCloses #773.", "docs: #770 and #771 together"):
        project.git("commit", "-q", "--allow-empty", "-m", text)
    assert not (project.answers / "tried").exists()


@pytest.mark.parametrize("mark", ["#", ";"])
def test_a_number_in_a_comment_of_git_does_not_count(project, mark):
    project.git("config", "core.commentChar", mark)
    text = project.folder / "text"
    text.write_text(f"docs: a change\n\n{mark} on branch #773\n", encoding="utf-8")
    project.refused("commit", "--allow-empty", "-F", str(text), word=NO_ISSUE)
    cut = f"{mark} ------------------------ >8 ------------------------"
    text.write_text(f"docs: a change\n\n{cut}\ndiff --git a/a b/a\n+see #773\n", encoding="utf-8")
    project.refused("commit", "--allow-empty", "-F", str(text), word=NO_ISSUE)


def test_a_real_merge_needs_no_number_but_its_title_alone_is_no_merge(project):
    project.refused("commit", "--allow-empty", "-m", "Merge branch 'x' into y", word=NO_ISSUE)
    project.git("switch", "-qc", "773-one")
    project.commit()
    project.git("switch", "-q", "old-work")
    project.commit(file="b.txt")
    project.git("merge", "-q", "--no-ff", "-m", "Merge branch '773-one'", "773-one")
    assert len(project.git("log", "-1", "--format=%P").split()) == 2
    project.refused("commit", "--allow-empty", "-m", "Merge branch 'x' into y", word=NO_ISSUE)


def test_a_merge_with_a_conflict_is_finished_in_a_work_tree_too(project):
    tree = project.folder / "773-tree"
    project.git("switch", "-qc", "773-one")
    project.commit("docs: one (#773)")
    project.git("worktree", "add", "-q", "-b", "773-two", str(tree), "feat")
    project.commit("docs: two (#773)", where=tree)
    assert project.run("git", "merge", "773-one", where=tree)[0] == 1
    (tree / "a.txt").write_text("both", encoding="utf-8")
    project.git("add", "a.txt", where=tree)
    project.git("commit", "-q", "--no-edit", where=tree)


def test_a_squashed_merge_is_no_merge(project):
    project.git("switch", "-qc", "773-one")
    project.commit()
    project.git("switch", "-q", "feat")
    project.git("merge", "-q", "--squash", "773-one")
    project.refused("commit", "-m", "Merge branch '773-one'", word=NO_ISSUE)


def test_the_release_of_the_version_program_is_proved(project):
    project.commit("feat: add the yearly list (#773)")
    # its own commit goes through the hooks
    code, out = project.run("python3", "-B", "tools/versioning/release.py", "--apply", "--since-release", "--no-tag")
    assert code == 0, out
    title = project.git("log", "-1", "--format=%s")
    assert title.startswith("chore(release): 1.1.0+") and "#" not in title
    line = f"HEAD {project.git('rev-parse', 'HEAD')} refs/heads/773-release {'0' * 40}\n"
    code, out = project.run("python3", "-B", "config/scripts/issue_number.py", "push", "origin", given=line)
    assert code == 0, out
    (project.top / "b.txt").write_text("x", encoding="utf-8")
    project.git("add", "b.txt")
    project.refused("commit", "-m", "chore(release): 1.2.0+planted-by-somebody", word=NO_ISSUE)
    project.refused("commit", "-m", "chore(release): begin", word=NO_ISSUE)
    project.git("reset", "-q")
    project.git("commit", "-q", "--allow-empty", "-m", "chore(release): begin")  # the empty first commit of the robot


def test_a_false_release_is_refused_at_the_push(project):
    project.git("switch", "-qc", "773-one")
    project.unchecked("chore(release): 1.2.0+planted-by-somebody")
    project.refused("push", "-q", "origin", "773-one", word=NO_ISSUE)


def test_amend_needs_the_number_too(project):
    project.git("switch", "-qc", "773-one")
    project.commit()
    project.git("commit", "-q", "--amend", "--no-edit")
    project.refused("commit", "--amend", "-m", "docs: another text", word=NO_ISSUE)


# 2. the push


def test_a_good_push_passes_and_each_issue_is_asked_once(project):
    project.git("switch", "-qc", "773-one")
    project.commit()
    project.commit("docs: more (#773)")
    project.git("push", "-q", "origin", "773-one")
    asked = (project.answers / "asked").read_text(encoding="utf-8").split()
    assert len(asked) == 1 and asked[0].endswith("/issues/773")


WRONG = [
    ("does not exist", None),
    ("is closed", {"state": "closed"}),
    ("is a pull request", {"pull_request": {"url": "x"}}),
    ("has no change form", {"form": {}}),
    ("without it the change is not approved", {"form": FORM | {"Date of the approval": "not yet"}}),
    ("not only yes", {"form": FORM | {"Why the Developer wants it": "yes"}}),
]


@pytest.mark.parametrize(("word", "what"), WRONG)
def test_a_push_with_a_wrong_issue_is_refused(project, word, what):
    if what is not None:
        project.issue(774, **what)
    project.git("switch", "-qc", "773-one")
    project.commit("docs: a change (#774)")
    project.refused("push", "-q", "origin", "773-one", word=word)
    assert "773-one" not in project.git("ls-remote", "origin")


def test_one_good_issue_in_a_text_is_enough(project):
    project.issue(700, state="closed")
    project.issue(701, pull_request={"url": "x"})
    project.git("switch", "-qc", "773-one")
    project.commit("docs: repair what #700 left open, see pull request #701 (#773)")
    project.git("push", "-q", "origin", "773-one")


def test_a_number_that_does_not_exist_is_refused_also_as_a_mention(project):
    project.git("switch", "-qc", "773-one")
    project.commit("docs: as in #9999 (#773)")
    project.refused("push", "-q", "origin", "773-one", word="#9999 does not exist")


def test_every_new_commit_counts_not_only_the_last(project):
    project.git("switch", "-qc", "773-one")
    project.unchecked("docs: no number")
    bad = project.git("rev-parse", "--short=9", "HEAD")
    project.commit()
    assert bad in project.refused("push", "-q", "origin", "773-one", word=NO_ISSUE)


def test_what_github_has_already_is_not_asked_again(project):
    """Old commits without a number, and those that came in from feat or from another pushed branch."""
    project.git("switch", "-q", "old-work")
    project.unchecked("docs: old and pushed")
    project.git("-c", "core.hooksPath=/dev/null", "push", "-q", "origin", "old-work")
    project.git("switch", "-q", "feat")
    project.unchecked("docs: in feat", "b.txt")
    project.git("-c", "core.hooksPath=/dev/null", "push", "-q", "origin", "feat")
    project.git("switch", "-qc", "773-one", "old-work")
    project.git("merge", "-q", "--no-edit", "origin/feat")
    project.commit(file="c.txt")
    project.git("push", "-q", "../server.git", "773-one")  # by its address, as gh does it
    project.git("push", "-q", "origin", "773-one")


def test_only_two_parents_make_a_merge_at_the_push(project):
    project.git("switch", "-qc", "773-one")
    project.unchecked("Merge branch 'x' into y")
    project.refused("push", "-q", "origin", "773-one", word=NO_ISSUE)


def test_revert_and_cherry_pick_are_caught_at_the_push(project):
    project.issue(700, state="closed")
    project.git("switch", "-qc", "773-one")
    project.unchecked("docs: old one (#700)")
    project.git("-c", "core.hooksPath=/dev/null", "push", "-q", "origin", "773-one")
    project.git("revert", "--no-edit", "HEAD")  # git names the old issue in the title
    project.refused("push", "-q", "origin", "773-one", word="is closed")
    project.git("commit", "-q", "--amend", "-m", 'Revert "docs: old one (#700)"', "-m", "It was wrong (#773)")
    project.git("push", "-q", "origin", "773-one")
    project.git("cherry-pick", "HEAD~1")
    project.refused("push", "-q", "origin", "773-one", word="is closed")


def test_without_an_answer_of_github_the_push_goes_on_and_says_so(project):
    (project.answers / "offline").touch()
    project.git("switch", "-qc", "773-one")
    project.commit()
    project.commit("docs: more (#774)")
    out = project.git("push", "-q", "origin", "773-one")
    assert out.count("could not be checked") == 1
    assert len((project.answers / "tried").read_text(encoding="utf-8").split()) == 1  # nobody waits again and again
    assert "#773" in out and "token" not in out
    project.unchecked("docs: no number", "b.txt")  # what needs no internet is still checked
    project.refused("push", "-q", "origin", "773-one", word=NO_ISSUE)


def test_without_gh_the_push_goes_on_and_says_so(project):
    project.git("switch", "-qc", "773-one")
    project.commit()
    (project.folder / "bin/gh").unlink()
    bare = project.folder / "few"
    bare.mkdir()
    for name in ("git", "python3", "bash", "sh", "cat", "grep", "dirname", "env", "sed", "tail"):
        (bare / name).symlink_to(shutil.which(name))
    project.env["PATH"] = str(bare)
    assert "could not be checked" in project.git("push", "-q", "origin", "773-one")


def test_words_of_a_commit_are_never_run(project):
    project.git("switch", "-qc", "773-one")
    project.commit("docs: $(touch planted) `touch planted` ; touch planted (#773)")
    project.git("push", "-q", "origin", "773-one")
    assert not (project.top / "planted").exists()


# 4. branches and work trees

FEATURE = "feat"  # apart from its number, because the matrix reads each written feature number as a test of that feature
WITHOUT = ["work", f"{FEATURE}-033-connect", f"{FEATURE}-240-designs", "comparison-form-2", "a_773", "773x", "773.1-x", "0773-x", "release-1.773.0", "version-robot-x", "dependabot", "feat2"]
WITH = ["773-issue-number-lock", "537-fetch-type", "fix/537-type", "issue-537", "773-x/rest", "fix-issue-537-type", "773", "version-robot-123-1", "dependabot/pip/apps/backend/x-1.2.3"]


def test_a_new_branch_without_a_number_is_refused(project):
    before = project.branches()
    for name in WITHOUT:
        project.refused("branch", name, word=NO_NUMBER)
    assert project.branches() == before


def test_every_way_to_make_a_branch(project):
    tree = project.folder / "773-tree"
    for args in (["switch", "-c", "work"], ["checkout", "-b", "work"], ["worktree", "add", "-b", "work", str(tree)],
                 ["worktree", "add", str(project.folder / "work")], ["update-ref", "refs/heads/work", "HEAD"], ["stash", "branch", "work"]):
        if args[0] == "stash":
            (project.top / "CHANGELOG.md").write_text("x", encoding="utf-8")
            project.git("stash", "-q")
        project.refused(*args, word=NO_NUMBER)
    assert "work" not in project.branches()
    assert not tree.exists()
    assert not (project.folder / "work").exists()
    (project.top / "tools/git-hooks/pre-commit").unlink()  # it stops such a commit already, for another reason
    project.git("checkout", "-q", "--orphan", "alone")  # git makes the branch with its first commit
    project.refused("commit", "--allow-empty", "-m", "docs: x (#773)", word=NO_NUMBER)


def test_a_new_branch_with_a_number_or_a_free_name_passes(project):
    for name in WITH:
        project.git("branch", name)
    assert set(WITH) <= set(project.branches())


def test_feat_dev_and_main_are_free(project):
    for name in ("dev", "main"):
        project.git("branch", name)
    project.git("fetch", "-q", "origin", "feat:refs/heads/dev")


def test_a_new_name_at_the_push(project):
    project.refused("push", "-q", "origin", "feat:refs/heads/work", word=NO_NUMBER)
    project.git("branch", "773-one")
    project.git("branch", "-m", "773-one", "work")  # git does not show a rename to the hook
    project.refused("push", "-q", "origin", "work", word=NO_NUMBER)


def test_the_number_in_a_new_name_is_an_open_issue(project):
    project.issue(774, state="closed")
    project.git("branch", "774-one")
    project.refused("push", "-q", "origin", "774-one", word="is closed")
    project.issue(537, form={})  # open, but from the time before the form: making the branch is allowed, its push waits for the form
    project.git("branch", "537-two")
    project.refused("push", "-q", "origin", "537-two", word="has no change form")
    project.git("branch", "773-three")
    project.git("push", "-q", "origin", "773-three")


def test_a_branch_of_before_keeps_its_name_at_its_first_push(project):
    project.git("switch", "-q", "only-here")
    project.commit()
    project.git("push", "-q", "origin", "only-here")
    project.git("branch", "-m", "old-work", "young")  # an old branch with a new name is a new name
    project.refused("push", "-q", "origin", "young", word=NO_NUMBER)


def test_old_branches_and_work_trees_go_on(project):
    project.git("switch", "-q", "old-work")
    project.commit()
    project.git("push", "-q", "origin", "old-work")
    tree = project.folder / "old-tree"
    project.git("switch", "-q", "feat")
    project.git("worktree", "add", "-q", str(tree), "old-work")
    project.commit("docs: in the tree (#773)", "b.txt", tree)
    project.git("push", "-q", "origin", "old-work", where=tree)


def test_a_branch_of_github_is_taken_without_a_number(project):
    project.git("checkout", "-q", "only-there")
    project.git("switch", "-q", "feat")
    project.git("branch", "-D", "only-there")
    project.git("update-ref", "-d", "refs/remotes/origin/only-there")
    project.git("fetch", "-q", "origin", "only-there:only-there")
    assert "only-there" in project.branches()


def test_a_branch_that_comes_on_the_same_line_as_its_remote_one(project):
    """git fetch can write both in one step; then only the lines of this step show that GitHub has the branch."""
    new = project.git("rev-parse", "HEAD")
    lines = "".join(f"{'0' * 40} {new} {ref}/fresh\n" for ref in ("refs/heads", "refs/remotes/origin"))
    for given, want in ((lines, 0), (lines.splitlines()[0], 3)):
        assert project.run("python3", "-B", "config/scripts/issue_number.py", "refs", given=given)[0] == want


def test_daily_git_goes_on(project):
    """fetch, pull, rebase, stash, detached HEAD, reset, delete, pack-refs, gc; with branches of before, without a number."""
    project.git("fetch", "-q", "--all", "--prune")
    project.git("switch", "-q", "old-work")
    project.git("branch", "--set-upstream-to=origin/feat")
    project.git("pull", "-q", "--no-rebase")
    project.commit()
    project.commit("docs: more (#773)", "b.txt")
    project.git("rebase", "-q", "--force-rebase", "HEAD~2")
    project.git("pull", "-q", "--rebase")
    (project.top / "a.txt").write_text("other", encoding="utf-8")
    project.git("stash", "-q")
    project.git("stash", "pop", "-q")
    project.git("checkout", "-q", "--", "a.txt")
    project.git("checkout", "-q", "--detach", "HEAD~1")
    project.commit("docs: detached (#773)", "c.txt")
    project.git("switch", "-q", "old-work")
    project.git("reset", "-q", "--hard", "HEAD~1")
    project.git("branch", "-f", "only-here", "old-work")
    project.git("pack-refs", "--all")
    project.git("gc", "-q")
    project.git("branch", "-f", "only-here", "feat")
    project.git("branch", "-D", "only-here")
    assert set(project.branches()) == {"feat", "old-work"}


def test_a_push_that_deletes_asks_for_no_number(project):
    project.git("push", "-q", "origin", "--delete", "only-there")


# the hook itself is broken


def test_a_broken_hook_says_so(project):
    (project.top / "config/scripts/issue_number.py").unlink()
    code, out = project.run("git", "branch", "work")
    assert code == 0
    assert out.count("could not be checked") == 1
    out = project.refused("commit", "--allow-empty", "-m", "docs: a change (#773)", word="the check of the issue number did not run")
    assert "nothing was committed" in out


# one folder of hooks for every branch and every work tree of a computer (#799); it is named by its whole path

NOT_HERE = "not checked, because this branch does not have"


class Computer(Project):
    def __init__(self, folder):
        super().__init__(folder)
        self.on(BEFORE)
        self.git("switch", "-q", "old-work")
        self.git("rm", "-rq", "tools", "config", "docs")  # a branch from before all checks
        self.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "docs: a branch without any check")
        self.git("push", "-q", "origin", "old-work")
        self.git("switch", "-q", "feat")
        self.on(AFTER)

    def spread(self):
        """Work trees hold whole paths, so each test makes its own."""
        self.places = {"new": self.top}
        self.git("worktree", "add", "-q", "--detach", "../lock", "feat")
        self.git("worktree", "add", "-q", "../old", "old-work")
        self.git("worktree", "add", "-q", "--detach", "../loose", "feat")
        self.git("switch", "-qc", "773-new")
        self.places |= {name: self.folder / name for name in ("old", "loose")}
        self.path = str(self.folder / "lock/tools/git-hooks")
        self.ask("lock-on", "../lock")
        return self

    def ask(self, *words, where=None, want=0):
        code, out = self.run("python3", "-B", str(self.top / "config/scripts/issue_number.py"), *words, where=where)
        assert code == want, out
        assert "Traceback" not in out
        return out

    def counts(self, where=None):
        """The path that git really takes."""
        return self.git("config", "core.hooksPath", where=where)


@pytest.fixture(scope="module")
def first_computer(tmp_path_factory):
    return Computer(tmp_path_factory.mktemp("first"))


@pytest.fixture
def computer(first_computer, tmp_path):
    shutil.copytree(first_computer.folder, tmp_path / "own", symlinks=True)
    return copy.copy(first_computer).at(tmp_path / "own").spread()


def test_every_place_refuses_a_commit_and_a_branch_without_a_number(computer):
    assert not (computer.places["old"] / "tools").exists()
    for name, place in computer.places.items():
        computer.refused("commit", "--allow-empty", "-m", "docs: a change", word=NO_ISSUE, where=place)
        computer.refused("branch", f"work-{name}", word=NO_NUMBER, where=place)
        computer.commit(where=place)  # the right one goes through


def test_every_place_refuses_a_push_with_a_closed_issue(computer):
    computer.issue(774, state="closed")
    for name, place in computer.places.items():
        computer.commit("docs: a change (#774)", where=place)
        computer.refused("push", "-q", "origin", f"HEAD:refs/heads/773-{name}", word="is closed", where=place)


def test_a_good_push_from_every_place(computer):
    for name, place in computer.places.items():
        computer.commit(where=place)
        computer.git("push", "-q", "origin", f"HEAD:refs/heads/773-{name}", where=place)


def test_an_old_branch_goes_on_and_one_sentence_names_what_was_not_checked(computer):
    old = computer.places["old"]
    (old / "a.txt").write_text("x", encoding="utf-8")
    computer.git("add", "a.txt", where=old)
    out = computer.git("commit", "-m", "docs: a change (#773)", where=old)
    for hook, check in (("pre-commit", "tools/versioning/check_versions.py"), ("commit-msg", "tools/versioning/release.py")):
        (line,) = [one for one in out.splitlines() if one.startswith(f"{hook}: {NOT_HERE}")]
        assert check in line
    assert "can't open file" not in out
    out = computer.git("push", "origin", "HEAD:refs/heads/773-old", where=old)
    assert f"pre-push: {NOT_HERE}" in out


def test_a_check_that_is_too_old_for_the_question_stops_nothing(computer):
    """db-claude has check_versions.py without --staged."""
    old = computer.places["old"]
    (old / "tools/versioning").mkdir(parents=True)
    (old / "tools/versioning/check_versions.py").write_text(
        "import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--base')\nap.parse_args()\n", encoding="utf-8"
    )
    computer.git("add", "tools", where=old)
    assert f"pre-commit: {NOT_HERE}" in computer.git("commit", "-m", "docs: a change (#773)", where=old)


def test_a_check_that_was_taken_away_still_stops(computer):
    """Only a branch that never had it is free."""
    for name, hook in (("release.py", ["commit-msg", "text"]), ("check_versions.py", ["pre-commit"])):
        (computer.top / "text").write_text("docs: a change (#773)", encoding="utf-8")
        started = [str(computer.folder / "lock/tools/git-hooks" / hook[0]), *hook[1:]]
        assert computer.run(*started)[0] == 0
        (computer.top / "tools/versioning" / name).unlink()
        code, out = computer.run(*started)
        assert code == 1
        assert "nothing was committed" in out
        computer.git("checkout", "-q", "--", f"tools/versioning/{name}")


def test_the_checks_of_the_branch_still_stop(computer):
    computer.refused("commit", "--allow-empty", "-m", "a title without its kind (#773)", word="Conventional Commit")


def test_fetch_merge_and_rebase_go_on_everywhere(computer):
    for name, place in computer.places.items():
        computer.git("fetch", "-q", "origin", where=place)
        computer.commit(f"docs: {name} (#773)", f"{name}.txt", place)
        computer.commit(f"docs: {name} again (#773)", f"{name}2.txt", place)
        computer.git("rebase", "-q", "--force-rebase", "HEAD~2", where=place)
    computer.git("merge", "-q", "--no-ff", "--no-edit", "773-new", where=computer.places["loose"])
    computer.git("merge", "-q", "--no-ff", "--no-edit", "773-new", where=computer.places["old"])


def test_a_refusal_says_the_next_step_in_one_line(computer):
    computer.issue(774, state="closed")
    old = computer.places["old"]
    outs = [
        computer.refused("commit", "--allow-empty", "-m", "docs: a change", word=NO_ISSUE, where=old),
        computer.refused("branch", "work", word=NO_NUMBER, where=old),
    ]
    computer.commit("docs: a change (#774)", where=old)
    outs.append(computer.refused("push", "-q", "origin", "HEAD:refs/heads/773-x", word="is closed", where=old))
    for out in outs:
        (line,) = [one for one in out.splitlines() if "gh issue create" in one]
        assert "check_change.py --form" in line
        assert "the Developer approves it" in line
        program = line.split("python3 ")[1].split(" --form")[0].strip("'")
        assert computer.run("python3", "-B", program, "--form", where=old)[0] == 0  # it works from every place


OLD_SETUP = ("git", "config", "core.hooksPath", "tools/git-hooks")  # line 14 of setup.sh in every branch from before #799


def test_an_old_make_setup_does_not_switch_the_lock_off(computer):
    for place in computer.places.values():
        assert computer.run(*OLD_SETUP, where=place)[0] == 0
        for where in computer.places.values():
            assert computer.counts(where) == computer.path
            computer.refused("commit", "--allow-empty", "-m", "docs: a change", word=NO_ISSUE, where=where)
        computer.ask("lock", where=place)


def test_an_old_make_setup_changes_nothing_when_git_had_no_path_before(computer):
    """Then git writes a new line, and it must not come behind ours, also when somebody had an include of their own."""
    computer.ask("lock-off")
    computer.git("config", "--local", "--unset", "core.hooksPath")
    config = computer.top / ".git/config"
    config.write_text("[include]\n\tpath = own.config\n" + config.read_text(encoding="utf-8"), encoding="utf-8")
    computer.ask("lock-on", "../lock")
    computer.run(*OLD_SETUP)
    assert computer.counts() == computer.path
    assert computer.git("config", "--local", "--get-all", "include.path").split() == ["own.config", "hooks-lock.config"]


def test_lock_on_and_lock_off_leave_every_other_line(computer):
    config = computer.top / ".git/config"
    computer.ask("lock-off")
    assert computer.counts() == "tools/git-hooks"
    config.write_text(config.read_text(encoding="utf-8") + "# a note\n[alias]\n\tx = status   ; why\n[core]\n", encoding="utf-8")
    config.chmod(0o600)
    before = config.read_text(encoding="utf-8")
    computer.ask("lock-on", "../lock")
    on = config.read_text(encoding="utf-8")
    assert on == before + "[include]\n\tpath = hooks-lock.config\n"
    computer.ask("lock-on", "../lock", where=computer.top)  # again, and from another place
    computer.ask("lock-on", str(computer.folder / "lock"), where=computer.places["loose"])
    assert config.read_text(encoding="utf-8") == on
    assert config.stat().st_mode & 0o777 == 0o600
    assert computer.path in computer.ask("lock-on", "../lock")
    assert "tools/git-hooks" in computer.ask("lock-off", where=computer.places["old"])
    assert config.read_text(encoding="utf-8") == before
    assert not (computer.top / ".git/hooks-lock.config").exists()
    assert "no fixed folder" in computer.ask("lock-off")


def test_lock_on_wins_again_after_somebody_wrote_behind_it(computer):
    config = computer.top / ".git/config"
    config.write_text(config.read_text(encoding="utf-8") + "[core]\n\thooksPath = tools/git-hooks\n", encoding="utf-8")
    assert computer.counts() == "tools/git-hooks"
    computer.ask("lock-on", "../lock")
    assert computer.counts() == computer.path
    assert config.read_text(encoding="utf-8").count("hooks-lock.config") == 1


def test_lock_on_waits_for_no_other_git_and_breaks_nothing(computer):
    computer.ask("lock-off")
    config, busy = computer.top / ".git/config", computer.top / ".git/config.lock"
    before = config.read_text(encoding="utf-8")
    busy.write_text("another git", encoding="utf-8")
    computer.ask("lock-on", "../lock", want=1)
    assert busy.read_text(encoding="utf-8") == "another git"
    assert config.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("name", ["tools/git-hooks/commit-msg", "tools/git-hooks/pre-commit", "tools/git-hooks/pre-push",
                                  "tools/git-hooks/reference-transaction", "config/scripts/issue_number.py"])  # fmt: skip
def test_a_folder_that_is_not_complete_is_refused(computer, name):
    computer.ask("lock-off")
    (computer.folder / "lock" / name).unlink()
    before = (computer.top / ".git/config").read_text(encoding="utf-8")
    assert Path(name).name in computer.ask("lock-on", "../lock", want=3)
    assert (computer.top / ".git/config").read_text(encoding="utf-8") == before
    assert not (computer.top / ".git/hooks-lock.config").exists()


def test_lock_on_needs_a_folder_that_is_there(computer):
    assert "nowhere" in computer.ask("lock-on", "../nowhere", want=3)
    assert computer.counts() == computer.path


def test_hooks_without_their_program_are_noticed(computer):
    computer.ask("lock")
    (computer.folder / "lock/config/scripts/issue_number.py").unlink()
    assert "issue_number.py is missing" in computer.ask("lock", want=3)


def test_another_path_than_the_fixed_one_is_noticed(computer):
    computer.ask("lock")
    computer.git("config", "--local", "--unset", "include.path")
    for out in (computer.ask("lock", want=3), computer.ask("setup", want=3)):
        assert "tools/git-hooks" in out
        assert computer.path in out
        assert f"lock-on {computer.folder / 'lock'}" in out
    computer.ask("lock-on", "../lock")
    (computer.top / ".git/hooks-lock.config").unlink()  # git says nothing when this file is gone
    for out in (computer.ask("lock", want=3), computer.ask("setup", want=3)):
        assert "hooks-lock.config" in out


def test_a_path_of_one_work_tree_alone_is_noticed(computer):
    computer.git("config", "extensions.worktreeConfig", "true")
    computer.git("config", "--worktree", "core.hooksPath", "/dev/null", where=computer.places["loose"])
    computer.ask("lock")
    assert "/dev/null" in computer.ask("lock", where=computer.places["loose"], want=3)


def setup(computer, want=0):
    out = computer.ask("setup", want=want)
    return computer.run("git", "config", "core.hooksPath")[1].strip(), out


def test_setup_leaves_the_fixed_folder(computer):
    now, out = setup(computer)
    assert now == computer.path
    assert computer.path in out
    assert "switched on" not in out


def test_setup_says_it_when_the_fixed_folder_is_missing(computer):
    """It cannot repair that, so it says what to do and does not say that all is good."""
    computer.git("worktree", "lock", "../lock")
    (computer.folder / "lock").rename(computer.folder / "gone")
    before = (computer.top / ".git/config").read_text(encoding="utf-8")
    computer.git("config", "--local", "--unset", "core.hooksPath")  # setup must not write it again
    now, out = setup(computer, want=3)
    assert (computer.top / ".git/config").read_text(encoding="utf-8") == before.replace("\thooksPath = tools/git-hooks\n", "")
    assert now == computer.path
    assert "is missing" in out
    assert "git runs no hook" in out
    assert "lock-on" in out
    assert "switched on" not in out
    computer.git("worktree", "add", "-q", "-f", "-f", "--detach", "../lock", "feat")  # as the README says it
    computer.ask("lock-on", "../lock")
    computer.ask("lock")


def test_setup_repairs_a_path_that_somebody_typed(computer):
    """Without lock-on the path stands only in .git/config: setup keeps a good one and repairs a bad one, and says both."""
    computer.ask("lock-off")
    computer.git("config", "core.hooksPath", computer.path)
    now, out = setup(computer)
    assert now == computer.path
    assert computer.path in out
    (computer.folder / "lock").rename(computer.folder / "gone")
    now, out = setup(computer)
    assert now == "tools/git-hooks"
    assert "is missing" in out
    assert "git ran no hook" in out


def test_setup_switches_a_new_clone_on(computer):
    computer.ask("lock-off")
    computer.git("config", "--unset", "core.hooksPath")
    computer.git("config", "--global", "core.hooksPath", computer.path)  # of this person, not of the project
    now, out = setup(computer)
    assert now == "tools/git-hooks"
    assert "switched on" in out
    computer.refused("commit", "--allow-empty", "-m", "docs: a change", word=NO_ISSUE)


def test_setup_says_nothing_wrong_when_another_setting_wins(computer):
    computer.ask("lock-off")
    computer.git("config", "extensions.worktreeConfig", "true")
    computer.git("config", "--worktree", "core.hooksPath", computer.path)
    now, out = setup(computer, want=3)
    assert now == computer.path
    assert "another setting of git wins" in out
    assert "switched on" not in out


NEW_ROW = "ZZ-41"


def add_row(place, row):
    path = Path(place) / "docs/planning/traceability-matrix.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["rows"].append([row, *record["rows"][0][1:]])
    major, minor, patch = record["version"].split(".")
    record |= {"version": f"{major}.{minor}.{int(patch) + 1}", "versionNote": "one-row-more"}
    path.write_text(json.dumps(record), encoding="utf-8")


def test_a_row_that_is_new_in_the_branch_counts(computer):
    """The matrix of the fixed folder is older than the work of a team."""
    computer.issue(774, form=FORM | {"Row of the traceability matrix": NEW_ROW})
    computer.issue(775, form=FORM | {"Row of the traceability matrix": "ZZ-42"})
    computer.issue(776, form=FORM | {"Row of the traceability matrix": "FEAT-" + "001"})
    computer.commit("docs: a row (#774)")
    computer.refused("push", "-q", "origin", "773-new", word="names no row")
    add_row(computer.top, NEW_ROW)
    computer.git("add", "docs")
    computer.refused("push", "-q", "origin", "773-new", word="names no row")  # only what goes out counts
    computer.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "docs: the row itself (#774)")
    computer.git("push", "-q", "origin", "773-new", where=computer.places["loose"])  # the branch counts, not the folder
    computer.commit("docs: a row that stands nowhere (#775)", "b.txt")
    computer.refused("push", "-q", "origin", "773-new", word="names no row")
    old = computer.places["old"]  # it has no matrix: the rows of the fixed folder count
    computer.commit("docs: a known row (#776)", where=old)
    computer.git("push", "-q", "origin", "HEAD:refs/heads/773-old", where=old)


@pytest.mark.parametrize("text", ["<<<<<<< a", "[1]", '{"$schema": "tools/records/document.schema.json"}'])
def test_a_broken_matrix_in_the_branch_stops_no_push(computer, text):
    """Other checks stop it; here the rows of the fixed folder count."""
    computer.issue(776, form=FORM | {"Row of the traceability matrix": "FEAT-" + "001"})
    (computer.top / "docs/planning/traceability-matrix.json").write_text(text, encoding="utf-8")
    computer.git("add", "docs")
    computer.git("-c", "core.hooksPath=/dev/null", "commit", "-qm", "docs: broken (#776)")
    line = f"HEAD {computer.git('rev-parse', 'HEAD')} refs/heads/773-new {'0' * 40}\n"
    code, out = computer.run("python3", "-B", str(computer.folder / "lock/config/scripts/issue_number.py"), "push", "origin", given=line)
    assert code == 0, out


def test_make_setup_uses_it():
    text = (ROOT / "config/scripts/setup.sh").read_text(encoding="utf-8")
    assert "issue_number.py setup" in text
    assert "git config core.hooksPath" not in text


def test_a_missing_folder_is_noticed(computer):
    """git itself says nothing: the guard of the AI helpers and make check ask."""

    def guard(line):
        return computer.run(
            sys.executable, "-B", str(ROOT / ".agents/guards/run.py"), "--root", str(computer.top), "--skip", "G-013", "event", "-",
            given='{"kind": "command", "command": "%s"}' % line,
        )  # fmt: skip

    def check():
        return computer.run("python3", "-B", "config/scripts/issue_number.py", "lock")

    assert guard("git commit -m x")[0] == check()[0] == 0
    (computer.folder / "lock").rename(computer.folder / "gone")
    computer.git("commit", "-q", "--allow-empty", "-m", "no check at all")  # so silent is git
    for line in ("git commit -m x", "cd /srv && git push origin 773-x", "git merge 773-x"):
        code, out = guard(line)
        assert code == 1
        assert "G-017" in out
        assert "git runs no hook" in out
    assert guard("git status")[0] == 0
    code, out = check()
    assert code == 3
    assert "git runs no hook" in out


def test_a_copy_without_the_switch_is_noticed(computer):
    computer.ask("lock-off")
    computer.git("config", "--unset", "core.hooksPath")
    code, out = computer.run("python3", "-B", "config/scripts/issue_number.py", "lock")
    assert code == 3
    assert "not switched on" in out


def test_a_hook_that_git_cannot_start_is_noticed(computer):
    (computer.folder / "lock/tools/git-hooks/commit-msg").chmod(0o644)
    code, out = computer.run("python3", "-B", "config/scripts/issue_number.py", "lock")
    assert code == 3
    assert "commit-msg" in out
