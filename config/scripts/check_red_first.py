"""A repair is only a repair when its test was red before: runs the tests of each fix commit on the code before it.

Usage: check_red_first.py --base origin/feat --kind python    the tests of the engine, the tools and the records
       check_red_first.py --base origin/feat --kind app       the tests of the app (flutter)
exit 1: a fix whose changed tests are all green on the old code, or a fix without a test. The same tests must be green on
the fix itself in the same clean copy: a test that stays red shows no mistake. A later commit may mend a wrong Python test; the
mended test must be red before the fix and green on the fix itself, never only on the newest code. Not judged: commits
that are older than this program, and the pushed ones that the Developer named in docs/build/pushed-repairs.json. The old code is read
in a clone of its own; the project folder is not touched.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ME = "config/scripts/check_red_first.py"
EXCUSED = "docs/build/pushed-repairs.json"
CODE = ("apps/", "db/on-device/", "config/", "contracts/", "tools/", ".github/workflows/")
TESTS = {"python": ("apps/backend/tests/", "tests/"), "app": ("apps/frontend/test/",)}
NAMES = {"python": re.compile(r"(^|/)test_[^/]*\.py$"), "app": re.compile(r"_test\.dart$")}
RED = {
    "python": {1, 2},
    "app": {1},
}  # pytest: 1 a test failed, 2 it could not start, because what it asks for is missing
LONGEST = 420
AT_ONCE = {"python": 2, "app": 1}  # each repair has its own clean copy; flutter needs the whole computer


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout


def all_tests():
    return tuple(folder for folders in TESTS.values() for folder in folders)


def fixes(root, base):
    """The fix commits since the base that change code, each with its changed files. The oldest comes first."""
    start = git(root, "log", "--diff-filter=A", "--format=%H", "--", ME).split()
    old = set(git(root, "rev-list", start[-1]).split()) if start else set()
    for commit in git(root, "rev-list", "--no-merges", "--reverse", f"{base}..HEAD").split():
        if commit in old or not re.match(r"fix\b", git(root, "log", "-1", "--format=%s", commit)):
            continue
        files = git(root, "show", "--name-only", "--format=", commit).split()
        if any(f.startswith(CODE) and not f.startswith(all_tests()) for f in files):
            yield commit, files


def tests_in(root, commit, kind):
    files = git(root, "show", "--name-only", "--diff-filter=d", "--format=", commit).split()
    return [f for f in files if f.startswith(TESTS[kind]) and NAMES[kind].search(f)]


def command(kind, tests):
    if kind == "python":
        return [sys.executable, "-B", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests], "."
    names = [t.removeprefix("apps/frontend/") for t in tests]
    return ["flutter", "test", "--exclude-tags", "pictures", *names], "apps/frontend"


def named_repairs(root):
    """The pushed repairs that the Developer excused by name: commit -> the checks that let it pass."""
    book = root / EXCUSED
    rows = json.loads(book.read_text(encoding="utf-8"))["commits"] if book.is_file() else []
    return {row["commit"]: row["checks"] for row in rows}


def names_in(texts):
    return set(re.findall(r"^\s*(?:async )?def (test_\w+)", "\n".join(texts), re.M))


def told(output):
    """Each test function in the summary of pytest: "red" when one of its cases failed, "green" when all passed."""
    out = {}
    for word, name in re.findall(r"^(PASSED|FAILED|ERROR) \S+?::(?:\w+::)*(\w+)", output, re.M):
        out[name] = "green" if word == "PASSED" and out.get(name) != "red" else "red"
    return out


class Copy:
    """A clean copy of the project: the code of one commit with the tests of another one."""

    def __init__(self, root, place, kind, tests):
        self.root, self.folder, self.kind, self.tests = root, Path(place) / "old", kind, tests
        git(root, "clone", "--quiet", "--no-checkout", str(root), str(self.folder))
        (self.folder / ".venv").symlink_to(sys.prefix)  # a test that starts the engine finds the Python of this check
        with (self.folder / ".git/info/exclude").open("a", encoding="utf-8") as out:
            out.write("\n.venv\n")

    def lay(self, code, tests_of):
        git(self.folder, "checkout", "--quiet", "--force", "--detach", code)
        if code != tests_of:
            folders = [f for f in TESTS[self.kind] if git(self.folder, "ls-tree", "--name-only", tests_of, f)]
            git(self.folder, "checkout", "--quiet", tests_of, "--", *folders)

    def run(self, *more):
        call, folder = command(self.kind, [t for t in self.tests if (self.folder / t).exists()] or self.tests)
        done = subprocess.run(
            [*call, *more], cwd=self.folder / folder, capture_output=True, text=True, timeout=LONGEST, check=False
        )
        if done.returncode not in RED[self.kind] | {0}:
            raise SystemExit(
                f"{' '.join(call[:4])} ended with {done.returncode}:\n{done.stdout[-1500:]}{done.stderr[-1500:]}"
            )
        return done.returncode != 0, done.stdout

    def is_red(self, code, tests_of):
        self.lay(code, tests_of)
        return self.run()[0]

    def each(self, code, tests_of):
        self.lay(code, tests_of)
        return told(self.run("--maxfail=0", "--tb=no", "-rfEp")[1])

    def names(self, commit, one):
        there = git(self.root, "ls-tree", "--name-only", commit, "--", one)
        return names_in([git(self.root, "show", f"{commit}:{one}")]) if there else set()


def shown(names, before, after):
    """The tests that show the mistake: red before the repair and green on it. No result at all: nothing could start."""
    return {one for one in names if before.get(one, "" if before else "red") == "red" and after.get(one) == "green"}


def mended(copy, commit):
    """A test that was wrong in its own commit, as a later commit wrote it: it must be green on the repair itself, and one
    test of the repair is red before it. Tests that the later commit added do not count, neither for nor against it.
    Only the files with a wrong test run again."""
    own = {one: copy.names(commit, one) for one in copy.tests}
    every = set().union(*own.values())
    before, after = copy.each(f"{commit}^", commit), copy.each(commit, commit)
    right = {name for name in every if after.get(name, "" if after else "red") != "red"}
    proof = shown(right, before, after)
    copy.tests = [one for one in own if own[one] - right]
    if not copy.tests:
        return False
    for later in git(copy.root, "rev-list", "--reverse", "--no-merges", f"{commit}..HEAD", "--", *copy.tests).split():
        names = set().union(*(own[one] & copy.names(later, one) for one in copy.tests))
        if not names:  # taken out is not mended
            continue
        after = copy.each(commit, later)
        if any(after.get(name, "" if after else "red") == "red" for name in names):
            continue
        if proof or shown(names, copy.each(f"{commit}^", later), after):
            return True
    return False


def result(root, commit, kind, tests):
    """The tests of the fix, on the code before it and on its own: "red before", "green before" or "red after".
    A test that was wrong itself may be mended by a later commit: it must be red before the repair and green on the repair
    itself, and the newest tests must be red on the old code and green on the newest."""
    head = git(root, "rev-parse", "HEAD").strip()
    with tempfile.TemporaryDirectory(prefix="red-") as place:
        copy = Copy(root, place, kind, tests)
        if not copy.is_red(f"{commit}^", commit):
            return "green before"
        if not copy.is_red(commit, commit):
            return "red before"
        if commit == head or kind != "python":  # a wrong test of the app is not mended later: write it right at once
            return "red after"
        if not copy.is_red(f"{commit}^", head):
            return "green before"
        if copy.is_red(head, head):
            return "red after"
        return "red before" if mended(copy, commit) else "red after"


def judged(root, commit, kind):
    """What is wrong with one repair, or nothing; the tests of the other kind are the work of the other run."""
    own = tests_in(root, commit, kind)
    if not any(tests_in(root, commit, one) for one in TESTS):
        return "a repair brings the test that shows the mistake"
    if not own:
        return None
    said = result(root, commit, kind, own)
    if said == "green before":
        return f"green on the old code too, so they do not show the mistake: {', '.join(own)}"
    if said == "red after":
        return f"red on the repaired code too, so red proves nothing: {', '.join(own)}"
    return ""


def problems(root, base, kind):
    out, excused = [], named_repairs(root)
    commits = [commit for commit, _ in fixes(root, base)]
    named = {commit for commit in commits if kind in excused.get(commit, [])}
    with ThreadPoolExecutor(AT_ONCE[kind]) as pool:
        said = pool.map(lambda commit: None if commit in named else judged(root, commit, kind), commits)
        for commit, wrong in zip(commits, said, strict=True):
            where = f"{commit[:9]} {git(root, 'log', '-1', '--format=%s', commit).strip()}"
            if commit in named:
                print(f"named by the Developer in {EXCUSED}: {where}", flush=True)
            elif wrong:
                out.append(f"{where}: {wrong}")
            elif wrong == "":
                print(f"red before and green after, as it must be: {where}", flush=True)
    return out


def main(argv):
    parser = argparse.ArgumentParser(description="The test of a repair was red before it.")
    parser.add_argument("--base", default="origin/feat")
    parser.add_argument("--kind", choices=sorted(TESTS), required=True)
    args = parser.parse_args(argv)
    found = problems(ROOT, args.base, args.kind)
    for one in found:
        print(f"ERROR {one}")
    print(f"red-first check: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
