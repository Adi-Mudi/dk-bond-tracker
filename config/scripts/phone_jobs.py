"""The two ends of the phone tests on GitHub (.github/workflows/journey-tests.yml, issue 705).

Usage: phone_jobs.py needed    the first job: prints phones=yes or phones=no for the newest commit, which is the merge of the
                               pull request; "no" only when every changed file is a document that no app holds and no build reads,
                               compared with the base and with the newest feat: the base can be a branch with a red app, and
                               a pull request that gets the base feat later keeps its green.
                               A run that a person started always needs the phones
       phone_jobs.py green     the last job, journeys-green: reads from NEEDS how every other job ended
exit 1: a phone job is red, ended, skipped by mistake or missing. In doubt the phones run, and in doubt it is red.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECIDES = "changed"  # the job that runs "needed"
DOCUMENTS = ("docs/", "design/", "contracts/", "legacy/", "tools/workshop-kit/")
READ_BY_THE_BUILD = (
    "docs/stack/stack-register.json",
    "design/nfr/nfr-design.json",
)  # check_built_app.py compares the app with them

# the repository is public, so no login is needed
FETCH = ("git", "-c", "credential.helper=", "fetch", "--quiet", "--no-tags", "--depth=1", "origin", "refs/heads/feat")


def is_document(name):
    return name not in READ_BY_THE_BUILD and (name.startswith(DOCUMENTS) or ("/" not in name and name.endswith(".md")))


def phones(names):
    """Do the phones run for these changed files? Without a list nobody knows, so they run."""
    return not names or not all(map(is_document, names))


def changed(root=ROOT, since="HEAD^1"):
    """The files that are other than in this commit, the base of the pull request. A file that moved stands here twice."""
    said = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", since, "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [one for one in said.stdout.split("\0") if one]


def needed(root=ROOT):
    """More than documents against the base, or against the newest feat? When feat does not come, nobody knows, so yes."""
    for since in ("HEAD^1", "FETCH_HEAD"):
        try:
            if since == "FETCH_HEAD":
                subprocess.run(FETCH, cwd=root, timeout=120, check=True, stdin=subprocess.DEVNULL)
            names = changed(root, since)
        except (subprocess.SubprocessError, OSError) as fault:
            print(f"{since}: {fault}", file=sys.stderr)
            return True
        print(f"--- changed since {since}", *names, sep="\n", file=sys.stderr)
        if phones(names):
            return True
    return False


def problems(needs):
    """What stops the merge. needs: {job: {"result": ..., "outputs": {...}}}, as GitHub tells it."""
    jobs = {name: one.get("result") or "no result" for name, one in needs.items()}
    decided = jobs.pop(DECIDES, "missing")
    if decided != "success":
        return [f"{DECIDES}: {decided}, so nobody knows whether the phones had to run"]
    answer = needs[DECIDES].get("outputs", {}).get("phones")
    if answer not in ("yes", "no"):
        return [f"{DECIDES}: it did not say whether the phones had to run"]
    if not jobs:
        return ["no phone job is named"]
    wanted = "success" if answer == "yes" else "skipped"
    return [f"{name}: {result}, not {wanted}" for name, result in jobs.items() if result != wanted]


def main(args):
    if args == ["needed"]:
        yes = os.environ.get("GITHUB_EVENT_NAME") != "pull_request" or needed()
        print(f"phones={'yes' if yes else 'no'}")
        return 0
    if args == ["green"]:
        needs = json.loads(os.environ["NEEDS"])
        for name, one in needs.items():
            print(f"{name}: {one.get('result')}")
        bad = problems(needs)
        print(*(f"RED {one}" for one in bad), sep="\n")
        if not bad:
            only = needs[DECIDES]["outputs"]["phones"] == "no"
            print("green: only documents changed, no phone was needed" if only else "green: every phone job passed")
        return bool(bad)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
