"""Before a version for the phone: are the documents true? A part of the changes is compared with the running app.

Usage: check_product_audit.py --begin    writes the next empty record: which changes to compare, which reasons to read
       check_product_audit.py --gate     the newest record fits this version and is complete, and the app is the one that the
                                         Developer tried (check_same_app.py), or there is no app (app-release.yml)
       check_product_audit.py --records  the written records alone, without GitHub (make check)

The record stands in docs/release/product-audits/. A tester who did not build the changes fills it in with the real app:
  compare   5 changes or 10 % of all since the last record, the larger number; the program chooses them, nobody else.
            For each: what the screen, the answer of the engine and the setting show, beside the words of a document of that change.
            A change that has no document at all, for example only import lines, says why: "none: only import lines changed".
  reasons   every change without a document: is its reason true? The release manager of MAINTAINERS.md reads them. A false one
            opens the change again, and GitHub must know that issue.
Something did not fit ("same": false): the record stays as it is and shuts the gate. After the repair --begin writes the next
record; it brings the mismatch along, and the same thing is compared once more. There the repair and the commit that
corrected a rule of docs/build/change-rules.json are named. Git remembers each mismatch, also of a record that somebody removed.
Only the line of feat counts, and after the reading nothing of the product may change. The program works out the counts.
"""

import argparse
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import check_records as records
import check_same_app as same_app

ROOT = Path(__file__).resolve().parents[2]
PLACE = "docs/release/product-audits"
RULES = "docs/build/change-rules.json"
LINE = "origin/feat"
LEAST, SHARE = 5, 0.10
LOOK = {  # what a change can touch -> its files; what it touches must be compared
    "screen": ("apps/frontend/lib/*", "apps/frontend/assets/*", "apps/frontend/android/*"),
    "answer": (
        "contracts/openapi.yaml",
        "contracts/paths/*",
        "contracts/schemas/*",
        "contracts/shared/*",
        "apps/backend/src/*",
    ),
    "setting": ("config/settings/app/*", "apps/backend/src/shared/config/*"),
}
DOCUMENTS = (*records.RECORDS, "contracts/*")
PROOF = re.compile(r"^([^\s:|][^:|]*) \| (\S.{7,})$")
HEAD = {
    "id",
    "title",
    "version",
    "versionNote",
    "status",
    "owner",
    "updatedOn",
    "from",
    "read_at",
    "app",
    "compared_by",
    "reasons_read_by",
}
MISMATCH = {"pull", "kind", "found_in", "what", "repaired", "rule"}
NONE = re.compile(r"none: \S+(?: \S+){2,}$")
EMPTY = ""


def git(*args):
    return records.run("git", *args).strip()


def ask(path):
    return json.loads(records.run("gh", "api", f"repos/{records.REPO}/{path}"))


def before(old, new):
    """Is the commit old a part of the history of new?"""
    done = subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=ROOT, capture_output=True, check=False)
    return done.returncode == 0


def first_start():
    """The first record begins before the first change that had to bring its documents."""
    made = git("log", "--diff-filter=A", "--format=%H", LINE, "--", RULES).splitlines()
    if not made:
        raise SystemExit(f"{RULES} is not on {LINE} yet")
    return git("rev-parse", made[-1] + "^")


def release_manager():
    found = re.search(r"@([\w-]+)[^\n]*release manager", (ROOT / "MAINTAINERS.md").read_text(encoding="utf-8"))
    return found[1] if found else ""


def written():
    """The records, the oldest first; their names carry a number that goes up."""
    return [(path.name, records.rt.load(path)) for path in sorted((ROOT / PLACE).glob("[0-9]*.json"))]


def merges(start, end):
    """number of the pull request -> its merge commit, the oldest first."""
    out, book = {}, records.rt.load(ROOT / RULES)
    for line in git("log", "--first-parent", "--reverse", "--format=%H %s", f"{start}..{end}").splitlines():
        commit, _, subject = line.partition(" ")
        found = records.MERGE.match(subject)
        if found and int(found[1]) >= book["first_pull_request"]:
            out[int(found[1])] = commit
    return out


