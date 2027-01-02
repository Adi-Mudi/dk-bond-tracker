"""Each fault that came back names its test and the check that runs it (docs/build/fault-list.json, issue 705).

Usage: check_fault_list.py                looks at every line
       check_fault_list.py renew "NAME"   the text of this test was changed on purpose and read: writes its new sum
exit 1: a named test no longer exists or has another text than its sum, a conftest.py or flutter_test_config.dart above it
is another one, or a line says less than the code. The sum holds the own text of the test, not the one of its helpers.
It reads the code and runs no test: that a test really ran and passed is seen in the result list, by check_ran.py.
"""

import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = "docs/build/fault-list.json"
# the folder of a test and the check that runs it; test_phone_jobs.py compares the workflows of these checks with their form
CHECKS = (
    ("tests/", "test"),
    ("apps/backend/tests/", "engine-tests"),
    ("apps/frontend/test/", "app-tests"),
    ("apps/frontend/integration_test/", "journey-tests"),
    ("config/scripts/journeys.sh", "journey-tests"),
    ("config/scripts/two_apps.sh", "journey-tests"),
)
WITHOUT_NOTES = re.compile(r"(^|\s)#.*$", re.MULTILINE)
DART_TEST = re.compile(
    r"""^[ \t]*(?:test|testWidgets)\(\s*((?:(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*)+)""",
    re.MULTILINE,
)
DART_TEXT = re.compile(r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)\"""")
SENTENCE = " (when only a sentence reads like a call of it, use another word there)"
# a name counts where the shell calls it, not in a sentence of an echo
SHELL_CALL = r"(?:^|[;&|(!{{]|\b(?:then|do|else|if|elif|while|until|time|trap|function)\b)\s*{}(?![\w-])"
SILENT = "reportTestException"


def python_names(tree):
    """Every name in the code, as often as it stands there; the words of a text are none."""
    for one in ast.walk(tree):
        for key in ("id", "attr", "name", "asname", "arg"):
            if isinstance(word := getattr(one, key, None), str):
                yield word


def python_tests(text):
    """{name: (its own text, why it is off)} of the functions of the file; one inside a class does not count."""
    tree, lines = ast.parse(text), text.splitlines()
    names = list(python_names(tree))
    out = {}
    for one in tree.body:
        if isinstance(one, ast.FunctionDef | ast.AsyncFunctionDef) and one.name.startswith("test"):
            first = min([one.lineno, *(mark.lineno for mark in one.decorator_list)])
            twice = "its name stands there twice" if names.count(one.name) > 1 else None
            out[one.name] = ("\n".join(lines[first - 1 : one.end_lineno]), twice)
    return out


def indent(line):
    return len(line) - len(line.lstrip())


def dart_heads(lines, at):
    """The heads of the blocks that hold this line, a whole list of a loop too."""
    depth, heads, in_head = indent(lines[at]), [], False
    for line in reversed(lines[:at]):
        if in_head or indent(line) < depth:
            heads.append(line)
            # "]) {" ends a head that began some lines before
            in_head = indent(line) > depth if in_head else line.lstrip()[0] in ")]}"
            depth = min(depth, indent(line))
    return heads[::-1]


def dart_tests(text):
    """{name: (its own text with the heads around it and the calls of its function, why it is off)}.

    The format of Dart sets where a test ends: at the first line that closes something and stands as far left as its
    beginning. A line that begins with // does not count."""
    lines = [one for one in text.splitlines() if one.strip() and not one.lstrip().startswith("//")]
    text = "\n".join(lines)
    out = {}
    for one in DART_TEST.finditer(text):
        name = "".join(a or b for a, b in DART_TEXT.findall(one[1]))
        at = text.count("\n", 0, one.start())
        end = at
        while not lines[end].endswith(";") or indent(lines[end]) != indent(lines[at]):
            end += 1
        heads = dart_heads(lines, at)
        calls = []
        if (holder := re.match(r"(?:\w+ )?(\w+)\(\) ", heads[0]) if heads else None) and holder[1] != "main":
            calls = [line for line in lines if re.search(rf"\b{holder[1]}\b", line) and line != heads[0]]
        off = ("its name stands there twice" if name in out else None) or (
            "it stands in a text" if any(text[: one.start()].count(q) % 2 for q in ("'''", '"""')) else None
        )
        out[name] = ("\n".join([*calls, *heads, *lines[at : end + 1]]), off)
    return out


