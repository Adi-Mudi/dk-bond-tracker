"""The version robot goes through a pull request, and only its exact release passes the checks as one (kit: Adding a Feature Later 2.7)."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import record_version as rv  # noqa: E402 - the folder stands in the path only now

SPEC = importlib.util.spec_from_file_location("robot", ROOT / "tools/versioning/robot.py")
robot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(robot)
ROBOT = "41898282+github-actions[bot]@users.noreply.github.com"  # the author of a job on GitHub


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
    write("docs/a.json", json.dumps({"id": "a", **rv.split("1.0.0+first-form")}, indent=1), "docs: add a record")
    write(
        "CHANGELOG.md",
        "# Changelog\n\n## [1.0.0] - 2027-01-01 — 1.0.0+first-form\n",
        "chore(release): 1.0.0+first-form",
    )
    write(
        "docs/a.json",
        json.dumps({"id": "a", **rv.split("1.1.0-dev.2+second-form")}, indent=1),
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
    out = release(folder, "--apply", "--since-release", "--no-tag")
    assert out.returncode == 0, out.stderr


def test_the_release_of_the_program_is_known_as_one(copy):
    folder, git, _ = copy
    git("commit", "--allow-empty", "-m", "chore(release): begin")
    made(folder)
    assert git("log", "-1", "--format=%s") == "chore(release): 1.1.0+add-the-second-form"
    assert json.loads((folder / "docs/a.json").read_text(encoding="utf-8")) == {
        "id": "a",
        **rv.split("1.1.0+second-form"),
    }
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


def test_a_change_of_the_program_cannot_judge_itself(copy):
    """The checks start the comparison from the base, so a program that always says yes is not asked."""
    folder, git, write = copy
    file = folder / "tools/versioning/release.py"
    text = file.read_text(encoding="utf-8").replace(
        "def is_release(base, head):", "def is_release(base, head):\n    return True\n", 1
    )
    write("tools/versioning/release.py", text, "chore(release): 1.1.0+x")
    assert release(folder, "--is-release", "base").returncode == 0  # its own word
    git("worktree", "add", "-q", "--detach", str(folder.parent / "base"), "base")
    program = folder.parent / "base/tools/versioning/release.py"
    asked = subprocess.run(
        [sys.executable, "-B", program, "--is-release", "base"], cwd=folder, capture_output=True, check=False
    )
    assert asked.returncode == 1
    for name in ("version-check", "tracking-check"):
        steps = next(
            iter(yaml.safe_load((ROOT / f".github/workflows/{name}.yml").read_text(encoding="utf-8"))["jobs"].values())
        )["steps"]
        code = next(step["run"] for step in steps if step.get("id") == "robot")
        assert 'python3 -B "$RUNNER_TEMP/base/tools/versioning/release.py" --is-release' in code


THE_ROBOT = "github-actions[bot]"
SCRIPT = "config/scripts/check_branch_versions.sh"


def commit_as(git, name, email, text="chore(release): 1.1.0+add-the-second-form"):
    git("add", "-A")
    git("-c", f"user.name={name}", "-c", f"user.email={email}", "commit", "--allow-empty", "-m", text)


def version_line_of_make_check(copy):
    """Runs the line of `make check` that looks at the versions, as the job `code` does; the exit code, 0 is good."""
    folder, git, _ = copy
    git("update-ref", "refs/remotes/origin/feat", "base")
    rules = re.search(r"(?ms)^check:.*?\n(.*?)^\w", (ROOT / "Makefile").read_text(encoding="utf-8"))[1]
    (line,) = [one.strip() for one in rules.splitlines() if re.search(r"check_(branch_)?versions", one)]
    if (ROOT / SCRIPT).is_file():
        (folder / "config/scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / SCRIPT, folder / SCRIPT)
    line = line.replace("$(PY)", f"{sys.executable} -B").replace("$(VENV)/bin/python", sys.executable)
    env = {
        **os.environ,
        "TMPDIR": str(folder.parent / "not-there-yet"),
    }  # the Makefile names a folder nobody made so far
    asked = ["bash", "-c", line]
    out = subprocess.run(asked, cwd=folder, env=env, capture_output=True, text=True, check=False)
    assert "Traceback" not in out.stderr, out.stderr
    assert len(git("worktree", "list").splitlines()) == 1, "a copy of the project was left behind"
    left = folder.parent / "not-there-yet"
    assert not left.is_dir() or not any(left.iterdir()), "files were left behind"
    return out.returncode


def release_by(copy, name=THE_ROBOT, email=ROBOT):
    """The release as robot.py makes it: an empty commit, then the version."""
    folder, git, _ = copy
    commit_as(git, name, email, "chore(release): begin")
    made(folder)
    git("reset", "--soft", "HEAD^")
    commit_as(git, name, email)


def test_make_check_lets_the_release_of_the_robot_pass(copy):
    release_by(copy)
    assert version_line_of_make_check(copy) == 0


def test_make_check_lets_the_release_pass_as_github_merges_it(copy):
    """A job on GitHub stands on a merge of the pull request, and a person's name stands on that merge."""
    _, git, _ = copy
    git("switch", "-c", "pull")
    release_by(copy)
    git("switch", "--detach", "base")
    git("merge", "--no-ff", "-m", "Merge the pull request", "pull")
    assert version_line_of_make_check(copy) == 0


