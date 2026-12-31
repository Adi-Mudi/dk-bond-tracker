#!/usr/bin/env python3
"""The version robot brings its release into feat like everybody else: by a pull request whose checks are green.

Used by release.yml when the repository variable RELEASE_BY_PULL_REQUEST is true. Nobody has to trust the robot: version-check
and tracking-check make the same release again from feat (release.py --is-release) and compare every file.

Every run first finishes what an earlier one left: a version that stands in feat without its tag or its draft release gets
them, and an old pull request of the robot is closed. So a stop at any place loses no version and gives no number twice.
Only a version that this program made gets a tag, because a tag can never be deleted: the robot is its author, the program
of the state before it makes the same number and the same files, and its asked checks are green. In doubt: red, no tag.
Then the new release: the first commit is empty, because a pull request opened with the token of a job starts no checks;
the second one is pushed with the key of the robot, and that push starts them. It goes in only when every asked check is
green. When feat moved on, the next run makes the release anew, and this one ends without a fault.

Usage: robot.py --records FILE [--minutes 90]     finish, then the new release by pull request
       robot.py --finish                          only finish (the direct way does this first too)
exit 1: something needs a person. In GITHUB_OUTPUT: newest=true when this run stands on the newest commit of feat
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "config/scripts")]
import check_green  # noqa: E402
import release  # noqa: E402

FEAT = "origin/feat"
NAME = "version-robot-"
ROBOT = "41898282+github-actions[bot]@users.noreply.github.com"   # release.yml signs its commits with it
POLICY = HERE.parents[1] / "docs/source-policy.json"
RECORDS = HERE.parents[1] / "config/scripts/check_records.py"
TEXT = """The next version, written by the version program (tools/versioning/release.py). No person and no AI wrote these files:
the checks make the same release again and compare every file.

AI tools: none

