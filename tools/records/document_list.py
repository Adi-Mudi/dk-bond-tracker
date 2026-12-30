#!/usr/bin/env python3
"""The list of all documents: who owns each, when it was last read, and its version (docs/records.json).

Locked files cannot be changed for a date, so owner and day stand in the list. A document with its own version keeps it;
for any other one the version stands in the list, with a checksum, so a change without a new version is found.

Usage: document_list.py --check              exit 1: a document is missing, has no known owner, no true day or no new version
       document_list.py --write              new documents get a row, gone ones lose it, changed ones a new version
       document_list.py --read FILE...       these were read today and are still right
       document_list.py --due FOLDER [DAY]   one file for each folder with living documents that nobody read for 90 days
"""

import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "versioning"))
import record_text as rt
from check_versions import read_version

ROOT = rt.ROOT
LIST = "docs/records.json"
FOLDERS = ("docs/", "design/", "contracts/", "observability/", "tests/fixtures/")
ENDINGS = (".json", ".md", ".html", ".csv", ".yaml", ".dsl", ".puml", ".drawio")
NO_DOCUMENT = re.compile(r"^legacy/|^tools/workshop-kit/|^(?:apps|design)/.*/fixtures/|^docs/records\.json$|^\.github/|^contracts/\.spectral")
OWN_VERSION = re.compile(r"\d+\.\d+\.\d+(-[\w.]+)?(\+\S+)?$")
ANY_VERSION = re.compile(r"\d+\.\d+\.\d+(?:-dev\.\d+)?\+[a-z0-9-]+")
HOME = datetime.timezone(datetime.timedelta(hours=5, minutes=30))   # the day of the owner, not of the computer
IN_FILE = "in the file"
COLUMNS = ["path", "owner", "lastReviewed", "version", "checksum"]


