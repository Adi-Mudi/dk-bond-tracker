"""Each fault that came back names its test and the check that runs it (docs/build/fault-list.json, issue 705).

Usage: check_fault_list.py
exit 1: a named test no longer exists or is switched off, its check does not run it, or a line says less than the code.
It reads the code and the workflows and runs no test.
"""

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = "docs/build/fault-list.json"
PHONES = ".github/workflows/journey-tests.yml"
# the folder of a test, the check that runs it, and the words of the workflow that show it
CHECKS = (
    ("tests/", "test", ".github/workflows/ci.yml", "pytest tests "),
    (
        "apps/backend/tests/",
        "engine-tests",
        ".github/workflows/code-checks.yml",
        "make coverage-engine",
    ),
    (
        "apps/frontend/test/",
        "app-tests",
        ".github/workflows/code-checks.yml",
        "make coverage-app",
    ),
    (
        "apps/frontend/integration_test/",
        "Android API 28, 36",
        PHONES,
        "build_android.sh journeys",
    ),
    ("config/scripts/", "First on Android API 28, 36", PHONES, None),
)
DART_TEST = re.compile(
    r"""^\s*(?:test|testWidgets)\(\s*((?:(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*)+)""",
    re.MULTILINE,
)
DART_TEXT = re.compile(r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)\"""")


def python_tests(text):
    """{name: switched off?} of the tests that pytest finds: functions of the file and of its classes."""
    tree = ast.parse(text)
    holders = [tree, *(one for one in tree.body if isinstance(one, ast.ClassDef))]
    return {
        one.name: any(re.search(r"\b(skip|skipif|xfail)\b", ast.unparse(mark)) for mark in one.decorator_list)
        for holder in holders
        for one in holder.body
        if isinstance(one, ast.FunctionDef | ast.AsyncFunctionDef) and one.name.startswith("test")
    }


def dart_tests(text):
    """{name: switched off?}. A name can stand in several pieces; a line that begins with // holds no test."""
    text = re.sub(r"^\s*//.*$", "", text, flags=re.MULTILINE)
    whole = re.search(r"^@(Skip|Tags\(\[.*not-built)", text, re.MULTILINE) is not None
    found = list(DART_TEST.finditer(text))
    out = {}
    for one, after in zip(found, [*found[1:], None], strict=True):
        name = "".join(a or b for a, b in DART_TEXT.findall(one[1]))
        body = text[one.end() : after.start() if after else len(text)]
        out[name] = whole or re.search(r"\bskip:(?!\s*false)", body) is not None
    return out


def shell_parts(text):
    return dict.fromkeys(re.findall(r"^(\w+)\(\) *[{(]", text, re.MULTILINE), False)


READERS = {".py": python_tests, ".dart": dart_tests, ".sh": shell_parts}


def tests_of(file):
    return READERS[file.suffix](file.read_text(encoding="utf-8")) if file.is_file() and file.suffix in READERS else {}


def check_gap(test, root):
    """Why the named check does not run this test."""
    file = test["file"]
    place = next((one for one in CHECKS if file.startswith(one[0])), None)
    if place is None:
        return f"no check runs {file}"
    _, check, flow, words = place
    if test["check"] != check:
        return f"{file} is run by {check}, not by {test['check']}"
    if (words or f"{file} ") not in (root / flow).read_text(encoding="utf-8"):
        return f"{flow} does not run {words or file}"
    return None


def problems(book, root=ROOT):
    out, seen = [], set()
    for one in book["faults"]:
        who, state = one["id"], one["state"]
        if who in seen:
            out.append(f"{who}: stands here twice")
        seen.add(who)
        if state == "guarded" and not one["tests"]:
            out.append(f"{who}: guarded, but no test is named")
        if state != "guarded" and not one.get("why"):
            out.append(f"{who}: {state}, and nothing says why")
        for test in one["tests"]:
            off = tests_of(root / test["file"]).get(test["name"])
            if state != "guarded":
                if off is not None:
                    out.append(f"{who}: {state}, but {test['name']!r} is in {test['file']} now: say guarded")
            elif off is None:
                out.append(f"{who}: {test['file']} has no test {test['name']!r}")
            elif off:
                out.append(f"{who}: the test {test['name']!r} is switched off")
            elif gap := check_gap(test, root):
                out.append(f"{who}: {gap}")
    return out


def main():
    book = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))
    bad = problems(book)
    for one in bad:
        print("RED", one)
    states = [one["state"] for one in book["faults"]]
    print(f"{len(states)} faults: " + ", ".join(f"{states.count(one)} {one}" for one in ("guarded", "waiting", "open")))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
