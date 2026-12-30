"""No SQL text is put together while the engine runs: values are always bound, and every statement is a fixed text.

The first argument of execute, executemany and executescript is a text in the code, or a constant of a module (CAPITALS)
that is made only of such texts: alone, joined with +, or as the values of a dictionary. The database runner may also run
the released files of db/on-device (its function _read).

Usage: python3 -B config/scripts/check_sql.py [folder or file ...]
"""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACES = ("apps/backend/src", "tools/db-changelog/migrate.py")
RUNS = {"execute", "executemany", "executescript"}
# the statements of the released seed files, read from db/on-device, run again when a starting row is missing (FEAT-236)
SEEDS = {("apps/backend/src/features/maintenance/repository.py", "add_data_sources")}


def fixed(node, constants):
    """Is this expression the same text at every run?"""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return fixed(node.left, constants) and fixed(node.right, constants)
    if isinstance(node, ast.Name):
        return node.id in constants
    if isinstance(node, ast.Subscript):
        return fixed(node.value, constants)
    if isinstance(node, ast.Attribute):
        return isinstance(node.value, ast.Name) and f"{node.value.id}.{node.attr}" in constants
    if isinstance(node, ast.Call):  # the released files of db/on-device
        return isinstance(node.func, ast.Name) and node.func.id in {"_read", "_released"}
    if isinstance(node, ast.Dict):
        return all(fixed(value, constants) for value in node.values)
    return False


def constants_of(tree, root):
    """The constants of a module that hold only fixed texts, its own and those it takes from our other modules."""
    found = set()
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("backend.src"):
            folder = root / "apps" / node.module.replace(".", "/")
            for one in node.names:
                file, prefix = (
                    (folder / f"{one.name}.py", f"{one.name}.")
                    if (folder / f"{one.name}.py").is_file()
                    else (folder.with_suffix(".py"), "")
                )
                if file.is_file() and (prefix or one.name.isupper()):
                    theirs = own_constants(ast.parse(file.read_text(encoding="utf-8")).body, set())
                    found |= {prefix + name for name in theirs if prefix or name == one.name}
    return found | own_constants(tree.body, found)


def own_constants(body, known):
    found = set(known)
    for node in body:
        targets = (
            node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        )
        if (
            len(targets) == 1
            and isinstance(targets[0], ast.Name)
            and targets[0].id.isupper()
            and node.value
            and fixed(node.value, found)
        ):
            found.add(targets[0].id)
    return found


def local_texts(function, constants):
    """Names that a function sets once, to a fixed text."""
    sets = [n for n in ast.walk(function) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
    names = [n.id for n in sets]
    return {
        n.targets[0].id
        for n in ast.walk(function)
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and names.count(n.targets[0].id) == 1
        and fixed(n.value, constants)
    }


def problems(name, text, root=ROOT):
    tree = ast.parse(text)
    constants = constants_of(tree, root)
    inside = {}
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            known = {"sql"} if (str(name), function.name) in SEEDS else local_texts(function, constants)
            for node in ast.walk(function):
                inside.setdefault(node, set()).update(known)
    return [
        f"{name}:{node.lineno} builds its SQL text while it runs"
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in RUNS
        and node.args
        and not fixed(node.args[0], constants | inside.get(node, set()))
    ]


def main(places):
    files = [
        f for p in places or PLACES for f in (sorted((ROOT / p).rglob("*.py")) if (ROOT / p).is_dir() else [ROOT / p])
    ]
    out = [one for f in files for one in problems(f.relative_to(ROOT), f.read_text(encoding="utf-8"))]
    for one in out:
        print(f"ERROR {one}")
    print(f"SQL texts: {len(files)} files, {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
