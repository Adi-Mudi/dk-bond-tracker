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
DART = re.compile(r"^\s*(?:import|export)\s+'package:(\w+)/", re.M)


def of_the_app(root, folder=APP):
    """(file, library) for each import in the app; the words of the app are written by Flutter itself."""
    for file in sorted((root / folder).rglob("*.dart")):
        name = file.relative_to(root).as_posix()
        if not name.startswith(f"{APP}/l10n/app_localizations"):
            yield from ((name, one) for one in DART.findall(file.read_text(encoding="utf-8")))


def of_the_engine(root, folder=ENGINE):
    for file in sorted((root / folder).rglob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [one.name for one in node.names] if isinstance(node, ast.Import) else []
            names += [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
            for one in names:
                if (top := one.split(".")[0]) not in sys.stdlib_module_names:
                    yield file.relative_to(root).as_posix(), top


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
    return sorted(set(out))


def main(root=ROOT):
    out = problems(Path(root))
    for one in out:
        print(f"ERROR {one}")
    print(f"library doors: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
