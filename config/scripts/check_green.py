"""The second look before a release: is every check of every change since the last release green?

Needed are the checks that the rule of feat asks for (docs/source-policy.json). Every other check that ran, such as
the journeys on the emulator, must be green too. For each check the newest change that ran it counts, because feat only
takes a change that holds all the earlier ones. A check that still runs is waited for.

Usage: python3 config/scripts/check_green.py --repo OWNER/NAME [--wait MINUTES]     exit 1: no release
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE = "chore(release):"
GREEN = ("success", "neutral")


def needed(policy):
    """The names of the checks that GitHub asks for before a merge into feat."""
    return [
        one["context"]
        for ruleset in policy["settings_on_github"]["rulesets"]
        if ruleset["conditions"]["ref_name"]["include"] == ["refs/heads/feat"]
        for rule in ruleset["rules"]
        if rule["type"] == "required_status_checks"
        for one in rule["parameters"]["required_status_checks"]
    ]


def since_release(log):
    """The commits of feat after the last release, the newest first."""
    out = []
    for line in log.splitlines():
        commit, _, subject = line.partition(" ")
        if subject.startswith(RELEASE):
            break
        out.append(commit)
    return out


def problems(changes, names):
    """What stops the release, and what still runs. A change is its name and its check runs; the newest comes first."""
    found = {}
    for change, runs in changes:
        newest = {}
        for run in sorted(runs, key=lambda one: one["id"]):
            if run["conclusion"] != "skipped":
                newest[run["name"]] = run
        for name, run in newest.items():
            found.setdefault(name, (change, run))
    first = changes[0][0] if changes else "feat"
    bad = [f"{name}: missing in {first}" for name in names if name not in found]
    waiting = []
    for name, (change, run) in found.items():
        if run["status"] != "completed":
            waiting.append(f"{name} in {change}")
        elif run["conclusion"] not in GREEN:
            bad.append(f"{name}: {run['conclusion']} in {change}")
    return sorted(bad), sorted(waiting)


def api(path):
    out = subprocess.run(["gh", "api", "--paginate", "--slurp", path], capture_output=True, text=True, check=False)
    if out.returncode:
        raise LookupError(f"{path}: {out.stderr.strip()}")
    return json.loads(out.stdout)


def change_of(repo, commit):
    """The pull request that brought this commit into feat, with the check runs of its last commit."""
    merged = [
        one
        for page in api(f"repos/{repo}/commits/{commit}/pulls")
        for one in page
        if one["merge_commit_sha"] == commit and one["base"]["ref"] == "feat"
    ]
    if not merged:
        return f"commit {commit[:9]}, which came without a pull request", []
    pages = api(f"repos/{repo}/commits/{merged[0]['head']['sha']}/check-runs?per_page=100")
    return f"pull request {merged[0]['number']}", [run for page in pages for run in page["check_runs"]]


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--repo", required=True)
    args.add_argument("--wait", type=int, default=0)
    given = args.parse_args()
    names = needed(json.loads((ROOT / "docs/source-policy.json").read_text(encoding="utf-8")))
    log = subprocess.run(
        ["git", "log", "--first-parent", "--format=%H %s"], capture_output=True, text=True, check=True, cwd=ROOT
    ).stdout
    commits, end = since_release(log), time.monotonic() + given.wait * 60
    while True:
        try:
            bad, waiting = problems([change_of(given.repo, one) for one in commits], names)
        except LookupError as error:
            bad, waiting = [f"GitHub gave no answer: {error}"], []
        if bad or not waiting or time.monotonic() > end:
            break
        print("still running:", ", ".join(waiting), flush=True)
        time.sleep(60)
    for one in bad:
        print("RED", one)
    for one in waiting:
        print("NOT FINISHED", one)
    print(
        f"checks before the release: {len(commits)} change(s), {len(names)} needed checks, {len(bad) + len(waiting)} problem(s)"
    )
    return 1 if bad or waiting or not names else 0


if __name__ == "__main__":
    sys.exit(main())
