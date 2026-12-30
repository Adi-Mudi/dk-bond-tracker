"""The faults closed before the rule of 2026-12-30 name their repair and its test (docs/build/closed-faults.json).

Usage: check_closed_faults.py            asks Git: each commit is in our history, names its pull request or issue, and holds the test
       check_closed_faults.py --github   also asks GitHub: a closed fault missing here, or a task that does not name its repair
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
    if not test and not one["note"]:
        out.append(f"#{number}: no test, and no note says why")
    return out


def words(one):
    """The text for the task on GitHub."""
    pull = f", pull request #{one['repair']['pull']}" if one["repair"]["pull"] else ""
    commit, _, path = one["test"]["file"].partition(":") if one["test"] else ("", "", "")
    test = f'`{path}`, "{one["test"]["name"]}" (commit {commit})' if path else "none"
    return f"Repair: commit {one['repair']['commit']}{pull}\nTest: {test}" + (
        f"\nNote: {one['note']}" if one["note"] else ""
    )


def github_gaps(faults, closed, said):
    """closed: numbers of the closed old faults on GitHub; said: number -> all texts of its task."""
    known = {one["issue"]: one for one in faults}
    out = [f"#{number}: a closed fault that is not in {RECORD}" for number in sorted(set(closed) - set(known))]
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


def closed_faults():
    found = pages(f"repos/{REPO}/issues?state=closed&labels={LABEL}&per_page=100")
    return [
        one["number"]
        for one in found
        if "pull_request" not in one and one["number"] < FIRST and one["state_reason"] == "completed"
    ]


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
        found += github_gaps(faults, closed_faults(), texts_of)
    print(*(f"ERROR {one}" for one in found), sep="\n", end="\n" if found else "")
    without = [f"#{one['issue']}" for one in faults if not one["test"]]
    print(
        f"closed faults: {len(faults)}, {len(found)} problem(s), without a test (open): {', '.join(without) or 'none'}"
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
