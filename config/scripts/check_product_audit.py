"""Before a version for the phone: are the documents true? A part of the changes is compared with the running app.

Usage: check_product_audit.py --begin    writes the empty record: which changes to compare, which reasons to read
       check_product_audit.py --gate     the newest record fits this version and is complete, or there is no app (app-release.yml)
       check_product_audit.py --records  the written records alone, without GitHub (make check)

The record stands in docs/release/product-audits/. A tester who did not build the changes fills it in with the real app:
  compare   5 changes or 10 % of all since the last record, the larger number; the program chooses them, nobody else.
            For each: what the screen, the answer of the engine and the setting show, beside the words of their document.
  reasons   every change without a document: is its reason true? A false one opens the change again.
  mismatches  what did not fit, the commit that repaired it, and the commit that corrected docs/build/change-rules.json.
The counts are worked out by the program. After the reading nothing of the product may change; else it is read again.
"""

import argparse
import datetime
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import check_records as records

ROOT = Path(__file__).resolve().parents[2]
PLACE = "docs/release/product-audits"
RULES = "docs/build/change-rules.json"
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
PRODUCT = (
    *{one for files in LOOK.values() for one in files},
    "db/*",
    "apps/frontend/pubspec.lock",
    "apps/backend/requirements-android.lock",
)
PROOF = re.compile(r"^([^\s:|][^:|]*) \| (\S.{7,})$")
HEAD = {"id", "title", "version", "owner", "updatedOn", "from", "read_at", "app", "compared_by", "reasons_read_by"}
EMPTY = ""


def git(*args):
    return records.run("git", *args).strip()


def first_start():
    """The first record begins before the first change that had to bring its documents."""
    return git("log", "--diff-filter=A", "--format=%H", "--", RULES).splitlines()[-1] + "^"


def written():
    """The records, the oldest first; their names carry a number that goes up."""
    return [(path.name, records.rt.load(path)) for path in sorted((ROOT / PLACE).glob("[0-9]*.json"))]


def changes(start, end):
    """Every merged change between two commits: number, title, files, the reason when it changed no document, and its gaps."""
    book, out = records.rt.load(ROOT / RULES), []
    for line in git("log", "--first-parent", "--reverse", "--format=%H %s", f"{start}..{end}").splitlines():
        commit, _, subject = line.partition(" ")
        found = records.MERGE.match(subject)
        if not found or int(found[1]) < book["first_pull_request"]:
            continue
        pull = records.pull_of(found[1])
        files, patch, changed, subjects = records.work(f"{commit}^1", f"{commit}^2")
        gaps = records.change_gaps(book, pull, files, patch, changed, subjects)
        row = records.told(book, pull, files, patch, gaps)
        out.append(
            {"pull": int(found[1]), "title": pull["title"], "files": files, "reason": row["reason"], "gaps": len(gaps)}
        )
    return out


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


def look_gaps(where, kind, look):
    """One thing that was compared: the words of the document and what the running app shows."""
    if not isinstance(look, dict) or look.keys() != {"document", "seen", "same"}:
        return [f"{where}: {kind} has the fields document, seen and same"]
    out = []
    proof = PROOF.match(str(look["document"]))
    if not proof:
        out.append(f"{where}: {kind}: document has the form 'file | words of that file'")
    elif not (ROOT / proof[1]).is_file() or proof[2] not in (ROOT / proof[1]).read_text(encoding="utf-8"):
        out.append(f"{where}: {kind}: {proof[1]} does not hold these words")
    if len(str(look["seen"]).split()) < 3:
        out.append(f"{where}: {kind}: write what the running app shows")
    if look["same"] is not True:
        out.append(f"{where}: {kind}: the document and the app are not the same; repair it, then read again")
    return out


def record_gaps(name, one):
    """What is missing inside one record; no question to GitHub."""
    if missing := (HEAD | {"compare", "reasons", "mismatches", "counts"}) - one.keys():
        return [f"{name}: {', '.join(sorted(missing))} is missing"]
    out = [f"{name}: {key} is empty" for key in sorted(HEAD) if not str(one[key]).strip()]
    for row in one["compare"]:
        where, looks = f"{name}: #{row['pull']}", {kind: row[kind] for kind in LOOK if kind in row}
        out += [gap for kind, look in looks.items() for gap in look_gaps(where, kind, look)]
        if not looks and len(str(row.get("nothing_to_see", EMPTY)).split()) < 3:
            out.append(f"{where}: nothing is compared, and nothing_to_see does not say why")
    for row in one["reasons"]:
        where = f"{name}: #{row['pull']}"
        if row.get("true") not in (True, False) or len(str(row.get("why", EMPTY)).split()) < 3:
            out.append(f"{where}: is the reason true? Answer true or false, and why")
        elif row["true"] is False and not isinstance(row.get("opened_again"), int):
            out.append(f"{where}: a false reason opens the change again; opened_again names its issue")
    for row in one["mismatches"]:
        where = f"{name}: mismatch of #{row.get('pull')}"
        if len(str(row.get("what", EMPTY)).split()) < 3:
            out.append(f"{where}: what did not fit?")
        out += [
            f"{where}: {key} is no commit"
            for key in ("repaired", "rule")
            if not re.fullmatch(r"[0-9a-f]{40}", str(row.get(key)))
        ]
    return out


