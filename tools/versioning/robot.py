#!/usr/bin/env python3
"""The version robot brings its release into feat like everybody else: by a pull request whose checks are green.

Used by release.yml when the repository variable RELEASE_BY_PULL_REQUEST is true. Nobody has to trust the robot: version-check
and tracking-check make the same release again from feat (release.py --is-release) and compare every file.

The first commit is empty, because a pull request opened with the token of a job starts no checks; the second one is pushed
with the key of the robot, and that push starts them. The merge goes through only when every asked check is green.
If it cannot be merged, the pull request is closed, nothing is tagged, and the next run of release.yml tries it anew.

Usage: robot.py --notes FILE [--branch feat] [--minutes 90]     exit 1: no release
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RELEASE = Path(__file__).with_name("release.py")
TEXT = """The next version, written by the version program (tools/versioning/release.py). No person and no AI wrote these files:
the checks make the same release again and compare every file.

AI tools: none

{notes}"""


def run(*command, check=True):
    out = subprocess.run(command, capture_output=True, text=True)
    if check and out.returncode:
        raise SystemExit(f"{' '.join(command[:4])} failed: {out.stderr.strip() or out.stdout.strip()}")
    return out.stdout.strip()


def decide(view, checks, waited_after_green):
    """merge, wait, or why it stops. view: the pull request; checks: only the asked ones; the last one in minutes."""
    red = sorted(one["name"] for one in checks if one["bucket"] in ("fail", "cancel"))
    if red:
        return f"these checks are red: {', '.join(red)}"
    if view["state"] != "OPEN":
        return f"the pull request is {view['state'].lower()}"
    if view["mergeStateStatus"] in ("BEHIND", "DIRTY"):
        return "feat moved on; the next run makes the release anew"
    if view["mergeStateStatus"] in ("CLEAN", "UNSTABLE", "HAS_HOOKS"):
        return "merge"
    if checks and all(one["bucket"] in ("pass", "skipping") for one in checks) and waited_after_green >= 10:
        return "every check is green, but GitHub does not let it in: look at the rules of the branch"
    return "wait"


def wait_and_merge(number, head, title, minutes):
    end, green_since = time.monotonic() + minutes * 60, None
    while time.monotonic() < end:
        view = json.loads(run("gh", "pr", "view", number, "--json", "state,mergeStateStatus"))
        checks = json.loads(run("gh", "pr", "checks", number, "--required", "--json", "name,bucket", check=False) or "[]")
        green = checks and all(one["bucket"] in ("pass", "skipping") for one in checks)
        green_since = (green_since or time.monotonic()) if green else None
        what = decide(view, checks, (time.monotonic() - green_since) / 60 if green_since else 0)
        if what == "merge":
            run("gh", "pr", "merge", number, "--merge", "--match-head-commit", head, "--subject", title, "--body", "")
            return
        if what != "wait":
            raise SystemExit(what)
        time.sleep(30)
    raise SystemExit(f"the checks did not finish in {minutes} minutes")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--notes", required=True)
    args.add_argument("--branch", default="feat")
    args.add_argument("--minutes", type=int, default=90)
    given = args.parse_args()
    ours = f"version-robot-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    run("git", "switch", "-c", ours)
    run("git", "commit", "--allow-empty", "-m", "chore(release): begin")
    begin = run("git", "rev-parse", "HEAD")
    print(run(sys.executable, "-B", str(RELEASE), "--apply", "--since-release", "--no-tag", "--notes-file", given.notes))
    head = run("git", "rev-parse", "HEAD")
    if head == begin:
        print("no release this time")
        return 0
    title = run("git", "log", "-1", "--format=%s")
    tag = title.removeprefix("chore(release): ")
    notes = Path(given.notes)
    if not notes.is_file():
        raise SystemExit("the version program wrote no notes, so there is no version")
    text = notes.with_name("pull.md")
    text.write_text(TEXT.format(notes=notes.read_text(encoding="utf-8")), encoding="utf-8")
    run("git", "push", "origin", f"{begin}:refs/heads/{ours}")
    number = run("gh", "pr", "create", "--base", given.branch, "--head", ours, "--title", title, "--body-file", str(text)).rpartition("/")[2]
    try:
        run("git", "push", "origin", f"{head}:refs/heads/{ours}")   # with the key: this push starts the checks
        wait_and_merge(number, head, title, given.minutes)
    except SystemExit:
        run("gh", "pr", "close", number, "--delete-branch", check=False)
        raise
    merged = json.loads(run("gh", "pr", "view", number, "--json", "mergeCommit"))["mergeCommit"]["oid"]
    run("git", "fetch", "origin", given.branch)
    if run("git", "rev-parse", f"{merged}^{{tree}}") != run("git", "rev-parse", f"{head}^{{tree}}"):
        raise SystemExit(f"{merged} does not hold exactly the release; nothing was tagged")
    run("git", "tag", "-a", tag, merged, "-m", f"{tag}\n\n{notes.read_text(encoding='utf-8')}")
    run("git", "push", "origin", f"refs/tags/{tag}")
    notes.with_name("tag.txt").write_text(tag, encoding="utf-8")
    print(f"pull request {number} merged, tag {tag} made")
    return 0


if __name__ == "__main__":
    sys.exit(main())