def change(number, commit):
    """One merged change: title, files, its documents, the reason when it has none, and its gaps."""
    book, pull = records.rt.load(ROOT / RULES), records.pull_of(str(number))
    files, patch, changed, subjects = records.work(f"{commit}^1", f"{commit}^2")
    gaps = records.change_gaps(book, pull, files, patch, changed, subjects)
    row = records.told(book, pull, files, patch, gaps)
    asked = {rule["id"]: records.named(rule) for rule in book["rules"]}
    return {
        "pull": number,
        "title": pull["title"],
        "commit": commit,
        "merged_at": pull.get("merged_at") or EMPTY,
        "issues": row["issues"],
        "files": files,
        "documents": [one for rule in records.met(book, files, patch) for one in asked[rule]],
        "reason": row["reason"],
        "gaps": len(gaps),
    }


def changes(start, end):
    return [change(number, commit) for number, commit in merges(start, end).items()]


def touched(files):
    return [kind for kind, places in LOOK.items() if any(records.fits(one, places) for one in files)]


def chosen(rows, read_at):
    """The changes to compare. First those that touch the product; the order comes from the commit, so nobody picks easy ones."""
    size = min(len(rows), max(LEAST, math.ceil(len(rows) * SHARE)))

    def order(row):
        return not touched(row["files"]), hashlib.sha256(f"{read_at}:{row['pull']}".encode()).hexdigest()

    return sorted(rows, key=order)[:size]


def counts(rows, mismatches):
    return {
        "changes": len(rows),
        "without_a_document": dict(sorted(Counter(row["reason"] for row in rows if row["reason"]).items())),
        "mismatches": len(mismatches),
        "documents_missing": sum(row["gaps"] for row in rows),
    }


def misfits(name, one):
    """What did not fit in this record: (record, pull request, what was looked at)."""
    looks = [(row, kind) for row in one.get("compare", []) for kind in LOOK if isinstance(row.get(kind), dict)]
    return [(name, row["pull"], kind) for row, kind in looks if row[kind].get("same") is False]


def carried(known):
    return {
        (row.get("found_in"), row.get("pull"), row.get("kind")) for _, one in known for row in one.get("mismatches", [])
    }


def look_gaps(where, kind, look):
    """One thing that was compared: the words of the document and what the running app shows."""
    if not isinstance(look, dict) or look.keys() != {"document", "seen", "same"}:
        return [f"{where}: {kind} has the fields document, seen and same"]
    out = []
    proof = PROOF.match(str(look["document"]))
    if NONE.match(str(look["document"])):
        pass  # document_gaps asks if the change really has none
    elif not proof:
        out.append(f"{where}: {kind}: document has the form 'file | words of that file'")
    elif look["same"] is True and (
        not (ROOT / proof[1]).is_file() or proof[2] not in (ROOT / proof[1]).read_text(encoding="utf-8")
    ):
        out.append(f"{where}: {kind}: {proof[1]} does not hold these words")
    if len(str(look["seen"]).split()) < 3:
        out.append(f"{where}: {kind}: write what the running app shows")
    if look["same"] not in (True, False):
        out.append(f"{where}: {kind}: same is true or false")
    return out


