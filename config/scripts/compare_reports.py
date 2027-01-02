"""What is other in the second of two kept test reports (the artifacts test-report-... of GitHub, issue 705)?

Usage: compare_reports.py <older test-report.json> <newer test-report.json>
It lists new, gone, newly red and newly skipped tests. exit 2: the two are not of the same check and Android version.
"""

import json
import sys
from pathlib import Path


def ends(made):
    """{test: how it ended}; of two tests with one name the worse end counts."""
    out = {}
    for state in ("passed", "skipped", "failed"):
        out |= {f"{file}: {name}": state for file, its in made["files"].items() for name in its[state]}
    return out


def differences(old, new):
    was, now = ends(old), ends(new)
    return {
        "new": sorted(now.keys() - was.keys()),
        "gone": sorted(was.keys() - now.keys()),
        "newly red": sorted(one for one in now if now[one] == "failed" and was.get(one) != "failed"),
        "newly skipped": sorted(one for one in now if now[one] == "skipped" and was.get(one) != "skipped"),
    }


def main(args):
    if len(args) != 2:
        print(__doc__)
        return 2
    old, new = (json.loads(Path(one).read_text(encoding="utf-8")) for one in args)
    who = [(one["check"], one["android"]) for one in (old, new)]
    if who[0] != who[1]:
        print(f"not the same check and Android version: {who[0]} and {who[1]}")
        return 2
    print(f"{old['check']}: commit {old['commit']} of {old['day']} and commit {new['commit']} of {new['day']}")
    for one in (one for one in (old, new) if one["broken"]):
        print(f"commit {one['commit']}: {one['broken']}")
    for what, names in differences(old, new).items():
        print(*(f"{what}: {name}" for name in names), sep="\n", end="\n" if names else "")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
