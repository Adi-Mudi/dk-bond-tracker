"""Every change has an issue with the filled form, the Developer's clear approval and the right size (CONTRIBUTING.md).

Usage: check_change.py --form                      print the empty form, for `gh issue create --body-file`
       check_change.py --issue 570                 before the first commit: is the form filled and approved?
       check_change.py --pull 571 --base origin/feat   the pull request, its commits and files against its issue
       check_change.py --after                     what was left open after a merge or behind a closed issue
exit 1: something is missing. It only reads GitHub; numbers below FIRST are older than the rule and are not judged.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
FIRST = 562  # the first number after the rule was made, 2026-12-30
KINDS = (
    "New feature",
    "Change of a feature",
    "Repair of a mistake",
    "Settings",
    "Library",
    "Documentation only",
)
CLASSES = ("Corrective", "Adaptive", "Perfective", "Preventive")
SIZES = ("S", "M", "L")
WAYS = ("Normal", "Standard", "Emergency")
CHOICES = {"Kind": KINDS, "Class": CLASSES, "Size": SIZES, "Way": WAYS}
TOUCHES, LOCKED, ROW = "What it touches", "Locked records to reopen", "Row of the traceability matrix"
PLAN = (
    "What and why",
    TOUCHES,
    LOCKED,
    ROW,
    "Tests, cost and days",
    "Released versions it affects",
    "Users are told",
    "Risks, security and privacy",
)
APPROVAL = (
    "Request in the Developer's own words",
    "What is there today",
    "What will be different",
    "Why the Developer wants it",
    "What was agreed and what was not",
)
DATE = "Date of the approval"
FIELDS = (*CHOICES, *PLAN, *APPROVAL, DATE)
FEW = 5  # an approval part with fewer words explains nothing
BARE = {
    "yes",
    "ok",
    "okay",
    "approved",
    "agreed",
    "fine",
    "good",
    "the",
    "developer",
    "said",
    "it",
    "is",
    "all",
    "go",
    "ahead",
}
EMPTY = {"", "_no response_", "-", "todo", "tbd", "?", "..."}
CLOSES = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+#(\d+)\b", re.I)
NOTES = re.compile(r"<!--.*?-->", re.S)
LOCK_FILE = re.compile(r"(^|/)locks/|(^|/)(?!package-lock)[^/]*lock[^/]*\.(json|md)$|LOCK_REGISTRY", re.I)
CONTRACT = ("contracts/openapi", "contracts/schemas/", "contracts/paths/", "contracts/shared")
DATABASE = "db/on-device/"
NOT_STANDARD = (
    "apps/backend/src/",
    "apps/frontend/lib/",
    "apps/frontend/android/",
    "config/",
    ".github/",
    *CONTRACT,
    DATABASE,
)
TESTS = ("apps/backend/tests/", "apps/frontend/test/", "apps/frontend/integration_test/", "tests/")
RECORDS = ("docs/", "design/", "contracts/")
TRIGGERS = {
    "a new page": re.compile(r"^\+\+\+ b/apps/frontend/lib/.*_page\.dart$"),
    "a new operation": re.compile(r"^\+\s*\"?operationId\"?:"),
    "a new table": re.compile(r"^\+\s*CREATE\s+TABLE\b", re.I),
    "a new permission": re.compile(r"^\+\s*<uses-permission\b"),
}
DAYS = {"S": 1, "M": 5}


def run(*args):
    out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
    if out.returncode:
        raise SystemExit(f"{' '.join(args[:3])}: {out.stderr.strip()}")
    return out.stdout


def github(path):
    return json.loads(run("gh", "api", path))


def linked(body):
    """The issues that a pull request closes; a number inside a hidden note does not count."""
    return [int(n) for n in dict.fromkeys(CLOSES.findall(NOTES.sub("", body or "")))]


def answers(body):
    """The filled form: heading and text under it."""
    parts = re.split(r"^### (.+?)\s*$", NOTES.sub("", (body or "").replace("\r\n", "\n")), flags=re.M)
    return {head: text.strip() for head, text in zip(parts[1::2], parts[2::2], strict=True)}


def said_nothing(text):
    words = re.findall(r"[a-z']+", text.lower())
    return len(words) < FEW or set(words) <= BARE


def day_of(form):
    try:
        return date.fromisoformat(form.get(DATE, ""))
    except ValueError:
        return None


def form_gaps(form, rows):
    """What is missing in the form of an issue, before any code."""
    out = [f'"{name}" is empty' for name in FIELDS if form.get(name, "").lower() in EMPTY]
    for name, allowed in CHOICES.items():
        if form.get(name) and form[name].split(":")[0] not in allowed:
            out.append(f'"{name}" must be one of: {", ".join(allowed)}')
    row = form.get(ROW, "")
    if row and not row.lower().startswith("none, ") and not set(re.findall(r"\b[A-Z]+(?:-[A-Z]+)*-\w+\b", row)) & rows:
        out.append(
            f'"{ROW}" names no row of docs/planning/traceability-matrix.csv; without one write "none, because ..."'
        )
    if form.get("Way", "").startswith("Standard"):
        return out
    out += [
        f'"{name}" does not explain the approval: a clear sentence, not only yes'
        for name in APPROVAL
        if form.get(name, "").lower() not in EMPTY and said_nothing(form[name])
    ]
    if not day_of(form):
        out.append(f'"{DATE}" must be a day like 2026-12-30: without it the change is not approved')
    return out


def stands_in(path, text):
    """Is this file, or its folder below the first level, written in the field?"""
    names = [path, *("/".join(path.split("/")[:n]) + "/" for n in range(2, path.count("/") + 1))]
    return any(re.search(rf"(?<![\w/.-]){re.escape(name)}(?![\w-])", text) for name in names if name.count("/"))


def size_gaps(size, files, patch, days):
    out, page = [], False
    found = set()
    for line in patch.splitlines():
        if line.startswith("--- "):
            page = line == "--- /dev/null"
        for name, pattern in TRIGGERS.items():
            if pattern.search(line) and (name != "a new page" or page):
                found.add(name)
    if found and size != "L":
        out.append(f"{', '.join(sorted(found))}: this is size L, not {size}")
    added = [f for f in files if f.startswith((*CONTRACT, DATABASE))]
    if size == "S" and added and not found:
        out.append(f"{added[0]} changes the contract or the database: this is never size S")
    if days > DAYS.get(size, days):
        out.append(f"work on {days} days: size {size} has at most {DAYS[size]}; raise the size in the issue")
    return out


def pull_gaps(form, number, commits, files, patch):
    """The pull request against the filled form of its issue."""
    out = []
    way = form.get("Way", "").split(":")[0]
    for one in commits:
        if not re.search(rf"(?<!\w)#{number}\b", one["text"]):
            out.append(f"commit {one['id'][:8]} does not name #{number}")
    if way == "Standard":
        out += [
            f"{f} is no standard change: it needs an approval"
            for f in files
            if f.startswith(NOT_STANDARD) or LOCK_FILE.search(f)
        ]
    first, approved = min((c["day"] for c in commits), default=None), day_of(form)
    if way == "Normal" and first and approved and first < approved:
        out.append(f"the first commit is of {first}, the approval of {approved}: approval comes first")
    out += [
        f'{f} is a locked record: name it in "{LOCKED}" of #{number}'
        for f in files
        if LOCK_FILE.search(f) and not stands_in(f, form.get(LOCKED, ""))
    ]
    out += [
        f'{f} is a design file: name it or its folder in "{TOUCHES}" of #{number}'
        for f in files
        if f.startswith("design/") and not LOCK_FILE.search(f) and not stands_in(f, form.get(TOUCHES, ""))
    ]
    told = form.get("Users are told", "")
    if told and not re.match(r"no\b", told, re.I):
        if not any(re.match(rf"(feat|fix|perf)\b.*#{number}\b", c["text"].splitlines()[0]) for c in commits):
            out.append(
                f"users are told, so one feat, fix or perf subject names #{number}: it becomes the line of CHANGELOG.md"
            )
    if form.get("Kind") == "Repair of a mistake" and way != "Emergency" and not any(f.startswith(TESTS) for f in files):
        out.append("a repair brings the test that shows the mistake")
    return out + size_gaps(form.get("Size", "").split(":")[0], files, patch, len({c["day"] for c in commits}))


def working_days(start, end):
    return sum((start + timedelta(n)).weekday() < 5 for n in range(1, (end - start).days + 1))


def after_gaps(pulls, issues, today):
    """What a merge or a closed issue left open. pulls: merged ones with number, body, day and files."""
    out = [
        f"pull request #{p['number']} was merged without an issue"
        for p in pulls
        if not p["bot"] and not linked(p["body"])
    ]
    closing = {n: [p for p in pulls if n in linked(p["body"])] for n in issues}
    naming = {n: [p for p in pulls if re.search(rf"(?<!\w)#{n}\b", p["body"] or "")] for n in issues}
    for number, issue in issues.items():
        form, done = answers(issue["body"]), closing[number]
        if "Kind" not in form:
            continue
        if issue["finished"] and not done:
            out.append(f"issue #{number} was closed as done, but no merged pull request closes it")
        tested = any(f.startswith(TESTS) for p in naming[number] for f in p["files"])
        emergency = form.get("Way", "").startswith("Emergency")
        if issue["finished"] and form["Kind"] == "Repair of a mistake" and not emergency and done and not tested:
            out.append(f"issue #{number}: the repair has no test")
        if not emergency or not done:
            continue
        waited = working_days(min(p["day"] for p in done), today)
        written = any(f.startswith(RECORDS) for p in naming[number] for f in p["files"])
        if waited > 2 and not written:
            out.append(
                f"issue #{number}: emergency, {waited} working days old, its records are not written yet (limit 2)"
            )
        if waited > 5 and not tested:
            out.append(
                f"issue #{number}: emergency, {waited} working days old, no test shows the mistake yet (limit 5)"
            )
    return out


def matrix_rows():
    lines = (ROOT / "docs/planning/traceability-matrix.csv").read_text(encoding="utf-8").splitlines()
    return {line.split(",")[0] for line in lines[1:]}


def work(base, head):
    """Commits, files and patch between two points; what came in from the base branch is not counted."""
    log = run("git", "log", "--no-merges", "--format=%H%x1f%as%x1f%B%x1e", f"{base}..{head}")
    parts = [one.strip().split("\x1f") for one in log.split("\x1e") if one.strip()]
    commits = [{"id": c, "day": date.fromisoformat(d), "text": text or "-"} for c, d, text in parts]
    files = run("git", "diff", "--name-only", f"{base}...{head}").splitlines()
    return commits, files, run("git", "diff", "--unified=0", f"{base}...{head}")


def check_issue(number):
    issue = github(f"repos/{REPO}/issues/{number}")
    if "pull_request" in issue:
        return {}, [f"#{number} is a pull request, not an issue"]
    form = answers(issue["body"])
    if "Kind" not in form:
        return {}, [f"#{number} has no change form: open one with .github/ISSUE_TEMPLATE/change.yml or --form"]
    return form, [f"#{number}: {gap}" for gap in form_gaps(form, matrix_rows())]


def check_pull(number, base):
    pull = github(f"repos/{REPO}/pulls/{number}")
    if number < FIRST:
        print(f"#{number} is older than the rule (first: #{FIRST})")
        return []
    if pull["user"]["login"] == "dependabot[bot]":
        print("an update of a library by Dependabot is a standard change (design/deployment/deployment-design.json)")
        return []
    issues = linked(pull["body"])
    if len(issues) != 1:
        return [f'the text must close exactly one issue ("Closes #570"), it closes {len(issues)}']
    form, out = check_issue(issues[0])
    return out + (pull_gaps(form, issues[0], *work(base, "HEAD")) if form else [])


def pages(path):
    return [one for page in json.loads(run("gh", "api", "--paginate", "--slurp", path)) for one in page]


def check_after(today):
    since = "2026-12-30T00:00:00Z"
    issues, pulls = {}, []
    for one in pages(f"repos/{REPO}/issues?state=all&since={since}&per_page=100"):
        if one["number"] >= FIRST and "pull_request" not in one:
            finished = one["state"] == "closed" and one["state_reason"] == "completed"
            issues[one["number"]] = {"body": one["body"], "finished": finished}
        elif one["number"] >= FIRST and one["pull_request"].get("merged_at"):
            bot = one["user"]["login"] == "dependabot[bot]"
            files = [f["filename"] for f in pages(f"repos/{REPO}/pulls/{one['number']}/files?per_page=100")]
            day = date.fromisoformat(one["pull_request"]["merged_at"][:10])
            pulls.append({"number": one["number"], "body": one["body"], "bot": bot, "day": day, "files": files})
    out = after_gaps(pulls, issues, today)
    for pull in pulls:
        for number in linked(pull["body"])[:1]:
            size = answers(issues.get(number, {}).get("body")).get("Size", "").split(":")[0]
            merge = github(f"repos/{REPO}/pulls/{pull['number']}")["merge_commit_sha"]
            if size and len(run("git", "rev-list", "--parents", "-1", merge).split()) == 3:
                commits, files, patch = work(f"{merge}^1", f"{merge}^2")
                gaps = size_gaps(size, files, patch, len({c["day"] for c in commits}))
                out += [f"#{pull['number']} was merged under a size that is too small: {gap}" for gap in gaps]
    return out


def main(argv):
    parser = argparse.ArgumentParser(description="Every change has its issue, its form and its approval.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--form", action="store_true")
    what.add_argument("--issue", type=int)
    what.add_argument("--pull", type=int)
    what.add_argument("--after", action="store_true")
    parser.add_argument("--base", default="origin/feat")
    args = parser.parse_args(argv)
    if args.form:
        print("\n\n".join(f"### {name}\n" for name in FIELDS))
        return 0
    if args.issue:
        found = check_issue(args.issue)[1]
    elif args.pull:
        found = check_pull(args.pull, args.base)
    else:
        found = check_after(datetime.now(tz=UTC).date())
    for one in found:
        print(f"ERROR {one}")
    print(f"change check: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