@pytest.mark.parametrize(("name", "email"), [("a test", "test@example.invalid"), (THE_ROBOT, "test@example.invalid")])
def test_make_check_stops_the_same_change_by_a_person(copy, name, email):
    release_by(copy, name, email)
    assert version_line_of_make_check(copy) != 0


@pytest.mark.parametrize("path", ["docs/a.json", "CHANGELOG.md", "new.py", "tools/versioning/release.py"])
def test_make_check_stops_a_release_of_the_robot_with_one_more_line(copy, path):
    folder, git, _ = copy
    release_by(copy)
    file = folder / path
    file.write_text((file.read_text(encoding="utf-8") if file.is_file() else "") + "\n", encoding="utf-8")
    commit_as(git, THE_ROBOT, ROBOT)
    assert version_line_of_make_check(copy) != 0


def test_make_check_stops_a_person_beside_the_robot(copy):
    _, _, write = copy
    release_by(copy)
    write("docs/b.txt", "b", "docs: add a word")
    assert version_line_of_make_check(copy) != 0


def test_make_check_does_not_ask_the_changed_program(copy):
    """The program of feat compares; one that always says yes is not asked."""
    folder, git, _ = copy
    file = folder / "tools/versioning/release.py"
    head = "def is_release(base, head):"
    file.write_text(file.read_text(encoding="utf-8").replace(head, f"{head}\n    return True\n", 1), encoding="utf-8")
    commit_as(git, THE_ROBOT, ROBOT)
    release_by(copy)
    assert version_line_of_make_check(copy) != 0


def test_make_check_reads_a_normal_change_as_before(copy):
    _, _, write = copy
    text = json.dumps({"id": "a", **rv.split("1.1.0-dev.3+third-form")}, indent=1)
    write("docs/a.json", text, "docs: raise the record")
    assert version_line_of_make_check(copy) == 0
    write("docs/a.json", text.replace('"id": "a"', '"id": "b"'), "docs: change it without a new version")
    assert version_line_of_make_check(copy) != 0


def say(state="BLOCKED", waited=0, opened="OPEN", **checks):
    return robot.decide(
        {"state": opened, "mergeStateStatus": state}, [{"name": n, "bucket": b} for n, b in checks.items()], waited
    )


