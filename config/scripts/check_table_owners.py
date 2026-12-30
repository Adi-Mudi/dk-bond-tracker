"""Every table of the database has one writer, and only the data access files run statements.

The list `table_writers` in design/backend/layers/layers.json names the files that may write each table; they stand in one
folder. A table that several features change has its writer in shared/db: `shared_writers` names its owner and which file
may call which of its functions, and nobody else may. SQLite has no accounts with rights of their own, so this check stands
in the place of a check of the rights.

Usage: python3 -B config/scripts/check_table_owners.py [folder of the project]
"""

import ast
import configparser
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "apps/backend/src"
RUNS = {"execute", "executemany", "executescript"}
WRITE = re.compile(
    r"\b(INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|DELETE\s+FROM|UPDATE(?:\s+OR\s+\w+)?)\b\s*"
    r"(?:[\"'`\[]?\w+[\"'`\]]?\s*\.\s*)?[\"'`\[]?(\w*)",
    re.I,
)


def tables(root):
    """Every table that the design of the database names."""
    text = (root / "design/db/schema.sql").read_text(encoding="utf-8")
    return set(re.findall(r"^CREATE TABLE (?:IF NOT EXISTS )?(\w+)", text, re.M | re.I))


def stores(root):
    """The names of the data access files, from the layer rules."""
    rules = configparser.ConfigParser(interpolation=None)
    rules.read_string((root / "apps/backend/.importlinter.all.ini").read_text(encoding="utf-8"))
    layers = rules["importlinter:contract:feature-layers"]["layers"]
    line = next(one for one in layers.splitlines() if "repository" in one)
    return set(re.findall(r"\w+", line))


def texts(tree):
    """Every text of the code but the descriptions."""
    said = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
    }
    return [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in said]


def writes(tree, known):
    """(line, table) of each statement that writes; the table is empty when the text does not name it itself."""
    for node in texts(tree):
        for found in WRITE.finditer(node.value):
            verb, name = found[1], found[2].lower()
            if name in known:
                yield node.lineno, name
            elif not name and (verb.lower() != "update" or verb.isupper() or node.value[found.end() :].count(" set ")):
                yield node.lineno, ""


def used_of(tree, module):
    """The names that a file takes from one module of shared/db; "" when it takes the module in another way."""
    path, out, called = f"backend.src.shared.db.{module}", {}, set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == path:
            out |= dict.fromkeys((one.name for one in node.names), node.lineno)
        elif isinstance(node, ast.ImportFrom) and node.module == path.rpartition(".")[0]:
            called |= {one.asname or module for one in node.names if one.name == module}
            out |= dict.fromkeys(("" for one in node.names if one.name == "*"), node.lineno)
        elif isinstance(node, ast.Import):
            out |= dict.fromkeys(("" for one in node.names if one.name == path), node.lineno)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            by_name = isinstance(node.value, ast.Name) and node.value.id in called
            if by_name or getattr(node.value, "attr", "") == module:
                out[node.attr] = node.lineno
    return out


def callers(source, shared):
    """A table that several features change has one file that writes it, an owner, and a list of who may call what."""
    for writer, given in shared.items():
        if not given.get("owner"):
            yield f"{writer}: the design names no owner"
        allowed, found = given["callers"], {}
        for file in sorted(source.rglob("*.py")):
            name = file.relative_to(source).as_posix()
            if name != writer:
                found[name] = used_of(ast.parse(file.read_text(encoding="utf-8")), Path(writer).stem)
        for name, taken in found.items():
            for one in sorted(taken.keys() - set(allowed.get(name, []))):
                yield f"{name}:{taken[one]} may not use {one or 'the whole'} of {writer}, which belongs to {given['owner']}"
        for name, names in allowed.items():
            for one in sorted(set(names) - found.get(name, {}).keys()):
                yield f"{writer}: {name} is named as a caller of {one}, but does not use it"


def problems(root=ROOT):
    design = json.loads((root / "design/backend/layers/layers.json").read_text(encoding="utf-8"))
    writers, shared = design["table_writers"], design["shared_writers"]
    known, data, source, out, used = tables(root), stores(root), root / SOURCE, [], set()
    out += [f"{one}: the design names no writer" for one in sorted(known - writers.keys())]
    out += [f"{one}: a writer is named, but there is no such table" for one in sorted(writers.keys() - known)]
    for table, files in writers.items():
        if len({str(Path(one).parent) for one in files}) > 1:
            out.append(f"{table}: its writers stand in more than one folder")
        out += [
            f"{one}: shared_writers names no owner of {table}"
            for one in files
            if one.startswith("shared/") and one not in shared
        ]
    out += callers(source, shared)
    for file in sorted(source.rglob("*.py")):
        name = file.relative_to(source).as_posix()
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for line, table in writes(tree, known):
            if not table:
                out.append(f"{name}:{line} writes a table that its text does not name")
            elif name not in writers.get(table, []):
                out.append(
                    f"{name}:{line} writes {table}, which belongs to {', '.join(writers.get(table, [])) or 'nobody'}"
                )
            used.add((table, name))
        parts = Path(name).parts
        if parts[:2] == ("shared", "db") or (parts[0] == "features" and len(parts) > 2 and Path(parts[2]).stem in data):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in RUNS:
                out.append(f"{name}:{node.lineno} runs a statement outside the data access files")
    out += [
        f"{table}: {one} is named as its writer, but does not write it"
        for table, files in writers.items()
        for one in files
        if (table, one) not in used
    ]
    return out


def main(args):
    out = problems(Path(args[0]) if args else ROOT)
    for one in out:
        print(f"ERROR {one}")
    print(f"table owners: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
