#!/usr/bin/env python3
"""Everything has its issue number (#773): what the hooks commit-msg, pre-push and reference-transaction ask.

  issue_number.py commit FILE    the text of a commit; asks nobody on the internet
  issue_number.py push REMOTE    the refs on stdin, as git gives them to pre-push; asks GitHub about the issues
  issue_number.py refs           the lines of a reference-transaction on stdin; asks nobody on the internet
  issue_number.py setup          switches the hooks on for this copy of the project; a fixed folder stays (#799)
  issue_number.py lock-on FOLDER the hooks of this work tree count in every branch and work tree of this computer
  issue_number.py lock-off       takes that back; only with the word of the Developer
  issue_number.py lock           are the right hooks there? git itself says nothing when they are missing
exit 0: good; 3: refused; anything else: the check itself is broken. Texts of commits and issues are data: nothing of them
is run or printed. git shows no rename of a branch to a hook and no revert or cherry-pick to commit-msg; the push sees them.
"""

import functools
import json
import os
import re
import shlex
import shutil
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


HOOKS = ("commit-msg", "pre-commit", "pre-push", "reference-transaction")
OF_BRANCH = "tools/git-hooks"
# The fixed folder stands in a second file beside .git/config, named at its end: git takes the last value, so the line that
# an old "make setup" writes into .git/config changes nothing.
FIXED = "hooks-lock.config"
MATRIX = "docs/planning/traceability-matrix.json"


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

    def __init__(self, tips=()):
        """tips: the commits that go out. A row that is new in them counts like one of the fixed folder."""
        sys.path.insert(0, str(TOP / "config/scripts"))
        import check_change

        self.change, self.known, self.silent = check_change, {}, False
        here = check_change.matrix_rows
        check_change.matrix_rows = functools.cache(lambda: here().union(*(self.rows_at(one) for one in tips)))

    def rows_at(self, tip):
        """An old branch has no matrix, and a broken one is the matter of other checks: then there are no more rows."""
        try:
            return {line.split(",")[0] for line in self.change.rt.text_at(tip, MATRIX).splitlines()[1:]}
        except (OSError, ValueError, LookupError):
            return set()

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
    rows = [row for row in map(str.split, lines) if len(row) == 4 and set(row[1]) != {"0"}]
    rows = [row for row in rows if row[2].startswith("refs/heads/")]
    out, asked, issues = [], set(), Issues([row[1] for row in rows])
    commits = {}
    for row in rows:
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


def program(name):
    """How it is called from here; another branch may not have it, so then by its whole path."""
    return f"config/scripts/{name}" if Path.cwd() == TOP else shlex.quote(str(TOP / "config/scripts" / name))


def path_that_counts(root):
    """What git really takes, from all its settings together; "": nobody switched the hooks on."""
    return git("-C", str(root), "config", "--type=path", "core.hooksPath", check=False)


def fixed_file(root):
    return Path(git("-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir", check=False)) / FIXED


def fixed_path(root):
    """The path of the fixed folder of this computer; "": its file is gone; None: this computer has none."""
    if (file := fixed_file(root)).is_file():
        return git("config", "-f", str(file), "--type=path", "core.hooksPath", check=False)
    return "" if FIXED in includes(root) else None


def includes(root):
    return git("-C", str(root), "config", "--local", "--get-all", "include.path", check=False).splitlines()


def call(words):
    return f"python3 {program('issue_number.py')} {words}"


def folder_gap(root):
    """The sign that git does not give; "" when the folder is there, or when nobody switched the hooks on."""
    path = path_that_counts(root)
    folder = Path(root) / path  # a whole path stays as it is
    if not path or folder.is_dir():
        return ""
    todo = f"run {call('setup')}"
    if fixed_path(root) is not None:
        todo = f"make the folder again as config/scripts/README.md says, then run {call('lock-on FOLDER')}"
    return f"the folder of the hooks, {folder}, is missing, so git runs no hook and nothing is checked: {todo}"


def hooks_gap(folder):
    gone = [name for name in HOOKS if not os.access(folder / name, os.X_OK)]
    return f"git cannot start these hooks in {folder}: {', '.join(gone)}" if gone else ""


def parts_gap(folder):
    """What a folder of hooks does not have: a hook that git can start, or the program beside them."""
    if gap := hooks_gap(folder):
        return gap
    beside = folder.parents[1] / "config/scripts/issue_number.py"
    return "" if beside.is_file() else f"the hooks in {folder} cannot check the number, because {beside} is missing"


