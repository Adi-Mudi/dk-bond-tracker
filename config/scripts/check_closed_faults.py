"""The faults closed before the rule of 2026-12-30 name their repair and its test (docs/build/closed-faults.json).

Usage: check_closed_faults.py            asks Git: each commit is in our history, names its pull request or issue, and holds the test
       check_closed_faults.py --github   asks GitHub too: a closed task has a type, a fault stands here, its task names the repair
       check_closed_faults.py --words N  prints the words for the task N
exit 1: something is missing. It only reads. Newer faults are looked at by check_change.py --after.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_change import FIRST, REPO, ROOT, pages

RECORD = "docs/build/closed-faults.json"
LABEL = "type:bug"


def git(*args):
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def fault_gaps(one, ask=git):
    """What Git does not prove of one fault."""
    out, number, repair, test = [], one["issue"], one["repair"], one["test"]
    for what, commit in (("repair", repair["commit"]), ("test", test and test["file"].split(":")[0])):
        if commit and ask("merge-base", "--is-ancestor", commit, "HEAD") is None:
            out.append(f"#{number}: the commit {commit} of the {what} is not in our history")
    if out:
        return out
    said = ask("log", "--format=%B", f"{repair['commit']}^1..{repair['commit']}") or ""
    if not any(re.search(rf"#{n}\b", said) for n in (number, repair["pull"]) if n) and not one["note"]:
        out.append(
            f"#{number}: {repair['commit']} names neither the issue nor the pull request, and no note says how we know"
        )
    if test and test["name"] not in (ask("show", test["file"]) or ""):
        out.append(f"#{number}: {test['file']} has no test {test['name']!r}")
    if (missing := lacks(one)) and not one["note"]:
        out.append(f"#{number}: no {' and no '.join(missing)}, and no note says why")
    if test and not test["file"].startswith(repair["commit"]) and not one["note"]:
        out.append(f"#{number}: the test is of another commit than the repair, and no note says so")
    return out


def lacks(one):
    """What an open place does not have."""
    return [name for name, there in (("pull request", one["repair"]["pull"]), ("test", one["test"])) if not there]


def words(one):
    """The text for the task on GitHub."""
    pull = f", pull request #{one['repair']['pull']}" if one["repair"]["pull"] else ""
    commit, _, path = one["test"]["file"].partition(":") if one["test"] else ("", "", "")
    test = f'`{path}`, "{one["test"]["name"]}" (commit {commit})' if path else "none"
    return f"Repair: commit {one['repair']['commit']}{pull}\nTest: {test}" + (
        f"\nNote: {one['note']}" if one["note"] else ""
    )


def github_gaps(faults, tasks, said):
    """tasks: number -> labels of each closed old task on GitHub; said: number -> all texts of its task."""
    closed = [number for number, labels in tasks.items() if LABEL in labels]
    untyped = [number for number, labels in tasks.items() if not any(one.startswith("type:") for one in labels)]
    known = {one["issue"]: one for one in faults}
    out = [f"#{number}: a closed fault that is not in {RECORD}" for number in sorted(set(closed) - set(known))]
    out += [f"#{number}: a closed task without a type, so nobody knows if it was a fault" for number in sorted(untyped)]
    return out + [
        f"#{number}: its task does not name the repair {one['repair']['commit']} and its test"
        for number, one in known.items()
        if words(one) not in said(number)
    ]


def texts_of(number):
    return "\n".join(
        (one["body"] or "").replace("\r\n", "\n")
        for one in pages(f"repos/{REPO}/issues/{number}/comments?per_page=100")
    )


def closed_tasks():
    found = pages(f"repos/{REPO}/issues?state=closed&per_page=100")
    return {
        one["number"]: [label["name"] for label in one["labels"]]
        for one in found
        if "pull_request" not in one and one["number"] < FIRST and one["state_reason"] == "completed"
    }


def main(argv):
    faults = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))["faults"]
    if argv[:1] == ["--words"] and len(argv) == 2:
        print(*(words(one) for one in faults if str(one["issue"]) == argv[1]))
        return 0
    if argv not in ([], ["--github"]):
        print(__doc__)
        return 2
    found = [gap for one in faults for gap in fault_gaps(one)]
    if argv:
        found += github_gaps(faults, closed_tasks(), texts_of)
    print(*(f"ERROR {one}" for one in found), sep="\n", end="\n" if found else "")
    without = [f"#{one['issue']} (no {', no '.join(lacks(one))})" for one in faults if lacks(one)]
    print(f"closed faults: {len(faults)}, {len(found)} problem(s), {len(without)} open: {', '.join(without) or 'none'}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
