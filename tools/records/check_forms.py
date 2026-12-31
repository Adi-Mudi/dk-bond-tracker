#!/usr/bin/env python3
"""Every JSON record has a form and keeps it: its own "$schema", or the form of its kind in tools/records/forms.json.

Usage: check_forms.py [FILE...]      exit 1: a record without a form, or one that does not keep it; no FILE = every record
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_text as rt

ROOT = Path(__file__).resolve().parents[2]
FORMS = "tools/records/forms.json"
HEADER = "tools/workshop-kit/master-files/record.schema.json"
DRAFT = "https://json-schema.org/draft/2020-12/schema"
FOLDERS = ("docs", "design", "contracts", "observability", "tests/fixtures", "tools/records")


def records():
    known = ["git", "ls-files", "-c", *FOLDERS]
    new = ["git", "ls-files", "-o", *FOLDERS]
    out = {f for one in (known, new) for f in subprocess.run(one, cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()}
    return sorted(f for f in out if f.endswith(".json") and (ROOT / f).is_file())


def own_schema(name, told):
    """The file that "$schema" names: from the root of the project, or beside the record; the kit's folder moved once."""
    for path in (ROOT / told, (ROOT / name).parent / told, ROOT / told.replace("tools/master-files/", "tools/workshop-kit/master-files/")):
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def raw_table(data):
    """A table that stands as lines and not as rows: a cell is in the wrong place, or a bar has no backslash."""
    blocks = data["blocks"] if rt.is_record(data) and "blocks" in data else []
    if rt.is_record(data) and "blocks" in data and rt.kind_of_record(data) == "plain":
        return []
    return [f"the table {one[:60]!r} stands as lines, not as rows" for block in blocks for one in block.get("lines", [])[:1] if one.lstrip().startswith("|")]


class Forms:
    def __init__(self, book):
        self.book = book
        self.kinds = [(re.compile(one["paths"]), jsonschema.Draft202012Validator(one["form"])) for one in book["forms"]]
        self.kept = [re.compile(one["paths"]) for one in book["no_record"]]
        self.schemas = {}
        self.header = jsonschema.Draft202012Validator(json.loads((ROOT / HEADER).read_text(encoding="utf-8")))

    def problems(self, name, data):
        if any(one.search(name) for one in self.kept):
            return []
        told = data.get("$schema") if isinstance(data, dict) else None
        if told == DRAFT:
            try:
                jsonschema.Draft202012Validator.check_schema(data)
            except jsonschema.SchemaError as error:
                return [f"{name}: is no right schema: {error.message[:160]}"]
            return []
        if told:
            if told not in self.schemas:
                found = own_schema(name, told)
                self.schemas[told] = found and jsonschema.Draft202012Validator(found)
            if not self.schemas[told]:
                return [f"{name}: its schema {told} does not exist"]
            checks = [self.schemas[told]]
        else:
            checks = [form for paths, form in self.kinds if paths.search(name)]
        if not checks:
            return [f'{name}: has no form; give it a "$schema" (tools/records/document.schema.json for a text), or its kind a line in {FORMS}']
        if isinstance(data, dict) and isinstance(data.get("version"), str) and not name.startswith(rt.rv.ONE_WORD):
            checks = [self.header, *checks]   # the schema of the kit itself, not a copy
        wrong = [f"{name}: {'/'.join(map(str, e.absolute_path)) or 'top'}: {e.message[:160]}" for check in checks for e in check.iter_errors(data)]
        return wrong[:5] + rt.rv.problems(name, data) + [f"{name}: {one}" for one in raw_table(data)]


def main(args):
    forms, found = Forms(json.loads((ROOT / FORMS).read_text(encoding="utf-8"))), []
    every = records()
    for name in args or every:
        try:
            data = json.loads((ROOT / name).read_text(encoding="utf-8"))
        except ValueError as error:
            found.append(f"{name}: is no JSON: {error}")
            continue
        found += forms.problems(name, data)
    if not args:
        lines = [*forms.book["forms"], *forms.book["no_record"]]
        found += [f"{FORMS}: no file fits {one['paths']}; take the line out" for one in lines if not any(re.search(one["paths"], f) for f in every)]
    for one in found:
        print("ERROR", one)
    print(f"forms: {len(args or every)} records, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
