"""Every part of the architecture model has one ID: in nodes.json, in workspace.dsl and in the pictures.

Usage: python3 -B config/scripts/check_nodes.py [architecture folder]
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PART = re.compile(r'^\s*\w+ = (?:person|softwareSystem|container) "([^"]+)" "(?:([A-Z]{3}-\d\d): )?', re.M)
OUTER, INNER = ("context.svg", ("PER", "SYS", "EXT")), ("containers.svg", ("CNT",))
PARTS = ("front end", "back end", "database")


def problems(folder):
    register = json.loads((folder / "nodes.json").read_text(encoding="utf-8"))
    rows = register["nodes"]
    ids = [row["id"] for row in rows]
    out = [f"{one}: used {ids.count(one)} times" for one in sorted(set(ids)) if ids.count(one) > 1]
    out += [
        f"{row['id']}: the prefix is not {row['kind']}"
        for row in rows
        if register["prefixes"].get(row["id"][:3]) != row["kind"]
    ]
    out += [
        f"{row['id']}: its parent {row['parent']} is not in the list"
        for row in rows
        if row["parent"] and row["parent"] not in ids
    ]
    parts = [row.get("part") for row in rows]
    out += [f"{part}: {parts.count(part)} records, not 1" for part in PARTS if parts.count(part) != 1]
    drawn = PART.findall((folder / "workspace.dsl").read_text(encoding="utf-8"))
    out += [f"{name}: no ID in workspace.dsl" for name, one in drawn if not one]
    listed = {(row["name"], row["id"]) for row in rows}
    model = {(name, one) for name, one in drawn if one}
    out += [
        f"{name} {one}: only in {where}"
        for left, right, where in ((listed, model, "nodes.json"), (model, listed, "workspace.dsl"))
        for name, one in sorted(left - right)
    ]
    for picture, kinds in (OUTER, INNER):
        shown = (folder / picture).read_text(encoding="utf-8")
        out += [f"{one}: {picture} does not show it" for one in ids if one[:3] in kinds and f"{one}:" not in shown]
    return out


def main(folder=ROOT / "design/architecture"):
    out = problems(Path(folder))
    for one in out:
        print(f"ERROR {one}")
    print(f"architecture IDs: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