def test_the_robot_merges_only_when_github_lets_it():
    assert say("CLEAN", test="pass") == "merge"
    assert say(test="pending") == say() == say("UNKNOWN") == say(test="pass") == "wait"
    assert "red: test" in say(test="fail", code="pass")
    assert "red: test" in say("CLEAN", test="cancel")
    assert say("BEHIND", test="pass") == say("DIRTY", test="fail") == "moved"
    assert say(opened="MERGED", test="pending") == "merged"
    assert "closed" in say(opened="CLOSED")
    assert "rules of the branch" in say(test="pass", waited=11)


class Stop(BaseException):
    """The computer of the robot goes away: nothing after it runs, not even the cleaning up."""


class GitHub:
    """A false GitHub over a real Git store: pull requests, their merge, releases."""

    def __init__(self, folder, project):
        self.store, self.folder, self.pulls, self.drafts = folder / "store.git", folder, {}, []
        self.runs = self.steps = 0
        self.stop_after = None
        self.merge, self.checks, self.said = "good", "success", ""
        subprocess.run(["git", "clone", "-q", "--bare", project, self.store], check=True)

    def git(self, *command):
        return subprocess.run(
            ["git", *command], cwd=self.store, capture_output=True, text=True, check=True
        ).stdout.strip()

    def take_in(self, number, title):
        pull = self.pulls[number]
        head, feat = self.git("rev-parse", pull["head"]), self.git("rev-parse", "feat")
        who = ("-c", "user.name=x", "-c", "user.email=t@example.invalid")
        merge = self.git(*who, "commit-tree", f"{head}^{{tree}}", "-p", feat, "-p", head, "-m", title)
        self.git("update-ref", "refs/heads/feat", merge)
        pull["state"] = "MERGED"

    def gh(self, *command):
        what = command[:2]
        if what == ("pr", "list"):
            rows = [
                {"number": n, "headRefName": p["head"], "isCrossRepository": False}
                for n, p in self.pulls.items()
                if p["state"] == "OPEN"
            ]
            return json.dumps(rows)
        if what == ("pr", "create"):
            self.pulls[len(self.pulls) + 1] = {"head": command[command.index("--head") + 1], "state": "OPEN"}
            return f"https://github.invalid/pull/{len(self.pulls)}"
        if what == ("pr", "view"):
            pull = self.pulls[int(command[2])]
            if self.merge == "person" and pull["state"] == "OPEN":
                self.take_in(int(command[2]), "Merge pull request #1 from x/y")
            return json.dumps(
                {"state": pull["state"], "mergeStateStatus": "BEHIND" if self.merge == "moved" else "CLEAN"}
            )
        if what == ("pr", "checks"):
            return json.dumps([{"name": "test", "bucket": "pass"}])
        if what == ("pr", "merge"):
            self.take_in(int(command[2]), command[command.index("--subject") + 1])
            return "" if self.merge == "good" else "502"
        if what == ("pr", "close"):
            self.pulls[int(command[2])]["state"] = "CLOSED"
            return ""
        if what == ("release", "create"):
            assert self.git("for-each-ref", f"refs/tags/{command[2]}"), "a draft without its tag"
            assert Path(command[command.index("--notes-file") + 1]).read_text(encoding="utf-8").startswith("## [")
            self.drafts.append(command[2])
            return ""
        assert command[0] == "api"
        if "check-runs" in command[-1]:
            names = robot.check_green.needed(json.loads(robot.POLICY.read_text(encoding="utf-8")))
            rows = [
                {"id": n, "name": name, "status": "completed", "conclusion": self.checks}
                for n, name in enumerate(names)
            ]
            return json.dumps([{"check_runs": rows}])
        return "\n".join(self.drafts)

    def one_run(self, monkeypatch, commit="feat"):
        """The robot in a fresh copy, as each run on GitHub has it. True when it came to its end."""
        self.runs += 1
        self.steps = 0
        place = self.folder / f"run-{self.runs}"
        subprocess.run(["git", "clone", "-q", self.store, place], check=True)
        for key, value in (("user.name", "x"), ("user.email", ROBOT), ("advice.detachedHead", "false")):
            subprocess.run(["git", "config", key, value], cwd=place, check=True)
        subprocess.run(["git", "checkout", "-q", commit], cwd=place, check=True)
        monkeypatch.chdir(place)
        monkeypatch.setenv("GITHUB_RUN_ID", str(self.runs))
        monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
        monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
        real = RUN

        def run(*command, check=True):
            if str(robot.RECORDS) in command:
                Path(command[-1]).write_text("the list", encoding="utf-8")
                answer = ""
            else:
                answer = self.gh(*command[1:]) if command[0] == "gh" else real(*command, check=check)
            self.steps += 1
            if self.steps == self.stop_after:
                raise Stop
            return answer

        monkeypatch.setattr(robot, "run", run)
        monkeypatch.setattr(robot.time, "sleep", lambda _: None)
        records = self.folder / "records.md"
        records.write_text("the list", encoding="utf-8")
        try:
            return robot.main(["--records", str(records), "--minutes", "1"]) == 0
        except Stop:
            return False
        except SystemExit as word:
            self.said = str(word)
            return False

    def brought(self, edit, author, merge=True):
        """A commit that brings a version into feat: edit writes the files in a fresh copy."""
        self.runs += 1
        place = self.folder / f"brought-{self.runs}"
        subprocess.run(["git", "clone", "-q", self.store, place], check=True)
        who = ("-c", "user.name=x", "-c", f"user.email={author}")
        edit(place)
        steps = [["switch", "-qc", "work"], ["add", "-A"], [*who, "commit", "-qm", "chore(release): x"]]
        steps += [
            ["switch", "-q", "feat"],
            [*who, "merge", "-q", "--no-ff" if merge else "--ff-only", "-m", "chore(release): x", "work"],
        ]
        for command in [*steps, ["push", "-q", "origin", "HEAD:feat"]]:
            subprocess.run(["git", *command], cwd=place, check=True)

    def change(self, number):
        """A person merges the next change."""
        place = self.folder / f"change-{number}"
        subprocess.run(["git", "clone", "-q", self.store, place], check=True)
        (place / f"{number}.txt").write_text("x", encoding="utf-8")
        for command in (
            ["add", "-A"],
            [
                "-c",
                "user.name=x",
                "-c",
                "user.email=t@example.invalid",
                "commit",
                "-qm",
                f"fix: repair number {number} of the list",
            ],
            ["push", "-q", "origin", "HEAD:feat"],
        ):
            subprocess.run(["git", *command], cwd=place, check=True)

    def proof(self):
        """Every version stands once in CHANGELOG.md, has one tag on the commit that brought it, and one draft."""
        versions = re.findall(r"(?m)^## \[(\S+)\] .* — (\S+)$", self.git("show", "feat:CHANGELOG.md"))
        numbers, names = [v[0] for v in versions], [v[1] for v in versions]
        assert len(set(numbers)) == len(numbers), names
        tags = self.git("for-each-ref", "--format=%(refname:short)", "refs/tags").splitlines()
        assert sorted(tags) == sorted(names) == sorted(self.drafts)
        for tag in tags:
            lines = self.git("show", f"{tag}:CHANGELOG.md").splitlines()
            assert sum(line.endswith(f"— {tag}") for line in lines) == 1
        assert [n for n, p in self.pulls.items() if p["state"] == "OPEN"] == []
        return numbers


