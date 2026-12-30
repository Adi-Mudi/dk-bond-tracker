"""Every outside library is imported in one own file only, its door; all other code uses that file.

config/settings/app/library-doors.json names the door of each library. So another library can take its place behind the
door, and no other file changes. A library without a door, and a door without its library, are problems too.
Tests use the same doors; a library that a test replaces by something invented has one test door for that.

Usage: python3 -B config/scripts/check_wrappers.py [project folder]
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOORS = "config/settings/app/library-doors.json"
APP, ENGINE = "apps/frontend/lib", "apps/backend/src"
APP_TESTS, ENGINE_TESTS = ("apps/frontend/test", "apps/frontend/integration_test"), ("apps/backend/tests",)
DIRECTIVE = re.compile(r"(?:^|(?<=;))\s*(?:import|export|part)\b([^;]*);", re.M)
COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
WORDS = "lib/l10n/app_localizations"  # Flutter writes these files from the texts app_<language>.arb
LOADERS = {"importlib", "imp", "pkgutil", "runpy"}  # they load code by a name


def libraries_of(text):
    """Every library of the import lines, whatever quotes they have and also after an `if`."""
    for line in DIRECTIVE.findall(COMMENT.sub(" ", text)):
        yield from re.findall(r"""package:(\w+)/""", re.sub(r"""["']\s*r?["']""", "", line))


def written_by_flutter(root):
    app = (root / APP).parent
    languages = [file.stem.removeprefix("app_") for file in (app / "lib/l10n").glob("app_*.arb")]
    return {app / f"{WORDS}.dart", *(app / f"{WORDS}_{one}.dart" for one in languages)}


def of_the_app(root, folder=APP):
    """(file, library) for each import in the app; the words of the app are written by Flutter itself."""
    for file in sorted(set((root / folder).rglob("*.dart")) - written_by_flutter(root)):
        name = file.relative_to(root).as_posix()
        yield from ((name, one) for one in libraries_of(file.read_text(encoding="utf-8")))


def named_in(node):
    """The modules that this piece of code brings in, also those that it loads by a name in quotes."""
    if isinstance(node, ast.Import):
        return [one.name for one in node.names]
    if isinstance(node, ast.ImportFrom):
        return [] if node.level else [node.module or ""]
    if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
        called = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if called in ("import_module", "__import__", "find_spec", "run_module"):
            return [str(node.args[0].value).lstrip(".") or "."]
    return []


def of_the_engine(root, folder=ENGINE):
    for file in sorted((root / folder).rglob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            for one in named_in(node):
                if (top := one.split(".")[0]) not in sys.stdlib_module_names:
                    yield file.relative_to(root).as_posix(), top


def loads_by_name(root):
    """Files of the engine that can load code by a name that is put together: no look at the imports sees that."""
    for file in sorted((root / ENGINE).rglob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            is_loader = any(one.split(".")[0] in LOADERS for one in named_in(node))
            if is_loader or (isinstance(node, ast.Name) and node.id in ("__import__", "exec", "eval", "__builtins__")):
                yield file.relative_to(root).as_posix()
                break


def problems(root):
    given = json.loads((root / DOORS).read_text(encoding="utf-8"))
    out = []
    own_tests = {file.stem for folder in ENGINE_TESTS for file in (root / folder).rglob("*.py")}
    for part, field, own, found in (
        ("app", "doors", set(), of_the_app(root)),
        ("app", "test_doors", set(given["app"]["tools"]), (one for at in APP_TESTS for one in of_the_app(root, at))),
        ("engine", "doors", set(), of_the_engine(root)),
        (
            "engine",
            "test_doors",
            set(given["engine"]["tools"]) | own_tests,
            (one for at in ENGINE_TESTS for one in of_the_engine(root, at)),
        ),
    ):
        doors, own, seen = given[part][field], own | set(given[part]["own"]), set()
        for file, library in found:
            if library in own:
                continue
            seen.add(library)
            if library not in doors:
                out.append(f"{file}: {library} has no door in {DOORS} ({field})")
            elif file != doors[library]:
                out.append(f"{file}: only {doors[library]} imports {library}")
        out += [f"{doors[one]}: the door of {one} does not import it" for one in sorted(set(doors) - seen)]
    allowed = given["engine"].get("loads_by_name", {})
    found = set(loads_by_name(root))
    out += [f"{one}: only {', '.join(allowed) or 'no file'} loads code by a name" for one in found - set(allowed)]
    out += [f"{one}: it loads no code by a name any more" for one in set(allowed) - found]
    return sorted(set(out))


def main(root=ROOT):
    out = problems(Path(root))
    for one in out:
        print(f"ERROR {one}")
    print(f"library doors: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
