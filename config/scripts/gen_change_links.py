"""Writes docs/build/change-links.json: which issue, pull request and release belong to each number of the matrix,
and which release has the newest form of each test file (a merge needs green tests, so they passed in it).

Issues come from GitHub, pull requests and releases from the history of feat. docs/reviews/requirements/gen_traceability.py
fills the matrix from this file, so nobody types a link by hand.

Usage: gen_change_links.py            write the file, then run gen_traceability.py
       gen_change_links.py --late     exit 1 when a merge older than 2 days is not in the file yet
"""

import csv
import json
import re
import subprocess
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
FILE, MATRIX = "docs/build/change-links.json", "docs/planning/traceability-matrix.json"
BRANCH = "origin/feat"
NUMBER = re.compile(r"\b[A-Z]+(?:-[A-Z]+)*-[A-Z]?\d+\b")
ROW = re.compile(r"^### Row of the traceability matrix\s*\n+(.+)", re.M)
TESTS = re.compile(r"(?:^|/)(?:test|live)_[^/]*\.py$|_test\.dart$")
LATE = 2


def run(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=True).stdout


def merges(log):
    """The first-parent history, newest first, as (kind, text, day, commit): each pull request with its release."""
    release, out = None, []
    for line in log.splitlines():
        commit, day, subject = line.split("\t", 2)
        if found := re.match(r"chore\(release\): (\d+\.\d+\.\d+\S*)", subject):
            release = found[1]
        elif found := re.match(r"Merge pull request #(\d+)", subject):
            out.append({"pull_request": int(found[1]), "day": day, "release": release, "commit": commit})
    return out


def numbers(text, known):
    """Also the short list of a title: FEAT-010, 012, 014."""
    lists = re.findall(r"\b(FEAT-\d{3}(?:, (?:and )?\d{3})+)", text)
    return (set(NUMBER.findall(text)) | {f"FEAT-{n}" for one in lists for n in re.findall(r"\d{3}", one)}) & known


def links(pulls, issues, known):
    """number of the matrix -> its issues, open defects, newest pull request, release and day."""
    out = {}
    for issue in sorted(issues, key=lambda i: i["number"]):
        row = ROW.search(issue["body"] or "")
        for number in numbers(issue["title"] + " " + (row[1] if row else ""), known):
            one = out.setdefault(number, {})
            defect = "type:bug" in issue["labels"] or "Repair of a mistake" in (issue["body"] or "")
            if defect and issue["state"] == "open":
                one.setdefault("defects", []).append(issue["number"])
            elif not defect:
                one.setdefault("issues", []).append(issue["number"])
    for pull in reversed(pulls):  # the oldest first, so the newest stays
        for number in numbers(pull["text"], known):
            out.setdefault(number, {}).update({k: pull[k] for k in ("pull_request", "release", "day")})
    return dict(sorted(out.items()))


def released_tests(pulls, present):
    """test file -> the newest pull request that changed it, with its release and day."""
    out = {}
    for pull in reversed(pulls):
        for name in pull["files"] & present:
            if pull["release"]:
                out[name] = {k: pull[k] for k in ("pull_request", "release", "day")}
    return dict(sorted(out.items()))


def history():
    pulls = merges(run("git", "log", "--first-parent", "--format=%H%x09%as%x09%s", BRANCH))
    for pull in pulls:
        subjects = run("git", "log", "--no-merges", "--format=%s", f"{pull['commit']}^1..{pull['commit']}").splitlines()
        pull["text"] = "\n".join(
            s for s in subjects if re.match(r"(feat|fix|perf|test)\b", s)
        )  # a document builds nothing
        changed = run("git", "diff", "--name-only", f"{pull['commit']}^1", pull["commit"]).splitlines()
        pull["files"] = {name for name in changed if TESTS.search(name)}
    return pulls


def late(pulls, newest, today):
    return [
        p["pull_request"]
        for p in pulls
        if p["pull_request"] > newest and (today - date.fromisoformat(p["day"])).days > LATE
    ]


def as_text(out):
    """One line for each test file, so that a change stays easy to read."""
    text = json.dumps(out | {"tests": {}}, ensure_ascii=False, indent=1)
    rows = ",\n".join(f"  {json.dumps(name)}: {json.dumps(one)}" for name, one in out["tests"].items())
    return text.replace('"tests": {}', '"tests": {\n' + rows + "\n }") + "\n"


def main(argv):
    if argv == ["--late"]:
        newest = rt.load(ROOT / FILE)["newest_pull_request"]
        missing = late(
            merges(run("git", "log", "--first-parent", "--format=%H%x09%as%x09%s", BRANCH)),
            newest,
            datetime.now(tz=UTC).date(),
        )
        for one in missing:
            print(f"ERROR pull request #{one} is not in {FILE}: run config/scripts/gen_change_links.py")
        return 1 if missing else 0
    known = {row["ID"] for row in csv.DictReader(rt.text(ROOT / MATRIX).splitlines())}
    pages = json.loads(run("gh", "api", "--paginate", "--slurp", f"repos/{REPO}/issues?state=all&per_page=100"))
    issues = [
        one | {"labels": [x["name"] for x in one["labels"]]}
        for page in pages
        for one in page
        if "pull_request" not in one
    ]
    pulls = history()
    out = {
        "id": "change-links",
        "generated_by": "config/scripts/gen_change_links.py",
        "read_on": datetime.now(tz=UTC).date().isoformat(),
        "newest_pull_request": max(p["pull_request"] for p in pulls),
        "links": links(pulls, issues, known),
        "tests": released_tests(pulls, set(run("git", "ls-tree", "-r", "--name-only", BRANCH).splitlines())),
    }
    rt.save(ROOT / FILE, as_text(out))
    print(f"change links: {len(pulls)} pull requests, {len(issues)} issues, {len(out['links'])} numbers")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