RUN = robot.run


@pytest.fixture
def github(copy, tmp_path_factory):
    folder, git, _ = copy
    git("tag", "-a", "1.0.0+first-form", "base~1", "-m", "first")
    out = GitHub(tmp_path_factory.mktemp("github"), folder)
    out.drafts.append("1.0.0+first-form")
    return out


def test_a_whole_run_makes_one_release(github, monkeypatch):
    assert github.one_run(monkeypatch)
    assert github.proof() == ["1.1.0", "1.0.0"]
    assert github.one_run(monkeypatch)  # nothing new: nothing happens
    assert github.proof() == ["1.1.0", "1.0.0"]


@pytest.mark.parametrize("part", range(4))
def test_a_stop_after_any_step_loses_no_version_and_gives_no_number_twice(copy, tmp_path_factory, monkeypatch, part):
    """The robot dies after its first, second, third ... step; then a person merges the next change and it runs again."""
    folder, git, _ = copy
    git("tag", "-a", "1.0.0+first-form", "base~1", "-m", "first")
    step, ended = part + 1, False
    while not ended:
        github = GitHub(tmp_path_factory.mktemp("github"), folder)
        github.drafts.append("1.0.0+first-form")
        github.stop_after = step
        ended = github.one_run(monkeypatch)
        github.stop_after = None
        github.change(1)
        assert github.one_run(monkeypatch), step
        assert github.proof()[-1] == "1.0.0", step
        assert github.git("show", "feat:1.txt") == "x"
        step += 4
    assert step > 20


