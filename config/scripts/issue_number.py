#!/usr/bin/env python3
"""Everything has its issue number (#773): what the hooks commit-msg, pre-push and reference-transaction ask.

  issue_number.py commit FILE    the text of a commit; asks nobody on the internet
  issue_number.py push REMOTE    the refs on stdin, as git gives them to pre-push; asks GitHub about the issues
  issue_number.py refs           the lines of a reference-transaction on stdin; asks nobody on the internet
exit 0: good; 3: refused; anything else: the check itself is broken. Texts of commits and issues are data: nothing of them
is run or printed. git shows no rename of a branch to a hook and no revert or cherry-pick to commit-msg; the push sees them.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parents[2]
REFUSED = 3
LAST_OLD_DAY = 1798914600  # 2027-01-03 00:00 in India: a branch that is older keeps its name
WAIT = 15  # seconds for one answer of GitHub
IN_TEXT = re.compile(r"(?<!\w)#([1-9]\d{0,4})\b")  # six digits are a colour
IN_NAME = re.compile(r"(?:^|/(?=[^/]*$)|(?:^|[-_/])issue-)([1-9]\d{0,4})(?![^-_/])")
FREE = re.compile(r"feat|dev|main|version-robot-\d+-\d+|dependabot/[^/]+/.+")
RELEASE = "chore(release):"
NO_ISSUE = "names no issue. Write the number of its approved issue into the text (Example: #771)"
NO_NUMBER = (
    'has no issue number in its name. Begin the name, or its part after the last "/", with the number of its issue '
    "(Example: 773-issue-number-lock); a feature number like feat-033 is none"
)


class NoAnswer(Exception):
    """GitHub, the internet or gh is not there."""


def git(*args, check=True):
    out = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace", check=False)
    if check and out.returncode:
        raise RuntimeError(f"git {args[0]} failed")
    return out.stdout.strip() if out.returncode == 0 else ""


def numbers(text):
    return [int(n) for n in dict.fromkeys(IN_TEXT.findall(text))]


def name_numbers(name):
    """The issue numbers of a branch or a folder: at the begin of the name or of its last part, or right after "issue-"."""
    return [int(n) for n in dict.fromkeys(IN_NAME.findall(name))]


def is_free(name):
    return bool(FREE.fullmatch(name))


def without_comments(text):
    """What git keeps of the text: no comment lines, and nothing below its scissors line."""
    mark = git("config", "core.commentString", check=False) or git("config", "core.commentChar", check=False)
    mark = "#" if mark in ("", "auto") else mark
    kept = []
    for line in text.splitlines():
        if line.startswith(f"{mark} ") and re.fullmatch(r"-+ >8 -+", line[len(mark) :].strip()):
            break
        if not line.startswith(mark):
            kept.append(line)
    return "\n".join(kept)


def is_release(subject, base, tree):
    """The version program makes the same files again from the state before; its first commit changes nothing."""
    if subject == f"{RELEASE} begin":
        return tree == git("rev-parse", f"{base}^{{tree}}")
    for name in [
        n for n in os.environ if n.startswith("GIT_")
    ]:  # a hook's own settings would lead the program to this index
        del os.environ[name]
    sys.path.insert(0, str(TOP / "tools/versioning"))
    import release

    try:
        return release.is_release(base, tree)
    except SystemExit:
        return False


def commit(path):
    if git("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False):
        return []
    text = without_comments(Path(path).read_text(encoding="utf-8", errors="replace")).strip()
    if (
        numbers(text)
        or text.startswith(RELEASE)
        and is_release(text.partition("\n")[0], git("rev-parse", "HEAD"), git("write-tree"))
    ):
        return []
    return [f"the text of the commit {NO_ISSUE}; a line that begins with # is a comment of git and does not count"]


def exists(ref):
    return subprocess.run(["git", "show-ref", "--verify", "--quiet", ref], check=False).returncode == 0


def refs(lines):
    """New branches only: git also writes an old one as new, when it packs it or moves it by force."""
    rows = [line.split() for line in lines if len(line.split()) == 3]
    coming = {ref for _, new, ref in rows if set(new) != {"0"}}
    out = []
    for old, new, ref in rows:
        if set(old) != {"0"} or set(new) == {"0"} or not ref.startswith("refs/heads/"):
            continue
        name = ref.removeprefix("refs/heads/")
        if is_free(name) or name_numbers(name) or exists(ref):
            continue
        there = [f"refs/remotes/{remote}/{name}" for remote in git("remote").splitlines()]
        if not any(one in coming or exists(one) for one in there):  # a branch that GitHub has keeps its name here
            out.append(f"the new branch {name} {NO_NUMBER}")
    return out


def is_old(name):
    """Did this branch stand here under this name before the rule? The diary of git (reflog) says when it began."""
    lines = git("log", "-g", "--date=unix", "--format=%gd %gs", f"refs/heads/{name}", "--", check=False).splitlines()
    days = [(int(found[1]), found[2]) for line in lines if (found := re.search(r"@\{(\d+)\} ?(.*)", line))]
    renamed = any(
        day >= LAST_OLD_DAY and words.startswith(("Branch: renamed", "Branch: copied")) for day, words in days
    )
    return bool(days) and min(day for day, _ in days) < LAST_OLD_DAY and not renamed


def ask(number, change):
    """The issue as GitHub shows it; None: there is none."""
    try:
        out = subprocess.run(
            ["gh", "api", f"repos/{change.REPO}/issues/{number}"],
            capture_output=True,
            text=True,
            timeout=WAIT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise NoAnswer from e
    if out.returncode and re.search(r"HTTP (404|410)", out.stderr):
        return None
    try:
        return json.loads(out.stdout if out.returncode == 0 else "")
    except ValueError as e:
        raise NoAnswer from e


class Issues:
    """Asks GitHub for each number once, and for none any more after the first question without an answer."""

    def __init__(self):
        sys.path.insert(0, str(TOP / "config/scripts"))
        import check_change

        self.change, self.known, self.silent = check_change, {}, False

    def gaps(self, number):
        """(there is such a number, what is wrong with it as the issue of new work)"""
        if number not in self.known:
            issue = ask(number, self.change)
            self.known[number] = (
                (False, [f"#{number} does not exist"])
                if issue is None
                else (True, self.change.issue_gaps(number, issue)[2])
            )
        return self.known[number]

    def problems(self, found):
        """At least one number is an open, approved issue; the others are mentions, they only have to exist."""
        if self.silent:
            return []
        try:
            answers = [self.gaps(n) for n in found]
        except NoAnswer:
            self.silent = True
            return []
        missing = [gap for there, gaps in answers if not there for gap in gaps]
        return missing or ([] if any(not gaps for _, gaps in answers) else [gap for _, gaps in answers for gap in gaps])


def new_commits(remote, here, there):
    """What GitHub does not have yet: (commit, parents)."""
    known = ["--remotes=origin", *([f"--remotes={remote}"] if remote in git("remote").splitlines() else [])]
    if set(there) != {"0"} and git("cat-file", "-t", there, check=False) == "commit":
        known.append(there)
    return [line.split() for line in git("rev-list", "--parents", here, "--not", *known).splitlines()]


def push(remote, lines):
    out, asked, issues = [], set(), Issues()
    commits = {}
    for row in (line.split() for line in lines):
        if len(row) != 4 or set(row[1]) == {"0"} or not row[2].startswith("refs/heads/"):
            continue
        name = row[2].removeprefix("refs/heads/")
        if set(row[3]) == {"0"} and not is_free(name):
            found = name_numbers(name)
            asked.update(found)
            if found:
                out += [f"the name of the new branch {name}: {gap}" for gap in issues.problems(found)]
            elif not is_old(name):
                out.append(f"the new branch {name} {NO_NUMBER}")
        commits |= {one: parents for one, *parents in new_commits(remote, row[1], row[3])}
    for one, parents in commits.items():
        if len(parents) > 1:
            continue
        text = git("log", "-1", "--format=%B", one)
        if found := numbers(text):
            asked.update(found)
            out += [f"commit {one[:9]}: {gap}" for gap in issues.problems(found)]
        elif not (
            text.startswith(RELEASE)
            and parents
            and is_release(text.partition("\n")[0], parents[0], git("rev-parse", f"{one}^{{tree}}"))
        ):
            out.append(f"commit {one[:9]} {NO_ISSUE}")
    if issues.silent:
        print(
            f"pre-push: GitHub did not answer (no internet, no gh or no login), so {', '.join(f'#{n}' for n in sorted(asked))} "
            "could not be checked here. GitHub checks it at the pull request.",
            file=sys.stderr,
        )
    return out


def main(argv):
    found = {
        "commit": lambda: commit(argv[1]),
        "push": lambda: push(argv[1], sys.stdin),
        "refs": lambda: refs(sys.stdin),
    }[argv[0]]()
    for one in found:
        print(f"BLOCKED - {one}.", file=sys.stderr)
    return REFUSED if found else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (
        OSError,
        RuntimeError,
        ValueError,
        LookupError,
        ImportError,
    ) as e:  # one clear sentence instead of a long list; the hook says what happens now
        print(f"issue_number.py broke: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