def shell_parts(text):
    """{name: (its own text and every line that names it, why it is off)} of the functions."""
    text = WITHOUT_NOTES.sub(r"\1", text)
    out = {}
    for one in re.finditer(r"^(\w+)\(\) *[{(](?:.*[})]$|.*\n(?:.*\n)*?[})])", text, re.MULTILINE):
        rest = text[: one.start()] + text[one.end() :]
        calls = [line for line in rest.splitlines() if re.search(SHELL_CALL.format(one[1]), line)]
        off = None if calls else "nothing calls it"
        if one[1] in out or any(re.match(rf"\s*(function +)?{one[1]} *\(\)", line) for line in calls):
            off = "its name stands there twice"
        out[one[1]] = ("\n".join([one[0], *calls]), off)
    return out


READERS = {".py": python_tests, ".dart": dart_tests, ".sh": shell_parts}


def tests_of(file):
    return READERS[file.suffix](file.read_text(encoding="utf-8")) if file.is_file() and file.suffix in READERS else {}


def sum_of(text):
    return hashlib.sha256(text.encode()).hexdigest()


def rulers(file, root):
    """{path: its sum} of each file that rules every test below it: in the folder of this test file and in each one above."""
    name = {".py": "conftest.py", ".dart": "flutter_test_config.dart"}.get(Path(file).suffix)
    found = [root / folder / name for folder in Path(file).parents] if name else []
    return {one.relative_to(root).as_posix(): sum_of(one.read_text(encoding="utf-8")) for one in found if one.is_file()}


def ruled_anew(test, book, root):
    """A file that rules this test and is new, changed or gone since the list was renewed."""
    now = rulers(test["file"], root)
    above = {folder.as_posix() for folder in Path(test["file"]).parents}
    was = {one: its for one, its in book.get("beside", {}).items() if Path(one).parent.as_posix() in above}
    was = {one: its for one, its in was.items() if Path(one).suffix == Path(test["file"]).suffix}
    return next((one for one in sorted({*now, *was}) if now.get(one) != was.get(one)), None)


def silent_failures(root):
    """Dart tests that set reportTestException decide alone if a failed test is told."""
    files = (
        one
        for folder in ("test", "integration_test")
        for one in sorted((root / "apps/frontend" / folder).rglob("*.dart"))
    )
    return [f"{one.relative_to(root)} says {SILENT}" for one in files if SILENT in one.read_text(encoding="utf-8")]


def check_gap(test):
    """Is the named check the one that runs this file?"""
    check = next((check for folder, check in CHECKS if test["file"].startswith(folder)), None)
    if check is None:
        return f"no check runs {test['file']}"
    return None if test["check"] == check else f"{test['file']} is run by {check}, not by {test['check']}"


def problems(book, root=ROOT):
    out, seen = silent_failures(root), set()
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
            found = tests_of(root / test["file"]).get(test["name"])
            beside = SENTENCE if test["file"].endswith(".sh") else ""
            if state != "guarded":
                if found is not None:
                    out.append(f"{who}: {state}, but {test['name']!r} is in {test['file']} now: say guarded")
            elif found is None:
                out.append(f"{who}: {test['file']} has no test {test['name']!r}")
            elif off := found[1]:
                out.append(f"{who}: the test {test['name']!r} is switched off: {off}")
            elif sum_of(found[0]) != test.get("sha256"):
                out.append(
                    f"{who}: {test['file']}: {test['name']!r} has another text; read it, then renew its sum{beside}"
                )
            elif other := ruled_anew(test, book, root):
                out.append(
                    f"{who}: {other} rules {test['name']!r} and is not the file that was read; read it, then renew this test"
                )
            elif gap := check_gap(test):
                out.append(f"{who}: {gap}")
    return out


def renew(name, file=ROOT / RECORD, root=ROOT):
    """Writes the sum of the named test anew, after a person or a reader looked at its new text."""
    book, done = json.loads(file.read_text(encoding="utf-8")), 0
    for test in (one for fault in book["faults"] for one in fault["tests"] if one["name"] == name):
        found = tests_of(root / test["file"]).get(name)
        if found is None or found[1]:
            print(f"RED {test['file']}: {name!r} is {found[1] if found else 'not there'}")
            return 1
        test["sha256"], done = sum_of(found[0]), done + 1
        while other := ruled_anew(test, book, root):
            beside = book.setdefault("beside", {})
            beside.pop(other, None)
            beside |= {one: its for one, its in rulers(test["file"], root).items() if one == other}
    if done:
        file.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name}: {done} line(s) of the list have its new sum")
    return 0 if done else 1


def main(args):
    if len(args) == 2 and args[0] == "renew":
        return renew(args[1])
    if args:
        print(__doc__)
        return 2
    book = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))
    bad = problems(book)
    for one in bad:
        print("RED", one)
    states = [one["state"] for one in book["faults"]]
    print(f"{len(states)} faults: " + ", ".join(f"{states.count(one)} {one}" for one in ("guarded", "waiting", "open")))
    print(
        "journey-tests does not stop a merge yet: journeys-green is no required check of feat (#705 plans this setting)"
    )
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
