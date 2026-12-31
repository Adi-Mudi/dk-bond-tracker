#!/usr/bin/env python3
"""Refuses a record that is no JSON file. tools/records/formats.json names every other file with its reason.

Usage: check_formats.py       exit 1: a file in a document format that the list does not allow, or a line of the list that fits no file
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIST = "tools/records/formats.json"
NOT_OURS = ("legacy/", "tools/workshop-kit/")
GROUPS = ("fixed_by_a_tool", "pages_built_by_a_program", "designs")


def files():
    """Every file of the project, also a new one that .gitignore hides in docs/."""
    known = ["git", "ls-files", "-co", "--exclude-standard"]
    hidden = ["git", "ls-files", "-o", "docs", "design", "contracts", "observability", "tests/fixtures"]
    out = [subprocess.run(one, cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() for one in (known, hidden)]
    return sorted(f for f in {*out[0], *out[1]} if not f.startswith(NOT_OURS) and "__pycache__/" not in f and (ROOT / f).is_file())


def pattern(path, folders=False):
    return re.compile((".*" if folders else "[^/]*").join(re.escape(part) for part in path.split("*")))


def problems(book, names):
    allowed = {path: pattern(path) for group in GROUPS for row in book[group] for path in row["paths"]}
    allowed |= {path: pattern(path, True) for row in book["drawings_and_programs"] for path in row["paths"]}
    endings, exception = set(book["document_endings"]), book["open_exception"]
    waiting = {exception["folder"] + one for one in exception["files"]}   # they go, and no new one comes
    out, used = [f"{LIST}: {one} is gone; take it out" for one in sorted(waiting - set(names))], set()
    for name in names:
        last = name.rsplit("/", 1)[-1]
        ending = last.rpartition(".")[2].lower() if "." in last else ""
        if last in book["platform_names"] or ending not in endings and not name.startswith(tuple(book["record_folders"])):
            continue
        if name in waiting or name.startswith(exception["folder"]) and ending in ("html", "json", "png", "svg"):   # a design keeps its form
            continue
        fits = [path for path, form in allowed.items() if form.fullmatch(name)]
        used |= set(fits)
        if not fits:
            out.append(f"{name}: a record is a JSON file (AGENTS.md, Document format); write it with tools/records/record_text.py")
    out += [f"{LIST}: no file fits {path}; take the line out" for path in allowed if path not in used]
    return out


def main():
    names = files()
    book = json.loads((ROOT / LIST).read_text(encoding="utf-8"))
    found = problems(book, names)
    found += [f"{LIST}: {row['why']} is no program" for row in book["pages_built_by_a_program"] if not (ROOT / row["why"]).is_file()]
    for one in found:
        print("ERROR", one)
    print(f"formats: {len(names)} files, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