def lock_gap(root):
    """Why git runs no hook here, or not the right ones."""
    path, fixed = path_that_counts(root), fixed_path(root)
    if fixed == "":
        return f"this computer has a fixed folder of hooks, but {fixed_file(root)} does not name it: run {call('lock-on FOLDER')}"
    if fixed and path != fixed:
        again = call(f"lock-on {shlex.quote(str(Path(fixed).parents[1]))}")
        return (
            f"git takes its hooks from {path or 'nowhere'} and not from the fixed folder {fixed}: run {again}; "
            "git config --show-origin core.hooksPath shows which file says it"
        )
    if not path:
        return f"the hooks are not switched on here, so git runs no hook: run {call('setup')}"
    return folder_gap(root) or parts_gap(Path(root) / path)


def top():
    return git("rev-parse", "--show-toplevel")


def lock():
    if os.environ.get("GITHUB_ACTIONS"):
        return []  # GitHub asks the checks itself
    gap = lock_gap(top())
    return [gap] if gap else []


def setup():
    """A fixed folder for the whole computer stays; otherwise the hooks of this folder. It always says what it did."""
    root = top()
    path = path_that_counts(root)
    local = git("config", "--local", "--type=path", "core.hooksPath", check=False)
    fixed = fixed_path(root) is not None
    if fixed or os.path.isabs(local) and local == path:
        gap = lock_gap(root)
        if gap and fixed:
            return [f"{gap}. Nothing was changed"]
        if not gap:
            print(f"The hooks stay those of the fixed folder {path}.")
            return []
        print(f"ATTENTION: {gap}. Perhaps git ran no hook here for some time.")
    git("config", "--local", "core.hooksPath", OF_BRANCH)
    if (path := path_that_counts(root)) != OF_BRANCH:
        return [f"another setting of git wins: it takes its hooks from {path}; git config --show-origin core.hooksPath"]
    if gap := lock_gap(root):
        return [gap]
    print(f"The hooks of this folder are switched on: core.hooksPath is now {OF_BRANCH}.")
    return []


def take_out(root):
    """Our line goes out of .git/config, every other one stays."""
    if FIXED in includes(root):
        git("-C", str(root), "config", "--local", "--fixed-value", "--unset-all", "include.path", FIXED)


def put_last(root):
    """Our line stands at the end of .git/config. git would put it beside an older include, perhaps before core.hooksPath.
    config.lock is git's own sign that somebody writes: when it is there, nothing is changed."""
    take_out(root)
    config = fixed_file(root).with_name("config")
    busy = config.with_name("config.lock")
    with busy.open("xb") as new:
        try:
            old = config.read_bytes()
            new.write(old + (b"" if old.endswith(b"\n") else b"\n") + f"[include]\n\tpath = {FIXED}\n".encode())
            new.flush()
            shutil.copymode(config, busy)
            busy.replace(config)
        except BaseException:
            busy.unlink(missing_ok=True)
            raise


def lock_on(folder):
    root, hooks = top(), Path(folder).resolve() / OF_BRANCH
    if gap := parts_gap(hooks):
        return [f"{gap}. Nothing was changed"]
    git("config", "-f", str(fixed_file(root)), "core.hooksPath", str(hooks))
    if path_that_counts(root) != str(hooks):
        put_last(root)
    if gap := lock_gap(root):
        return [gap]
    print(f"Every branch and work tree of this computer takes its hooks from {hooks} now.")
    return []


def lock_off():
    root = top()
    if fixed_path(root) is None:
        print(f"There is no fixed folder here; git takes its hooks from {path_that_counts(root) or 'nowhere'}.")
        return []
    take_out(root)
    fixed_file(root).unlink(missing_ok=True)
    print(f"The fixed folder is switched off; git takes its hooks from {path_that_counts(root) or 'nowhere'} now.")
    return []


def main(argv):
    found = {
        "commit": lambda: commit(argv[1]),
        "push": lambda: push(argv[1], sys.stdin),
        "refs": lambda: refs(sys.stdin),
        "setup": setup,
        "lock": lock,
        "lock-on": lambda: lock_on(argv[1]),
        "lock-off": lock_off,
    }[argv[0]]()
    for one in found:
        print(f"BLOCKED - {one}.", file=sys.stderr)
    if found and argv[0] in ("commit", "push", "refs"):
        print(
            f"No issue yet? python3 {program('check_change.py')} --form > tmp/issue.md, fill it in, "
            'gh issue create --title "..." --body-file tmp/issue.md; the Developer approves it, then the work begins.',
            file=sys.stderr,
        )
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