def record_gaps(name, one):
    """What is missing inside one record; no question to GitHub."""
    if missing := (HEAD | {"compare", "reasons", "mismatches", "counts"}) - one.keys():
        return [f"{name}: {', '.join(sorted(missing))} is missing"]
    out = [f"{name}: {key} is empty" for key in sorted(HEAD) if not str(one[key]).strip()]
    if one["reasons"] and str(one["reasons_read_by"]).lstrip("@") != release_manager():
        out.append(f"{name}: the reasons are read by the release manager of MAINTAINERS.md, {release_manager()}")
    for row in one["compare"]:
        where, looks = f"{name}: #{row['pull']}", {kind: row[kind] for kind in LOOK if kind in row}
        out += [gap for kind, look in looks.items() for gap in look_gaps(where, kind, look)]
        if not looks and len(str(row.get("nothing_to_see", EMPTY)).split()) < 3:
            out.append(f"{where}: nothing is compared, and nothing_to_see does not say why")
    for row in one["reasons"]:
        where = f"{name}: #{row['pull']}"
        if row.get("true") not in (True, False) or len(str(row.get("why", EMPTY)).split()) < 3:
            out.append(f"{where}: is the reason true? Answer true or false, and why")
        elif row["true"] is False and type(row.get("opened_again")) is not int:
            out.append(f"{where}: a false reason opens the change again; opened_again names its issue")
    for row in one["mismatches"]:
        where = f"{name}: mismatch of #{row.get('pull')}"
        if row.keys() != MISMATCH:
            out.append(f"{where}: it has the fields {', '.join(sorted(MISMATCH))}")
            continue
        if len(str(row["what"]).split()) < 3:
            out.append(f"{where}: what did not fit?")
        out += [
            f"{where}: {key} is no commit"
            for key in ("repaired", "rule")
            if not re.fullmatch(r"[0-9a-f]{40}", str(row[key]))
        ]
    return out


def remembered():
    """Every mismatch that a commit of the history holds, and every record that is gone."""
    found, names = set(), set()
    for commit in git("log", "--format=%H", "HEAD", "--", PLACE).splitlines():
        for path in git("ls-tree", "--name-only", commit, f"{PLACE}/").splitlines():
            if re.fullmatch(r"[0-9]+\.json", name := Path(path).name):
                names.add(name)
                found |= set(misfits(name, json.loads(git("show", f"{commit}:{path}"))))
    return found, sorted(name for name in names if not (ROOT / PLACE / name).is_file())


def offline(known, last=False):
    """All records without GitHub. A mismatch of the newest record may wait for its repair, but not when an app is built (last)."""
    out = [gap for name, one in known for gap in record_gaps(name, one)]
    out += [
        f"{name}: begins at {one.get('from')}, the record before it ended at {old.get('read_at')}"
        for (_, old), (name, one) in zip(known, known[1:], strict=False)
        if one.get("from") != old.get("read_at")
    ]
    past, gone = remembered()
    out += [f"{name}: this record was removed; bring it back from Git" for name in gone]
    now = {found for name, one in known for found in misfits(name, one)}
    waits = set() if last or not known else set(misfits(*known[-1]))
    out += [
        f"{name}: the {kind} of #{pull} did not fit; repair it and write the next record with --begin"
        for name, pull, kind in sorted((past | now) - carried(known) - waits)
    ]
    return out


def newest_run(known):
    """The newest record and those before it that shut the gate: together they speak for this version."""
    first = len(known) - 1
    while first and misfits(*known[first - 1]):
        first -= 1
    return known[first:]


def document_gaps(name, one, rows):
    """The words come from a document of that change: one that it changed, or one that its rule asks for."""
    out = []
    for given in one["compare"]:
        row = rows.get(given["pull"])
        own = [f for f in (row or {"files": []})["files"] if records.fits(f, DOCUMENTS) and not f.startswith(PLACE)]
        for kind in LOOK:
            words = str((given.get(kind) or {}).get("document"))
            proof = PROOF.match(words)
            if row and NONE.match(words):
                has = [*row["documents"], *own]
                out += [f"{name}: #{given['pull']}: it has a document: {has[0]}"] if has else []
            if not row or not proof:
                continue
            if proof[1] not in own and not records.fits(proof[1], row["documents"]):
                out.append(f"{name}: #{given['pull']}: {proof[1]} is no document of this change")
    return out