def documents():
    """The files of the four record folders, and the Markdown files of the platform everywhere."""
    known = subprocess.run(["git", "ls-files", "-c"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    new = subprocess.run(["git", "ls-files", "-o", *FOLDERS], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    ours = (f for f in {*known, *new} if f.endswith(ENDINGS) and (f.startswith(FOLDERS) or f.endswith(".md")))
    return sorted(f for f in ours if not NO_DOCUMENT.search(f) and (ROOT / f).is_file())


def own_version(name, text):
    if name == "CHANGELOG.md":   # the release writes it; its versions are its content
        return True
    found = read_version(text, name) if name.endswith((".json", ".yaml")) else None
    return bool(found and OWN_VERSION.match(found))


def checksum(text):
    """The words without the versions of other documents, which the release changes."""
    return hashlib.sha256(ANY_VERSION.sub("VERSION", text.replace("\r\n", "\n")).encode()).hexdigest()[:16]


def named_owner(name, text):
    """Who owns it, by its own words: the Developer, or Claude; None when it names nobody."""
    if name.endswith(".json"):
        data = json.loads(text)
        said = data.get("owner") if isinstance(data, dict) else None
        if not isinstance(said, str):
            return None
        return "developer" if re.match(r"(?:the )?Developer\b", said) else "tech-lead"
    if name.endswith(".md") and rt.OWNER_LINE.search(text):
        return "developer" if rt.owner_in(text) == rt.DEVELOPER else "tech-lead"
    return None


def told(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    return (IN_FILE, "", named_owner(name, text)) if own_version(name, text) else (None, checksum(text), named_owner(name, text))


def is_finished(book, name):
    return not re.search(book["living"]["paths"], name) and any(re.match(one["paths"], name) for one in book["finished"])


def problems(book, names, today, now=told):
    out, seen = [], {}
    for path, owner, day, version, check in book["rows"]:
        if path in seen:
            out.append(f"{path}: stands twice in the list")
        seen[path] = True
        if path not in names:
            out.append(f"{path}: is in the list and does not exist")
            continue
        if owner not in book["owners"]:
            out.append(f"{path}: the owner {owner!r} is not known")
        try:
            true_day = re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) and datetime.date.fromisoformat(day) <= today
        except ValueError:
            true_day = False
        if not true_day:
            out.append(f"{path}: {day!r} is no day up to today")
        own, words, says = now(path)
        if says and says != owner:
            out.append(f"{path}: the document names the owner {says}, the list {owner}")
        if (own or version) != version or (not own and not re.fullmatch(r"\d+\.\d+\.\d+", version)):
            out.append(f"{path}: the version in the list is not right")
        elif words != check:
            out.append(f"{path}: its words changed and its version did not")
    return out + [f"{path}: is not in the list" for path in names if path not in seen]


def due(book, today):
    """folder -> its living documents that nobody read for 90 days, the oldest first; a finished one is history and is never read again."""
    last, out = (today - datetime.timedelta(days=book["read_again_after_days"])).isoformat(), {}
    for path, owner, day, *_ in sorted(book["rows"], key=lambda row: (row[2], row[0])):
        if day < last and not is_finished(book, path):
            out.setdefault((path.rpartition("/")[0] or ".") + "/", []).append((path, day, owner))
    return dict(sorted(out.items()))


def write_due(book, today, home):
    """For the job that may write issues but runs no program of ours: a list of the tasks, and the text of each."""
    home.mkdir(parents=True, exist_ok=True)
    tasks = []
    for number, (folder, late) in enumerate(due(book, today).items()):
        accounts = ",".join(sorted({book["owners"][owner]["github"] for _, _, owner in late}))
        lines = [
            f"Nobody read these {len(late)} documents for {book['read_again_after_days']} days. Is every sentence still right? Correct what is not, then run",
            "`python3 tools/records/document_list.py --read FILE...` for the ones that were really read.",
            "This list is written again every Monday; the task closes by itself when nothing is left.",
            "",
            *(f"- [ ] `{path}` (last read {day}, owner: {book['owners'][owner]['name']})" for path, day, owner in late),
        ]
        (home / f"{number}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        tasks.append(f"{number}.md\t{accounts}\tRead again: {folder}")
    (home / "tasks.txt").write_text("".join(one + "\n" for one in tasks), encoding="utf-8")
    print(f"{len(tasks)} folder(s) with documents to read again")


def written(book, names, today, first_day=None):
    """The rows as they must be now."""
    old, out = {row[0]: row for row in book["rows"]}, []
    for name in names:
        _, owner, day, version, check = old.get(name) or (name, "tech-lead", (first_day or {}).get(name) or today.isoformat(), None, None)
        own, words, says = told(name)
        owner = says or owner
        if own:
            version = own
        elif words != check or version == IN_FILE:
            major, minor, patch = version.split(".") if version not in (None, IN_FILE) else (1, 0, -1)
            version = f"{major}.{minor}.{int(patch) + 1}"
        out.append([name, owner, day, version, words])
    return out


def dump(book):
    rows = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in book["rows"])
    return json.dumps({**book, "rows": []}, ensure_ascii=False, indent=1).replace('"rows": []', f'"rows": [\n{rows}\n ]') + "\n"


def save(book, rows, today):
    if rows == book["rows"]:
        return
    new = {**book, "rows": rows, "updatedOn": today.isoformat()}
    new["version"] = rt.raised(book, LIST, None)
    (ROOT / LIST).write_text(dump(new), encoding="utf-8")


def main(args):
    today = datetime.datetime.now(HOME).date()
    book = rt.load(ROOT / LIST)
    match args:
        case ["--check"]:
            found = problems(book, documents(), today)
            for one in found:
                print("ERROR", one)
            print(f"documents: {len(book['rows'])} in the list, {len(found)} problem(s)" + (", run: document_list.py --write" if found else ""))
            return 1 if found else 0
        case ["--write"]:
            save(book, written(book, documents(), today), today)
        case ["--read", *names] if names:
            unknown = set(names) - {row[0] for row in book["rows"]}
            if unknown:
                print("not in the list:", ", ".join(sorted(unknown)))
                return 1
            save(book, [[*row[:2], today.isoformat(), *row[3:]] if row[0] in names else row for row in book["rows"]], today)
        case ["--due", home, *day] if len(day) < 2:
            write_due(book, datetime.date.fromisoformat(day[0]) if day else today, Path(home))
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
