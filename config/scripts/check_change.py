"""Every change has an issue with the filled form, the Developer's clear approval and the right size (CONTRIBUTING.md).

Usage: check_change.py --form                      print the empty form, for `gh issue create --body-file`
       check_change.py --issue 570                 before the first commit: is it open, the form filled and approved?
       check_change.py --pull 571 --base origin/feat   the pull request, its commits and files against its issue
       check_change.py --after                     what was left open after a merge or behind a closed issue
exit 1: something is missing. It only reads GitHub; numbers below FIRST are older than the rule and are not judged.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/versioning"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import issue_number
import record_text as rt
import release as version

ROOT = Path(__file__).resolve().parents[2]
REPO = "Adi-Mudi/dk-bond-tracker"
FIRST = 562  # the first number after the rule was made, 2026-12-30
FIRST_NAMED = 778  # the first pull request whose branch holds the number of its issue, 2027-01-02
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
OUTCOME, STOPGAP = "Outcome and side effects", "Stopgap"  # an emergency gets them in its issue after the merge
LABELS = {"Emergency": "emergency", "Standard": "standard-change"}
INDIA = timezone(timedelta(hours=5, minutes=30))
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
# A standard change was approved as a kind: only these files. Whatever is not in the list needs an approval.
STANDARD = re.compile(
    r"^docs/(?:user|onboarding|reviews|stack|build/features)/"  # documents that set no rule
    r"|^(?:docs/(?:[\w-]+/)*)?README\.md$|^CHANGELOG\.md$"
    r"|^apps/backend/(?:requirements[\w.-]*|constraints-android\.txt)$|^apps/frontend/pubspec\.(?:yaml|lock)$"
    r"|^apps/frontend/android/(?:app/gradle\.lockfile|gradle/verification-metadata\.xml)$"
    r"|^config/settings/api-tools/package(?:-lock)?\.json$"
)
MATRIX = "docs/planning/traceability-matrix.json"
TESTS = ("apps/backend/tests/", "apps/frontend/test/", "apps/frontend/integration_test/", "tests/")
A_TEST = re.compile(
    r"(?:^|/)(?:test_[^/]*\.py|[^/]*_test\.dart)$"
)  # a page or a picture in a test folder shows no mistake
APP = ("apps/backend/src/", "apps/frontend/lib/", "apps/frontend/android/", *CONTRACT, DATABASE)
PERSONAL = re.compile(r'^\s*\[?\s*"?([\w*]+)"?\s*,\s*"?([\w*]+)"?\s*,\s*"?\w+"?\s*,\s*"?yes\b')
TRIGGERS = {
    "a new page": re.compile(r"^\+\+\+ b/apps/frontend/lib/.*(?:_page|/pages/.+)\.dart$"),
    "a new operation": re.compile(r"^\+\s*\"?operationId\"?:"),
    "a new table": re.compile(r"^\+\s*(?:CREATE\s+TABLE\b|-?\s*createTable:)", re.I),
    "a new payment step": re.compile(r"^\+\+\+ b/apps/.*(?:pay_|checkout|billing|purchase)[^/]*\.(?:dart|py)$"),
    "a new safety control": re.compile(
        r"^\+\+\+ b/apps/(?:backend/src/shared/(?:secrets|http/nonce)|frontend/lib/core/(?:storage/|widgets/app_lock)).*$"
    ),
    "a new permission": re.compile(r"^\+\s*<uses-permission\b"),
}
NEW_FILE = {"a new page", "a new payment step", "a new safety control"}
SAFETY = re.compile(r"\bSEC-\d+\b")
SETTING = re.compile(r'^\s*"([\w.-]+)"\s*:')
SETTING_NAME = re.compile(r'"name"\s*:\s*"([A-Z][A-Z0-9_]+)"')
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


def moment_of(form):
    """Day and time of the approval, in the time of India; a day alone does not show what came first."""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", form.get(DATE, "")):
        return None
    try:
        return datetime.fromisoformat(form[DATE]).replace(tzinfo=INDIA)
    except ValueError:
        return None


def is_test(path):
    return path.startswith(TESTS) and bool(A_TEST.search(path))


def written(form, revisions):
    """When the approval was really typed into the issue: the first revision that holds every part as it stands there now.
    revisions: (moment, text), the oldest first; GitHub keeps every one."""
    for moment, text in revisions:
        then = answers(text)
        if all(then.get(name, "").split() == form.get(name, "").split() for name in (*APPROVAL, DATE)):
            return moment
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
            f'"{ROW}" names no row of docs/planning/traceability-matrix.json; without one write "none, because ..."'
        )
    if form.get("Way", "").startswith("Standard"):
        return out
    out += [
        f'"{name}" does not explain the approval: a clear sentence, not only yes'
        for name in APPROVAL
        if form.get(name, "").lower() not in EMPTY and said_nothing(form[name])
    ]
    if not moment_of(form):
        out.append(f'"{DATE}" must be a day and a time like 2026-12-30 14:05: without it the change is not approved')
    return out


def stands_in(path, text):
    """Is this file, or its folder below the first level, written in the field?"""
    names = [path, *("/".join(path.split("/")[:n]) + "/" for n in range(2, path.count("/") + 1))]
    return any(re.search(rf"(?<![\w/.-]){re.escape(name)}(?![\w-])", text) for name in names if name.count("/"))


def new_things(patch):
    """Settings, safety requirements and personal data that stand in the added lines and not in the removed ones."""
    name, seen = "", {"+": {}, "-": {}}
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            name = rt.now(line.rpartition(" b/")[2], ROOT)
        if line[:1] not in seen or line.startswith(("+++ ", "--- ")):
            continue
        found, text = seen[line[:1]], line[1:]
        if name.startswith("config/settings/") and (key := SETTING.match(text)):
            found.setdefault("a new setting", set()).add((name, key[1]))
        if name == "design/backend/settings.json":
            found.setdefault("a new setting", set()).update(SETTING_NAME.findall(text))
        if name == "docs/planning/security-requirements.json":
            found.setdefault("a new safety control", set()).update(SAFETY.findall(text))
        if name.startswith("design/db/governance/classification.") and (row := PERSONAL.match(text)):
            found.setdefault("a new kind of personal data", set()).add(row.groups())
    return {kind for kind, names in seen["+"].items() if names - seen["-"].get(kind, set())}


def size_gaps(size, files, patch, days):
    out, page = [], False
    found = new_things(patch)
    setting = "a new setting" in found
    found.discard("a new setting")
    for line in patch.splitlines():
        if line.startswith("--- "):
            page = line == "--- /dev/null"
        for name, pattern in TRIGGERS.items():
            if pattern.search(line) and (name not in NEW_FILE or page):
                found.add(name)
    if found and size != "L":
        out.append(f"{', '.join(sorted(found))}: this is size L, not {size}")
    if setting and size == "S":
        out.append("a new setting: this is never size S")
    added = [f for f in files if f.startswith((*CONTRACT, DATABASE))]
    if size == "S" and added and not found:
        out.append(f"{added[0]} changes the contract or the database: this is never size S")
    if days > DAYS.get(size, days):
        out.append(f"work on {days} days: size {size} has at most {DAYS[size]}; raise the size in the issue")
    return out


def deferred(text):
    """The rows of the matrix that wait for later."""
    return {row["ID"] for row in csv.DictReader(text.splitlines()) if row["Status"] == "Deferred"}


def deferred_gaps(form, number, before, after, commits=(), files=()):
    """A row leaves Deferred only with its number and its approval in the issue, and no app code is written while it stands there."""
    way = form.get("Way", "").split(":")[0]
    out = []
    for row in sorted(deferred(before) - deferred(after)):
        if not re.search(rf"\b{row}\b", form.get(ROW, "")):
            out.append(f'{row} was postponed and is not any more: name it in "{ROW}" of #{number}')
        elif way == "Standard" or not moment_of(form):
            out.append(f"{row} was postponed: it starts only with the approval of the Developer in #{number}")
    if code := [f for f in files if f.startswith(APP)]:
        said = " ".join([form.get(ROW, ""), *(one["text"].splitlines()[0] for one in commits)])
        out += [
            f"{row} is postponed in the matrix, but {code[0]} is written for it: take it out of Deferred first"
            for row in sorted(deferred(after))
            if re.search(rf"(?<![\w-]){re.escape(row)}(?![\w-])", said)
        ]
    return out


def label_gaps(form, number, labels):
    """The way in the form and the label on the pull request say the same."""
    way = form.get("Way", "").split(":")[0]
    return [
        f'the way of #{number} is "{way}": the label {label} is {"missing" if way == name else "wrong"}'
        for name, label in LABELS.items()
        if (way == name) != (label in labels)
    ]


def pull_gaps(form, number, commits, files, patch, opened=None, typed=None):
    """The pull request against the filled form of its issue. opened: when GitHub got the issue; typed: its approval."""
    out = []
    way = form.get("Way", "").split(":")[0]
    for one in commits:
        if not re.search(rf"(?<!\w)#{number}\b", one["text"]):
            out.append(f"commit {one['id'][:8]} does not name #{number}")
    if way == "Standard":
        out += [
            f"{f} is no standard change: it needs an approval"
            for f in files
            if not (STANDARD.search(f) or is_test(f)) or LOCK_FILE.search(f)
        ]
    first, approved = min((c["at"] for c in commits), default=None), moment_of(form)
    if way != "Standard" and first and approved and first < approved:
        out.append(
            f"the first commit is of {first:%Y-%m-%d %H:%M %z}, the approval of {form[DATE]}: approval comes first"
        )
    if way != "Standard" and first and typed and first < typed:
        out.append(
            f"the approval was typed into #{number} at {typed.astimezone(INDIA):%Y-%m-%d %H:%M}, after the first commit"
        )
    if first and opened and first < opened:
        out.append(f"the first commit is older than #{number}: the issue comes first")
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
    if form.get("Kind") == "Repair of a mistake":
        if way != "Emergency" and not any(is_test(f) for f in files):
            out.append("a repair brings the test that shows the mistake")
        if not any(re.match(r"fix\b", c["text"]) for c in commits):
            out.append("a repair has a fix commit: its test is then run on the code before it (check_red_first.py)")
    return out + size_gaps(form.get("Size", "").split(":")[0], files, patch, len({c["day"] for c in commits}))


def working_days(start, end):
    return sum((start + timedelta(n)).weekday() < 5 for n in range(1, (end - start).days + 1))


def emergency_gaps(number, form, waited, finished, tested, missing, known):
    """What an emergency still owes: its records after 2 working days; after 5 the test, the outcome and the stopgap."""
    lead, out = f"issue #{number}: emergency, {waited} working days old,", []
    if waited > 2 or finished:
        out += [f"{lead} its records are not written yet (limit 2): {one}" for one in missing]
    if waited <= 5 and not finished:
        return out
    if not tested:
        out.append(f"{lead} no test shows the mistake yet (limit 5)")
    if said_nothing(form.get(OUTCOME, "")):
        out.append(f'{lead} "### {OUTCOME}" is not written in the issue')
    stopgap = form.get(STOPGAP, "")
    others = {int(n) for n in re.findall(r"#(\d+)", stopgap)} - {number}
    if not (others and others <= known) and (not stopgap.lower().startswith("none, ") or said_nothing(stopgap)):
        out.append(
            f'{lead} "### {STOPGAP}" must name the change that took it out or its own issue (#570), or say "none, because ..."'
        )
    return out


def after_gaps(pulls, issues, today, missing):
    """What a merge or a closed issue left open. pulls: merged ones with number, body, day, files and patch.
    missing: names the records that a set of files still needs (docs/build/change-rules.json)."""
    out = [f"pull request #{p['number']} was merged without an issue" for p in pulls if not linked(p["body"])]
    known = {*issues, *(p["number"] for p in pulls)}
    for number, issue in issues.items():
        form = answers(issue["body"])
        if "Kind" not in form:
            continue
        done = [p for p in pulls if number in linked(p["body"])]
        naming = [p for p in pulls if re.search(rf"(?<!\w)#{number}\b", p["body"] or "")]
        if issue["finished"] and not done:
            out.append(f"issue #{number} was closed as done, but no merged pull request closes it")
        tested = any(is_test(f) for p in naming for f in p["files"])
        size, days = form.get("Size", "").split(":")[0], {d for p in done for d in p.get("days", [p["day"]])}
        if len(days) > DAYS.get(size, len(days)):
            out.append(
                f"issue #{number}: work on {len(days)} days in {len(done)} pull requests, size {size} has at most {DAYS[size]}"
            )
        emergency = form.get("Way", "").startswith("Emergency")
        if issue["finished"] and form["Kind"] == "Repair of a mistake" and not emergency and done and not tested:
            out.append(f"issue #{number}: the repair has no test")
        if emergency and done:
            waited = working_days(min(p["day"] for p in done), today)
            left = missing(sorted({f for p in naming for f in p["files"]}), "\n".join(p["patch"] for p in naming))
            out += emergency_gaps(number, form, waited, issue["finished"] and waited > 5, tested, left, known)
    return out


def matrix_rows():
    lines = rt.text(ROOT / "docs/planning/traceability-matrix.json").splitlines()
    return {line.split(",")[0] for line in lines[1:]}


def work(base, head):
    """Commits, files and patch between two points; what came in from the base branch is not counted."""
    log = run("git", "log", "--no-merges", "--format=%H%x1f%aI%x1f%B%x1e", f"{base}..{head}")
    parts = [one.strip().split("\x1f") for one in log.split("\x1e") if one.strip()]
    times = [datetime.fromisoformat(at) for _, at, _ in parts]
    commits = [
        {"id": c, "at": at, "day": at.astimezone(INDIA).date(), "text": text or "-"}
        for (c, _, text), at in zip(parts, times, strict=True)
    ]
    files = run("git", "diff", "--name-only", f"{base}...{head}").splitlines()
    return commits, files, run("git", "diff", "--unified=0", f"{base}...{head}")


def revisions_of(number, body, created):
    """Every text that this issue had, the oldest first."""
    owner, name = REPO.split("/")
    ask = """query($o:String!,$n:String!,$i:Int!){repository(owner:$o,name:$n){issue(number:$i){
     userContentEdits(first:100){nodes{editedAt diff}}}}}"""
    told = json.loads(
        run("gh", "api", "graphql", "-f", f"query={ask}", "-f", f"o={owner}", "-f", f"n={name}", "-F", f"i={number}")
    )
    edits = told["data"]["repository"]["issue"]["userContentEdits"]["nodes"]
    known = [(datetime.fromisoformat(one["editedAt"]), one["diff"] or "") for one in edits]
    return sorted(known) or [(created, body or "")]


def issue_gaps(number, issue, merged=False):
    """The issue as GitHub shows it: form, day of its beginning, what is missing. merged: GitHub closed it itself by the merge."""
    if "pull_request" in issue:
        return {}, None, [f"#{number} is a pull request, not an issue"]
    closed = [f"#{number} is closed: work needs an open issue"] if issue["state"] == "closed" and not merged else []
    form = answers(issue["body"])
    if "Kind" not in form:
        return (
            {},
            None,
            [*closed, f"#{number} has no change form: open one with .github/ISSUE_TEMPLATE/change.yml or --form"],
        )
    opened = datetime.fromisoformat(issue["created_at"])
    return form, opened, closed + [f"#{number}: {gap}" for gap in form_gaps(form, matrix_rows())]


def check_issue(number, merged=False):
    return issue_gaps(number, github(f"repos/{REPO}/issues/{number}"), merged)


def old_branches():
    """The branches that GitHub had before the rule; the list only gets shorter."""
    return json.loads((ROOT / "docs/build/old-branches.json").read_text(encoding="utf-8"))["names"]


def name_gaps(number, name, issue):
    """The branch of the pull request holds the number of the issue that it closes; the rule for a name stands in issue_number.py."""
    if number < FIRST_NAMED or issue_number.is_free(name) or issue in issue_number.name_numbers(name):
        return []
    if name in old_branches():
        return []
    return [
        f"the branch {name!a} does not hold the number of #{issue}: begin its name with it (Example: {issue}-next-payment), "
        "push it under that name and open a new pull request"
    ]


def check_pull(number, base):
    if number < FIRST:
        print(f"#{number} is older than the rule (first: #{FIRST})")
        return []
    pull = github(f"repos/{REPO}/pulls/{number}")
    issues = linked(pull["body"])
    if len(issues) != 1:
        robot = " A helper makes the robot's offer in an own branch." if pull["user"]["type"] == "Bot" else ""
        return [f'the text must close exactly one issue ("Closes #570"), it closes {len(issues)}.{robot}']
    form, opened, out = check_issue(issues[0], merged=bool(pull.get("merged_at")))
    out += name_gaps(number, pull["head"]["ref"], issues[0])
    if not form:
        return out
    start = run("git", "merge-base", base, "HEAD").strip()
    before, after = rt.text_at(start, MATRIX), rt.text(ROOT / MATRIX)
    commits, files, patch = work(base, "HEAD")
    out += deferred_gaps(form, issues[0], before, after, commits, files)
    out += label_gaps(form, issues[0], {one["name"] for one in pull["labels"]})
    issue = github(f"repos/{REPO}/issues/{issues[0]}")
    typed = written(form, revisions_of(issues[0], issue["body"], opened))
    if typed is None and not form.get("Way", "").startswith("Standard"):
        out.append(f"#{issues[0]}: no version of the issue holds the whole approval")
    return out + pull_gaps(form, issues[0], commits, files, patch, opened, typed)


def pages(path):
    return [one for page in json.loads(run("gh", "api", "--paginate", "--slurp", path)) for one in page]


def check_after(today):
    from check_records import RULES, missing  # both stand in config/scripts/

    book = rt.load(RULES)
    since = "2026-12-30T00:00:00Z"
    issues, pulls, sizes = {}, [], []
    for one in pages(f"repos/{REPO}/issues?state=all&since={since}&per_page=100"):
        if one["number"] >= FIRST and "pull_request" not in one:
            finished = one["state"] == "closed" and one["state_reason"] == "completed"
            issues[one["number"]] = {"body": one["body"], "finished": finished}
        elif one["number"] >= FIRST and one["pull_request"].get("merged_at"):
            merge = github(f"repos/{REPO}/pulls/{one['number']}")["merge_commit_sha"]
            if one["title"].startswith("chore(release):") and version.is_release(f"{merge}^1", f"{merge}^2"):
                continue  # made by the version program, compared file by file
            commits, files, patch = work(f"{merge}^1", merge)
            day = datetime.fromisoformat(one["pull_request"]["merged_at"]).astimezone(INDIA).date()
            days = {c["day"] for c in commits}
            pulls.append(
                {"number": one["number"], "body": one["body"], "day": day, "days": days, "files": files, "patch": patch}
            )
            sizes.append((one["number"], linked(one["body"])[:1], commits))
    out = after_gaps(pulls, issues, today, lambda files, patch: missing(book, files, patch))
    for pull, (number, closes, commits) in zip(pulls, sizes, strict=True):
        size = answers(issues.get(closes[0], {}).get("body")).get("Size", "").split(":")[0] if closes else ""
        gaps = size_gaps(size, pull["files"], pull["patch"], len({c["day"] for c in commits})) if size else []
        out += [f"#{number} was merged under a size that is too small: {gap}" for gap in gaps]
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
        found = check_issue(args.issue)[2]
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