@pytest.mark.parametrize("how", ["502", "person"])
def test_a_merge_without_an_answer_and_a_merge_by_a_person_get_their_tag(github, monkeypatch, how):
    github.merge = how
    assert github.one_run(monkeypatch)
    assert github.proof() == ["1.1.0", "1.0.0"]


def program(place, *words):
    """What the version program writes, without a commit."""
    assert release(place, "--apply", "--since-release", "--stage-only", *words).returncode == 0


def heading(old, new):
    def edit(place):
        file = place / "CHANGELOG.md"
        text = file.read_text(encoding="utf-8")
        assert old in text
        file.write_text(text.replace(old, new, 1), encoding="utf-8")

    return edit


def by_hand(place):
    heading("## [1.0.0]", "## [9.9.9] - 2027-02-02 — 9.9.9+written-by-hand\n\n## [1.0.0]")(place)


def wrong_number(place):
    program(place)
    heading("## [1.1.0]", "## [1.2.0]")(place)
    heading("— 1.1.0+", "— 1.2.0+")(place)


def one_file_more(place):
    program(place)
    (place / "more.py").write_text("x = 1\n", encoding="utf-8")


@pytest.mark.parametrize("merge", [True, False])
@pytest.mark.parametrize(
    ("edit", "author", "word"),
    [
        (by_hand, "t@example.invalid", "author is not the robot"),
        (by_hand, ROBOT, "another number or other files"),
        (heading("1.0.0+first-form", "1.0.0+a-nicer-name"), ROBOT, "another number or other files"),
        (wrong_number, ROBOT, "another number or other files"),
        (one_file_more, ROBOT, "another number or other files"),
        (program, "t@example.invalid", "author is not the robot"),
    ],
)
def test_only_a_version_of_the_program_gets_a_tag(github, monkeypatch, edit, author, word, merge):
    """A tag can never be deleted, so in doubt the robot stops red."""
    github.brought(edit, author, merge)
    assert not github.one_run(monkeypatch)
    assert "NO TAG" in github.said
    assert word in github.said
    assert github.git("for-each-ref", "--format=%(refname:short)", "refs/tags") == "1.0.0+first-form"
    assert github.drafts == ["1.0.0+first-form"]


@pytest.mark.parametrize("merge", [True, False])
def test_a_version_of_the_program_without_its_tag_is_finished(github, monkeypatch, merge):
    github.brought(program, ROBOT, merge)
    assert github.one_run(monkeypatch), github.said
    assert github.proof() == ["1.1.0", "1.0.0"]


def test_a_red_check_of_the_version_stops_its_tag(github, monkeypatch):
    github.brought(program, ROBOT)
    github.checks = "failure"
    assert not github.one_run(monkeypatch)
    assert "failure in" in github.said
    assert github.drafts == ["1.0.0+first-form"]


