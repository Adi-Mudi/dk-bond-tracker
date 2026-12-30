"""The waiting times of one path fit into each other: the steps together never wait longer than the one who asked.

The plan is time_plan in design/nfr/nfr-design.json. Each row names the file and the setting where its time really
stands, and this program reads it there. A time of the app without a row in the plan is a problem too.

Usage: python3 -B config/scripts/check_time_plan.py [project folder]
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = "design/nfr/nfr-design.json"
APP = "config/settings/app/app-settings.json"


def inside(value, names):
    """The values under a dotted name; * stands for every name on that level."""
    if not names:
        return [value]
    found = value.values() if names[0] == "*" else [value[names[0]]]
    return [one for part in found for one in inside(part, names[1:])]


def in_code(text, name):
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(one, ast.Name) and one.id == name for one in node.targets):
            value = ast.literal_eval(node.value)
            return [int(value.rpartition(" = ")[2]) if isinstance(value, str) else value]
    raise KeyError(name)


def real(root, place):
    """The time that stands at "file::name", the longest one when several files or names fit."""
    files, name = place.split("::")
    found = []
    for file in sorted(root.glob(files)):
        text = file.read_text(encoding="utf-8")
        if file.suffix == ".json":
            found += inside(json.loads(text), name.split("."))
        elif file.suffix == ".sql":
            found += [int(one) for one in re.findall(rf"^PRAGMA {name} = (\d+);", text, re.M)]
        else:
            found += in_code(text, name)
    return max(found)


def milliseconds(root, row):
    return round(real(root, row["set_in"]) * (1000 if row.get("unit") == "s" else 1) * row.get("times", 1))


def problems(root):
    out = []
    plan = json.loads((root / PLAN).read_text(encoding="utf-8"))["time_plan"]["paths"]
    for path in plan:
        rows = [path["budget"], *path["steps"]]
        for row in rows:
            try:
                there = milliseconds(root, row)
            except (KeyError, ValueError, TypeError) as error:
                out.append(f"{path['id']}: {row['set_in']} is not there ({type(error).__name__})")
                continue
            if there != row["ms"]:
                out.append(f"{path['id']}: the plan says {row['ms']} ms, {row['set_in']} says {there} ms")
        total = sum(row["ms"] for row in path["steps"])
        if total > path["budget"]["ms"]:
            out.append(f"{path['id']}: its steps wait {total} ms together, more than {path['budget']['ms']} ms")
        if not path["steps"] and not path.get("later"):
            out.append(f"{path['id']}: it has no step and no feature that brings them later")
    planned = {path["budget"]["set_in"] for path in plan}
    for name in json.loads((root / APP).read_text(encoding="utf-8"))["wait_ms"]:
        if f"{APP}::wait_ms.{name}" not in planned:
            out.append(f"{APP}: wait_ms.{name} is not in the plan")
    return out


def main(root=ROOT):
    out = problems(Path(root))
    for one in out:
        print(f"ERROR {one}")
    print(f"time plan: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