def fact_gaps(name, one, rows):
    """Does the record speak of the real changes: the right ones to compare, every reason, the true counts?"""
    out = []
    wanted = {row["pull"]: touched(row["files"]) for row in chosen(rows, one["read_at"])}
    for row in one["mismatches"]:
        wanted.setdefault(row["pull"], [])
        wanted[row["pull"]] = sorted({*wanted[row["pull"]], row["kind"]})
    given = {row["pull"]: row for row in one["compare"]}
    out += [f"{name}: #{n} must be compared" for n in sorted(wanted.keys() - given.keys())]
    out += [
        f"{name}: #{n} touches the {kind}, and it is not compared"
        for n in sorted(wanted.keys() & given.keys())
        for kind in wanted[n]
        if kind not in given[n]
    ]
    reasons = {row["pull"]: row["reason"] for row in rows if row["reason"]}
    read = {row["pull"]: row.get("reason") for row in one["reasons"]}
    out += [f"{name}: the reason of #{n} is not read" for n in sorted(reasons) if read.get(n) != reasons[n]]
    if one["counts"] != (true := counts(rows, one["mismatches"])):
        out.append(f"{name}: the counts are {json.dumps(true)}")
    return out


def issue_gaps(name, one, rows):
    """The issue of a false reason is real, speaks of this change, and is open or was opened after it."""
    out, known = [], {row["pull"]: row for row in rows}
    for given in one["reasons"]:
        row, number = known.get(given["pull"]), given.get("opened_again")
        if given.get("true") is not False or not row:
            continue
        where = f"{name}: #{given['pull']}: issue #{number}"
        try:
            issue = ask(f"issues/{number}")
        except SystemExit:
            out.append(f"{where} does not exist")
            continue
        if "pull_request" in issue:
            out.append(f"{where} is a pull request")
            continue
        days = [
            issue["created_at"],
            *(e["created_at"] for e in ask(f"issues/{number}/events?per_page=100") if e["event"] == "reopened"),
        ]
        if max(days) < row["merged_at"]:
            out.append(f"{where} was not opened after the change")
        words = f"{issue['title']} {issue.get('body') or ''}"
        if str(number) not in row["issues"] and not re.search(rf"#{given['pull']}\b", words):
            out.append(f"{where} does not name the change #{given['pull']}")
    return out


def new_rule(commit):
    """Does this commit add a rule or change one? An empty line or a removed rule is no correction."""

    def rules(at):
        try:
            return json.loads(git("show", f"{at}:{RULES}"))["rules"]
        except SystemExit:
            return None

    old, new = rules(f"{commit}^"), rules(commit)
    return old is not None and new is not None and any(row not in old for row in new)


def mismatch_gaps(name, one, known):
    """Each mismatch was really found, its repair and its rule came after the change, and before this reading."""
    out = []
    real = {found for old, record in known for found in misfits(old, record)} | remembered()[0]
    inside = set(git("rev-list", f"{one['from']}..{one['read_at']}").splitlines())
    commits = merges(known[0][1]["from"], one["read_at"])
    for row in one["mismatches"]:
        where = f"{name}: mismatch of #{row['pull']}"
        if (row["found_in"], row["pull"], row["kind"]) not in real or row["pull"] not in commits:
            out.append(f"{where}: no record found it")
            continue
        for key in ("repaired", "rule"):
            if row[key] not in inside:
                out.append(f"{where}: {key} {row[key][:9]} is not between the two records")
            elif not before(commits[row["pull"]], row[key]):
                out.append(f"{where}: {key} {row[key][:9]} is older than the change")
            elif key == "rule" and not new_rule(row[key]):
                out.append(f"{where}: {row[key][:9]} corrects no rule of {RULES}")
    return out


def later_gaps(name, one):
    """After the reading the product stayed as it is; what belongs to it stands in the change rules."""
    book = records.rt.load(ROOT / RULES)
    files = git("diff", "--name-only", one["read_at"], "HEAD").splitlines()
    later = [f for f in files if records.fits(f, book["production"]) and not records.fits(f, book["not_in_the_app"])]
    return [f"{name}: the product changed after the reading ({', '.join(later[:3])}); read it again"] if later else []