def chain_gaps(all_records):
    """Each record begins where the one before it ended, so no change falls between two versions."""
    return [
        f"{name}: begins at {one.get('from')}, the record before it ended at {before.get('read_at')}"
        for (_, before), (name, one) in zip(all_records, all_records[1:], strict=False)
        if one.get("from") != before.get("read_at")
    ]


def fact_gaps(name, one, rows):
    """Does the record speak of the real changes: the right ones to compare, every reason, the true counts?"""
    out = []
    wanted = {row["pull"]: row for row in chosen(rows, one["read_at"])}
    given = {row["pull"]: row for row in one["compare"]}
    out += [f"{name}: #{n} must be compared" for n in sorted(wanted.keys() - given.keys())]
    out += [
        f"{name}: #{n} touches the {kind}, and it is not compared"
        for n in sorted(wanted.keys() & given.keys())
        for kind in touched(wanted[n]["files"])
        if kind not in given[n]
    ]
    reasons = {row["pull"]: row["reason"] for row in rows if row["reason"]}
    read = {row["pull"]: row.get("reason") for row in one["reasons"]}
    out += [f"{name}: the reason of #{n} is not read" for n in sorted(reasons) if read.get(n) != reasons[n]]
    if one["counts"] != (true := counts(rows, one["mismatches"])):
        out.append(f"{name}: the counts are {json.dumps(true)}")
    return out


def commit_gaps(name, one):
    """The commits of the record are real, and after the reading the product stayed as it is."""
    out = []
    for row in one["mismatches"]:
        inside = git("rev-list", f"{one['from']}..{one['read_at']}").splitlines()
        out += [
            f"{name}: {row[key][:9]} is not between the two versions"
            for key in ("repaired", "rule")
            if row[key] not in inside
        ]
        if row["rule"] in inside and RULES not in git("show", "--name-only", "--format=", row["rule"]).splitlines():
            out.append(f"{name}: {row['rule'][:9]} does not change {RULES}")
    later = [
        one for one in git("diff", "--name-only", one["read_at"], "HEAD").splitlines() if records.fits(one, PRODUCT)
    ]
    if later:
        out.append(f"{name}: the product changed after the reading ({', '.join(later[:3])}); read it again")
    return out


def gate():
    known = written()
    if not known:
        return [f"{PLACE} has no record: nobody compared this version with the app"]
    name, one = known[-1]
    out = offline(known)
    if out:
        return out
    if len(known) == 1 and one["from"] != git("rev-parse", first_start()):
        out.append(f"{name}: the first record begins at {git('rev-parse', first_start())}")
    return out + commit_gaps(name, one) + fact_gaps(name, one, changes(one["from"], one["read_at"]))


def offline(known):
    return [gap for name, one in known for gap in record_gaps(name, one)] + chain_gaps(known)


def begin():
    known = written()
    start = known[-1][1]["read_at"] if known else git("rev-parse", first_start())
    read_at, today = git("rev-parse", "HEAD"), datetime.datetime.now(datetime.UTC).date().isoformat()
    rows = changes(start, read_at)
    look = {"document": EMPTY, "seen": EMPTY, "same": None}
    number = f"{len(known) + 1:03}"
    record = {
        "id": f"product-audit-{number}",
        "title": f"The app compared with its documents, {number}",
        "version": "1.0.0-dev.1+compared-with-the-app",
        "owner": "tech-lead",
        "updatedOn": today,
        "from": start,
        "read_at": read_at,
        "app": EMPTY,
        "compared_by": EMPTY,
        "reasons_read_by": EMPTY,
        "compare": [
            {
                "pull": row["pull"],
                "title": row["title"],
                **({kind: look for kind in touched(row["files"])} or {"nothing_to_see": EMPTY}),
            }
            for row in chosen(rows, read_at)
        ],
        "reasons": [
            {"pull": row["pull"], "reason": row["reason"], "true": None, "why": EMPTY} for row in rows if row["reason"]
        ],
        "mismatches": [],
        "counts": counts(rows, []),
    }
    path = ROOT / PLACE / f"{number}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    records.rt.save(path, json.dumps(record, ensure_ascii=False, indent=1) + "\n")
    print(
        f"{PLACE}/{number}.json: {len(record['compare'])} of {len(rows)} changes to compare, {len(record['reasons'])} reasons to read"
    )
    return []


def main(argv):
    parser = argparse.ArgumentParser(description="A version for the phone is compared with its documents.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--begin", action="store_true")
    what.add_argument("--gate", action="store_true")
    what.add_argument("--records", action="store_true")
    args = parser.parse_args(argv)
    found = begin() if args.begin else gate() if args.gate else offline(written())
    for one in found:
        print(f"ERROR {one}")
    print(f"app and documents: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
