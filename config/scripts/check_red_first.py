"""A repair is only a repair when its test was red before: runs the tests of each fix commit on the code before it.

Usage: check_red_first.py --base origin/feat --kind python    the tests of the engine, the tools and the records
       check_red_first.py --base origin/feat --kind app       the tests of the app (flutter)
exit 1: a fix whose changed tests are all green on the old code, or a fix without a test. The same tests must be green on
the fix itself, or on the newest commit, in the same clean copy: a test that stays red shows no mistake. Commits
that are older than this program are not judged. The old code is read in a clone of its own; the project folder is not
touched.
"""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ME = "config/scripts/check_red_first.py"
CODE = ("apps/", "db/on-device/", "config/", "contracts/", "tools/", ".github/workflows/")
TESTS = {"python": ("apps/backend/tests/", "tests/"), "app": ("apps/frontend/test/",)}
NAMES = {"python": re.compile(r"(^|/)test_[^/]*\.py$"), "app": re.compile(r"_test\.dart$")}
RED = {
    "python": {1, 2},
    "app": {1},
}  # pytest: 1 a test failed, 2 it could not start, because what it asks for is missing
LONGEST = 420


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


def result(root, commit, kind, tests):
    """The tests of the fix, on the code before it and on its own: "red before", "green before" or "red after".
    A test that was wrong itself is judged as a later commit mended it: red on the old code, green on the newest."""
    with tempfile.TemporaryDirectory(prefix="red-") as place:
        old = Path(place) / "old"
        git(root, "clone", "--quiet", "--no-checkout", str(root), str(old))

        def is_red():
            call, folder = command(kind, [t for t in tests if (old / t).exists()] or tests)
            done = subprocess.run(call, cwd=old / folder, capture_output=True, text=True, timeout=LONGEST, check=False)
            if done.returncode not in RED[kind] | {0}:
                raise SystemExit(
                    f"{' '.join(call[:4])} ended with {done.returncode}:\n{done.stdout[-1500:]}{done.stderr[-1500:]}"
                )
            return done.returncode != 0

        for fixed in dict.fromkeys((commit, git(root, "rev-parse", "HEAD").strip())):
            git(old, "checkout", "--quiet", "--force", "--detach", f"{commit}^")
            folders = [f for f in TESTS[kind] if git(old, "ls-tree", "--name-only", fixed, f)]
            git(old, "checkout", "--quiet", fixed, "--", *folders)
            if not is_red():
                return "green before"
            git(old, "checkout", "--quiet", "--force", "--detach", fixed)
            if not is_red():
                return "red before"
        return "red after"


def problems(root, base, kind):
    out = []
    for commit, _ in fixes(root, base):
        where = f"{commit[:9]} {git(root, 'log', '-1', '--format=%s', commit).strip()}"
        own = tests_in(root, commit, kind)
        if not any(tests_in(root, commit, one) for one in TESTS):
            out.append(f"{where}: a repair brings the test that shows the mistake")
        elif own:
            said = result(root, commit, kind, own)
            if said == "green before":
                out.append(f"{where}: green on the old code too, so they do not show the mistake: {', '.join(own)}")
            elif said == "red after":
                out.append(f"{where}: red on the repaired code too, so red proves nothing: {', '.join(own)}")
            else:
                print(f"red before and green after, as it must be: {where}")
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