def compared():
    known = written()
    if not known:
        return [f"{PLACE} has no record: nobody compared this version with the app"]
    if out := offline(known, last=True):
        return out
    line = set(git("rev-list", "--first-parent", LINE).splitlines())
    out = [
        f"{name}: read_at {one['read_at'][:9]} is no state of {LINE}"
        for name, one in known
        if one["read_at"] not in line
    ]
    if known[0][1]["from"] != (start := first_start()):
        out.append(f"{known[0][0]}: the first record begins at {start}")
    if out:
        return out
    rows = {}
    for name, one in newest_run(known):
        new = changes(one["from"], one["read_at"])
        rows |= {row["pull"]: row for row in new}
        commits = merges(known[0][1]["from"], one["read_at"])
        old = {row["pull"] for row in one["mismatches"]} - rows.keys()
        rows |= {n: change(n, commits[n]) for n in old if n in commits}
        out += fact_gaps(name, one, new) + document_gaps(name, one, rows) + issue_gaps(name, one, new)
        out += mismatch_gaps(name, one, known)
    return out + later_gaps(*known[-1])


def gate():
    return compared() + same_app.problems(same_app.Clone(ROOT), "HEAD")


def tried():
    return same_app.record_gaps(records.rt.load(ROOT / same_app.RECORD))


def empty_row(pull, title, kinds):
    looks = {kind: {"document": EMPTY, "seen": EMPTY, "same": None} for kind in kinds}
    return {"pull": pull, "title": title, **(looks or {"nothing_to_see": EMPTY})}


def begin():
    known = written()
    if known and (open_points := [gap for name, one in known for gap in record_gaps(name, one)]):
        return [*open_points, f"{known[-1][0]} is not finished; fill it in first"]
    start, read_at = known[-1][1]["read_at"] if known else first_start(), git("rev-parse", LINE)
    if known and start == read_at:
        return [f"nothing came to {LINE} since {known[-1][0]}"]
    rows = changes(start, read_at)
    past = remembered()[0] | {found for name, one in known for found in misfits(name, one)}
    waiting = sorted(past - carried(known))
    compare = {row["pull"]: (row["title"], touched(row["files"])) for row in chosen(rows, read_at)}
    titles = {row["pull"]: row["title"] for _, one in known for row in one["compare"]}
    for _, pull, kind in waiting:
        title, kinds = compare.get(pull, (titles.get(pull, EMPTY), []))
        compare[pull] = (title, [*kinds, *([] if kind in kinds else [kind])])
    number = f"{len(known) + 1:03}"
    mismatches = [
        {"pull": pull, "kind": kind, "found_in": name, "what": EMPTY, "repaired": EMPTY, "rule": EMPTY}
        for name, pull, kind in waiting
    ]
    record = {
        "id": f"product-audit-{number}",
        "title": f"The app compared with its documents, {number}",
        "version": "1.0.0",
        "versionStage": "dev.1",
        "versionNote": "compared-with-the-app",
        "status": "in use",
        "owner": "tech-lead",
        "updatedOn": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "from": start,
        "read_at": read_at,
        "app": EMPTY,
        "compared_by": EMPTY,
        "reasons_read_by": EMPTY,
        "compare": [empty_row(pull, title, kinds) for pull, (title, kinds) in compare.items()],
        "reasons": [
            {"pull": row["pull"], "reason": row["reason"], "true": None, "why": EMPTY} for row in rows if row["reason"]
        ],
        "mismatches": mismatches,
        "counts": counts(rows, mismatches),
    }
    path = ROOT / PLACE / f"{number}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    records.rt.save(path, json.dumps(record, ensure_ascii=False, indent=1) + "\n")
    print(
        f"{PLACE}/{number}.json: {len(compare)} of {len(rows)} changes to compare, {len(record['reasons'])} reasons to read"
    )
    return []


def main(argv):
    parser = argparse.ArgumentParser(description="A version for the phone is compared with its documents.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--begin", action="store_true")
    what.add_argument("--gate", action="store_true")
    what.add_argument("--records", action="store_true")
    args = parser.parse_args(argv)
    found = begin() if args.begin else gate() if args.gate else offline(written()) + tried()
    for one in found:
        print(f"ERROR {one}")
    print(f"app and documents: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