{notes}"""


def run(*command, check=True):
    out = subprocess.run(command, capture_output=True, text=True)
    if check and out.returncode:
        raise SystemExit(f"{' '.join(command[:4])} failed: {out.stderr.strip() or out.stdout.strip()}")
    return out.stdout.strip()


def ask(*command):
    """The answer of GitHub, or None when it gave none; then the robot asks again later."""
    try:
        return json.loads(run("gh", *command, check=False) or "null")
    except json.JSONDecodeError:
        return None


def doubts(commit):
    """Why this version commit of feat was not surely made by the version program; empty: it was."""
    parents = run("git", "log", "-1", "--format=%P", commit).split()
    made = parents[1] if len(parents) == 2 else commit
    if len(parents) not in (1, 2):
        return ["it is no commit of a release"]
    out = []
    if run("git", "log", "-1", "--format=%ae", made) != ROBOT:
        out.append("its author is not the robot")
    if not release.is_release(parents[0], commit):
        out.append("the version program makes another number or other files from the state before it")
    if made != commit:   # the direct way pushes its commit itself: there the change before it was looked at (check_green.py)
        names = check_green.needed(json.loads(POLICY.read_text(encoding="utf-8")))
        pages = ask("api", "--paginate", "--slurp", f"repos/{{owner}}/{{repo}}/commits/{made}/check-runs?per_page=100") or []
        runs = [one for page in pages for one in page["check_runs"] if one["name"] in names]
        runs = [{**one, "conclusion": "neutral"} if one["conclusion"] == "skipped" else one for one in runs]   # as GitHub counts it
        bad, waiting = check_green.problems([(made[:9], runs)], names)
        out += bad + [f"{one}: not finished" for one in waiting]
    return out


def finish(folder, records=None):
    """The newest version of feat has its tag and its draft release, whoever merged it and wherever the robot stopped."""
    run("git", "fetch", "--tags", "origin", "+refs/heads/feat:refs/remotes/origin/feat")
    commit, tag = release.last_release(FEAT)
    if not tag:
        return
    text = release.version_at(commit)[1]
    tagged = bool(run("git", "for-each-ref", f"refs/tags/{tag}"))
    if not tagged and (why := doubts(commit)):
        raise SystemExit(f"NO TAG: {commit[:9]} brought the version {tag} into {release.CHANGELOG}, but {'; '.join(why)}. "
                         "A person looks: take the line back by a pull request, or repair the check and run this again")
    if not tagged:
        run("git", "tag", "-a", tag, commit, "-m", f"{tag}\n\n{text}")
        run("git", "push", "origin", f"refs/tags/{tag}")
        print(f"tag {tag} made on {commit[:9]}")
    if tag in run("gh", "api", "--paginate", "repos/{owner}/{repo}/releases?per_page=100", "--jq", ".[].tag_name").splitlines():
        return
    if not records:   # an earlier run made this version, so its list is written again
        records = Path(folder) / "records-of-the-version.md"
        run(sys.executable, "-B", str(RECORDS), "--release", "--until", f"{commit}^1", "--write", str(records), check=False)
    notes = Path(folder) / "release-text.md"
    listed = Path(records).read_text(encoding="utf-8") if Path(records).is_file() else ""
    notes.write_text(f"{text}\n\n{listed}", encoding="utf-8")
    # a draft: releases are immutable once published (GitHub setting), so app-release.yml adds the app and publishes it.
    # A version that ships no app stays a draft on purpose: its tag and CHANGELOG entry are the record.
    run("gh", "release", "create", tag, "--draft", "--verify-tag", "--title", tag, "--notes-file", str(notes))
    print(f"draft release {tag} made")


def decide(view, checks, waited_after_green):
    """merged, merge, moved, wait, or why it stops. view: the pull request; checks: the asked ones; the last one in minutes."""
    red = sorted(one["name"] for one in checks if one["bucket"] in ("fail", "cancel"))
    if view["state"] == "MERGED":   # by a person, or our own merge whose answer got lost
        return "merged"
    if view["state"] != "OPEN":
        return "a person closed the pull request"
    if view["mergeStateStatus"] in ("BEHIND", "DIRTY"):
        return "moved"
    if red:
        return f"these checks are red: {', '.join(red)}"
    if view["mergeStateStatus"] in ("CLEAN", "UNSTABLE", "HAS_HOOKS"):
        return "merge"
    if checks and all(one["bucket"] in ("pass", "skipping") for one in checks) and waited_after_green >= 10:
        return "every check is green, but GitHub does not let it in: look at the rules of the branch"
    return "wait"


def wait_and_merge(number, head, title, minutes, pause=30):
    """merged or moved; anything else stops the robot. An error of the merge command is no answer: the next look tells."""
    end, green_since = time.monotonic() + minutes * 60, None
    while time.monotonic() < end:
        view = ask("pr", "view", number, "--json", "state,mergeStateStatus")
        checks = ask("pr", "checks", number, "--required", "--json", "name,bucket") or []
        green = checks and all(one["bucket"] in ("pass", "skipping") for one in checks)
        green_since = (green_since or time.monotonic()) if green else None
        what = decide(view, checks, (time.monotonic() - green_since) / 60 if green_since else 0) if view else "wait"
        if what in ("merged", "moved"):
            return what
        if what == "merge":
            run("gh", "pr", "merge", number, "--merge", "--match-head-commit", head, "--subject", title, "--body", "", check=False)
        elif what != "wait":
            raise SystemExit(what)
        time.sleep(2 if what == "merge" and pause else pause)
    raise SystemExit(f"the checks did not finish in {minutes} minutes")


def close_old():
    for one in json.loads(run("gh", "pr", "list", "--state", "open", "--base", "feat", "--json", "number,headRefName,isCrossRepository")):
        if one["headRefName"].startswith(NAME) and not one["isCrossRepository"]:
            run("gh", "pr", "close", str(one["number"]), "--delete-branch", check=False)


def newest():
    same = run("git", "rev-parse", "HEAD") == run("git", "rev-parse", FEAT)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"newest={str(same).lower()}\n")
    if not same:
        print("feat is newer than this run; the run of its newest change makes the release")
    return same


def new_release(folder, minutes, pause=30):
    """True when a release was merged."""
    close_old()
    ours = f"{NAME}{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    run("git", "switch", "-c", ours)
    run("git", "commit", "--allow-empty", "-m", "chore(release): begin")
    begin = run("git", "rev-parse", "HEAD")
    print(run(sys.executable, "-B", str(HERE / "release.py"), "--apply", "--since-release", "--no-tag"))
    head = run("git", "rev-parse", "HEAD")
    title = run("git", "log", "-1", "--format=%s")
    if head == begin or " finalize " in title:
        print("no new version this time")
        return False
    text = Path(folder) / "pull.md"
    text.write_text(TEXT.format(notes=release.version_at(head)[1]), encoding="utf-8")
    run("git", "push", "origin", f"{begin}:refs/heads/{ours}")
    number = run("gh", "pr", "create", "--base", "feat", "--head", ours, "--title", title, "--body-file", str(text)).rpartition("/")[2]
    try:
        run("git", "push", "origin", f"{head}:refs/heads/{ours}")   # with the key: this push starts the checks
        what = wait_and_merge(number, head, title, minutes, pause)
    except SystemExit:
        run("gh", "pr", "close", number, "--delete-branch", check=False)
        raise
    if what == "moved":
        run("gh", "pr", "close", number, "--delete-branch", check=False)
        print("feat moved on; its next run makes the release anew")
    return what == "merged"


def main(argv=None):
    args = argparse.ArgumentParser()
    args.add_argument("--records")
    args.add_argument("--finish", action="store_true")
    args.add_argument("--minutes", type=int, default=90)
    given = args.parse_args(argv)
    with tempfile.TemporaryDirectory() as folder:
        finish(folder)
        if newest() and not given.finish and new_release(folder, given.minutes):
            finish(folder, given.records)
    return 0


if __name__ == "__main__":
    sys.exit(main())