def test_a_version_line_taken_back_opens_the_way_again(github, monkeypatch):
    github.brought(by_hand, "t@example.invalid")
    github.brought(heading("## [9.9.9] - 2027-02-02 — 9.9.9+written-by-hand\n\n", ""), "t@example.invalid")
    assert github.one_run(monkeypatch), github.said
    assert github.proof() == ["1.1.0", "1.0.0"]


def test_a_deleted_list_of_versions_is_named(copy):
    folder, git, _ = copy
    git("rm", "-q", "CHANGELOG.md")
    git("commit", "-qm", "docs: no list of versions")
    words = [sys.executable, "-B", "tools/versioning/check_versions.py", "--base", "base"]
    out = subprocess.run(words, cwd=folder, capture_output=True, text=True, check=False)
    assert out.returncode == 1
    assert "only the version program writes" in out.stdout, out.stderr


@pytest.mark.parametrize(
    ("edit", "ends"),
    [(by_hand, 1), (heading("+first-form\n", "+a-nicer-name\n"), 1), (heading("# Changelog", "# Changes"), 0)],
)
def test_a_normal_change_may_not_touch_a_version_line(copy, edit, ends):
    """It is refused in its pull request already, so feat never gets such a line."""
    folder, git, _ = copy
    edit(folder)
    git("commit", "-qam", "docs: change the list of versions")
    words = [sys.executable, "-B", "tools/versioning/check_versions.py", "--base", "base"]
    out = subprocess.run(words, cwd=folder, capture_output=True, text=True, check=False)
    assert ("only the version program writes" in out.stdout) == bool(ends), out.stdout
    assert out.returncode == ends


def test_when_feat_moves_on_the_run_ends_without_a_fault_and_an_old_run_makes_nothing(github, monkeypatch):
    old = github.git("rev-parse", "feat")
    github.merge = "moved"
    assert github.one_run(monkeypatch)
    assert github.proof() == ["1.0.0"]
    github.merge = "good"
    github.change(1)
    assert github.one_run(monkeypatch, old)
    assert github.proof() == ["1.0.0"]
    assert github.one_run(monkeypatch)
    assert github.proof() == ["1.1.0", "1.0.0"]


def test_exactly_one_way_releases_and_the_old_one_is_the_default():
    jobs = yaml.safe_load((ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8"))["jobs"]
    ways = [jobs["release"]["if"], jobs["release-by-pull-request"]["if"]]
    assert ways == ["vars.RELEASE_BY_PULL_REQUEST != 'true'", "vars.RELEASE_BY_PULL_REQUEST == 'true'"]
    assert all(
        jobs[name]["needs"] == "look" and jobs[name]["environment"] == "version-robot"
        for name in ("release", "release-by-pull-request")
    )
    assert "release-by-pull-request" in jobs["reminder"]["needs"]
    steps = [step.get("run", "") for step in jobs["release"]["steps"]]
    first, then = (
        next(n for n, run in enumerate(steps) if word in run) for word in ("robot.py --finish", "release.py --apply")
    )
    assert first < then
    assert jobs["release"]["steps"][then]["if"] == "steps.first.outputs.newest == 'true'"
    policy = (ROOT / "docs/source-policy.json").read_text(encoding="utf-8")
    assert "run all jobs of that release again (gh run rerun NUMBER, without --failed" in policy


def test_the_check_of_the_records_is_ready_to_be_asked_for():
    """An asked check that does not run blocks every merge for ever: no filter of files or branches, one job of that name."""
    book = yaml.safe_load((ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8"))
    assert set(book[True]["pull_request"]) == {"types"}
    assert "if" not in book["jobs"]["tracking-check"]
    text = (ROOT / ".github/workflows/tracking-check.yml").read_text(encoding="utf-8")
    assert re.search(r"PROMOTION: .*head.repo.full_name == github.repository", text)
