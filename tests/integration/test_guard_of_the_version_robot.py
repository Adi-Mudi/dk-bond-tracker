"""The version robot may change the version lines of a guarded file, and nothing else (G-008 over a whole pull request)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

RUNNER = Path(__file__).resolve().parents[2] / ".agents/guards/run.py"
ROBOT = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")
PERSON, FALSE_NAME = ("Dev", "t@example.org"), ("github-actions[bot]", "t@example.org")
FILE = ".agents/settings/permissions.json"
BEFORE = {
    "version": "1.0.1",
    "versionStage": "dev.1",
    "versionNote": "x",
    "updatedOn": "2026-12-30",
    "allow": ["read"],
    "ask": True,
}
AFTER = {"version": "1.0.2", "versionNote": "y", "updatedOn": "2026-12-31", "allow": ["read"], "ask": True}
MORE = {**AFTER, "allow": ["read", "write"]}
LINK = object()  # the file is replaced by a link to another one
TWICE = json.dumps(AFTER, indent=1).replace('"ask": true', '"ask": true,\n "allow": ["all"]')


@pytest.fixture
def pull(tmp_path):
    """Makes a pull request out of (who, file, content) and merges it as GitHub does; the answer is the exit code."""

    def git(*args, who=PERSON):
        own = (f"user.name={who[0]}", f"user.email={who[1]}", "core.hooksPath=/dev/null", "commit.gpgsign=false")
        command = ["git", *(part for one in own for part in ("-c", one)), *args]
        subprocess.run(command, cwd=tmp_path, check=True, capture_output=True)

    def write(name, content):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content, indent=1) + "\n"
        (tmp_path / name).write_text(text, encoding="utf-8", newline="")

    def made(*commits, in_the_merge=None, mode=None, says="G-008"):
        write(FILE, BEFORE)
        write("AGENTS.md", "rules\n")
        git("init", "-q", "-b", "feat")
        git("add", "-A")
        git("commit", "-m", "chore: begin")
        git("switch", "-qc", "pull")
        for who, name, content in commits:
            if content is LINK:
                (tmp_path / name).unlink()
                (tmp_path / name).symlink_to("README.md")
            else:
                write(name, content)
            if mode:
                (tmp_path / name).chmod(mode)
            git("add", "-A")
            git("commit", "-m", "chore(release): 1.0.2+y", who=who)
        git("switch", "-q", "feat")
        git("commit", "--allow-empty", "-m", "chore: other")
        git("branch", "base")
        git("merge", "--no-ff", "--no-commit", "pull")
        if in_the_merge:
            write(FILE, in_the_merge)
            git("add", "-A")
        git("commit", "-m", "Merge the pull request")
        command = [sys.executable, "-B", str(RUNNER), "--root", str(tmp_path), "diff", "base"]
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        assert "Traceback" not in done.stderr
        assert done.returncode == 0 or says in done.stdout + done.stderr
        return done.returncode

    return made


def test_the_robot_may_change_the_version_lines(pull):
    assert pull((ROBOT, FILE, AFTER)) == 0


@pytest.mark.parametrize(
    "commits",
    [
        [(ROBOT, FILE, MORE)],
        [(ROBOT, FILE, {**AFTER, "ask": 1})],
        [(ROBOT, FILE, TWICE)],
        [(ROBOT, FILE, {**AFTER, "versionNote": "do this now"})],
        [(ROBOT, "AGENTS.md", "other rules\n")],
        [(ROBOT, ".agents/new.json", AFTER)],
        [(ROBOT, FILE, AFTER), (ROBOT, FILE, MORE)],
        [(FALSE_NAME, FILE, AFTER)],
        [(FALSE_NAME, FILE, MORE)],
        [(PERSON, FILE, AFTER)],
        [(PERSON, FILE, {**BEFORE, "version": "1.0.9"}), (ROBOT, FILE, AFTER)],
    ],
    ids=[
        "one permission",
        "true became 1",
        "a key written twice",
        "a sentence in the note",
        "the rules",
        "a new file",
        "a second commit",
        "false name",
        "false name and a permission",
        "a person",
        "a person and the robot",
    ],
)
def test_everything_else_needs_the_yes(pull, commits):
    assert pull(*commits) == 1


def test_a_line_of_its_own_in_the_merge_needs_the_yes(pull):
    assert pull((ROBOT, FILE, AFTER), in_the_merge=MORE) == 1


def test_another_file_mode_needs_the_yes(pull):
    assert pull((ROBOT, FILE, AFTER), mode=0o755) == 1


@pytest.mark.parametrize("who", [PERSON, ROBOT], ids=["a person", "the robot"])
@pytest.mark.parametrize("name", ["AGENTS.md", FILE])
def test_a_guarded_file_that_becomes_a_link_needs_the_yes(pull, who, name):
    assert pull((who, name, LINK)) == 1


@pytest.mark.parametrize("name", ["prüfung.yml", 'a"b.yml', "two words.yml"])
def test_a_special_letter_hides_no_workflow(pull, name):
    assert pull((PERSON, f".github/workflows/{name}", "on: push\n")) == 1


@pytest.mark.parametrize("name", ["plain.md", "prüfung.md", "two words.md"])
def test_every_line_of_a_file_is_read(pull, name):
    hidden = "a word\u200bwith a hidden letter\n"
    assert pull((PERSON, f"docs/{name}", hidden), says="G-009") == 1


HIDDEN = "a word\u200bwith a hidden letter\n"


@pytest.mark.parametrize(
    "text",
    [
        "++ /dev/null\n" + HIDDEN,
        "++ b/legacy/x\n" + HIDDEN,
        "diff --git a/x b/x\n@@ -1 +1 @@\n" + HIDDEN,
        "-- a/x\n++ /dev/null\n" + HIDDEN,
        "one\u2028" + HIDDEN,
        "one\x0c" + HIDDEN,
        "one\r" + HIDDEN,
        "one\r\n" + HIDDEN.replace("\n", "\r\n"),
    ],
    ids=["an end", "another file", "a head", "two heads", "line sign", "page sign", "return", "Windows"],
)
def test_every_line_is_read_whatever_stands_before_it(pull, text):
    assert pull((PERSON, "docs/a.md", text), says="G-009") == 1


@pytest.mark.parametrize("text", ["++ counter\nplain\n", "one\r\ntwo\r\n"], ids=["plus signs", "Windows"])
def test_harmless_lines_pass(pull, text):
    assert pull((PERSON, "docs/a.md", text)) == 0


def test_a_plain_file_with_a_special_letter_passes(pull):
    assert pull((PERSON, "docs/prüfung.md", "a word\n")) == 0
