"""Each fault that came back names its test and the check that runs it (docs/build/fault-list.json, issue 705).

Usage: check_fault_list.py                looks at every line
       check_fault_list.py renew "NAME"   the text of this test was changed on purpose and read: writes its new sum
exit 1: a named test no longer exists, is switched off or has another text than its sum, its check does not run it, or a
line says less than the code. The sum holds the own text of the test, not the one of its helpers.
It reads the code and the workflows and runs no test.
"""

import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = "docs/build/fault-list.json"
PHONES = ".github/workflows/journey-tests.yml"
# the folder of a test, the check that runs it, and the words of the workflow that show it
CHECKS = (
    ("tests/", "test", ".github/workflows/ci.yml", "pytest tests "),  # ALL_TESTS says more about it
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
        "journey-tests",
        PHONES,
        "build_android.sh journeys",
    ),
    ("config/scripts/", "journey-tests", PHONES, None),
)
# the whole line that runs every test of a folder: one more word, for example --ignore, can take out a named one. What the
# lines of the Makefile leave out is seen in the result list (check_ran.py)
ALL_TESTS = {
    "test": (".github/workflows/ci.yml", ("rc=0; python3 -m pytest tests -q -m 'not remote' || rc=$?",)),
}
NEW_LINE = "a new line that still runs all of them goes into ALL_TESTS of check_fault_list.py"
BUILDS = "config/scripts/build_android.sh"  # the workflow calls it, and it calls the other phone scripts
JOURNEYS = "config/scripts/journeys.sh"  # it starts the parts of the journeys
WITHOUT_NOTES = re.compile(r"(^|\s)#.*$", re.MULTILINE)
DART_TEST = re.compile(
    r"""^[ \t]*(?:test|testWidgets)\(\s*((?:(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*)+)""",
    re.MULTILINE,
)
DART_TEXT = re.compile(r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)\"""")
SENTENCE = " (when only a sentence reads like a call of it, use another word there)"
# a name counts where the shell calls it, not in a sentence of an echo
SHELL_CALL = r"(?:^|[;&|(!{{]|\b(?:then|do|else|if|elif|while|until|time|trap|function)\b)\s*{}(?![\w-])"
# a file with a named test holds none of these words: each can switch off a test without a change of its own text
PYTHON_OFF = set(
    "pytestmark skip skipif xfail importorskip SkipTest skipTest __test__ collect_ignore collect_ignore_glob "
    "pytest_collection_modifyitems pytest_ignore_collect pytest_runtest_setup pytest_runtest_call pytest_pyfunc_call".split()
)
DART_OFF = re.compile(
    r"\bskip:(?!\s*false\b)|@Skip\b|@Tags\b|\btags:|@TestOn\b|\btestOn:|\bsolo:|\bmarkTestSkipped\b|/\*"
)
# what the two looks above and below do not read: a text in one line, a note at the end of a line, a function in one line
DART_WORDS = re.compile(
    r"""('''|\"\"\")|r'[^'\n]*'|r"[^"\n]*"|'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|//.*""",
)
DART_ONE_LINE = re.compile(r"^(\s*(?!if\b|for\b|while\b|switch\b|else\b|do\b|try\b)\w.*\) (?:async )?)\{[^{}]*\}$")
SILENT = "reportTestException"
ANOTHER_WAY = "write it in another way, or put the named test into a file of its own"
DART_LEFT = re.compile(r"\b(return|break|continue)\b")  # before a test, in the block that holds it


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
    off = next((f"the file says {one}, {ANOTHER_WAY}" for one in names if one in PYTHON_OFF), None)
    out = {}
    for one in tree.body:
        if isinstance(one, ast.FunctionDef | ast.AsyncFunctionDef) and one.name.startswith("test"):
            first = min([one.lineno, *(mark.lineno for mark in one.decorator_list)])
            twice = "its name stands there twice" if names.count(one.name) > 1 else None
            out[one.name] = ("\n".join(lines[first - 1 : one.end_lineno]), off or twice)
    return out


def indent(line):
    return len(line) - len(line.lstrip())


def dart_code(text):
    return DART_WORDS.sub(lambda one: one[1] or "", text)


def dart_blocks(lines, at):
    """The heads of the blocks that hold this line, a whole list of a loop too, and whether one of them is left before it."""
    depth, heads, deeper, left, in_head = indent(lines[at]), [], [], False, False
    for line in reversed(lines[:at]):
        if in_head or indent(line) < depth:
            heads.append(line)
            # "]) {" ends a head that began some lines before
            in_head = indent(line) > depth if in_head else line.lstrip()[0] in ")]}"
            depth, deeper = min(depth, indent(line)), []
        elif indent(line) > depth:
            deeper.append(line)
        else:
            inside = deeper if re.match(r"\s*(\} else|if|for|while|switch|try|do)\b", line) else []
            left = left or any(DART_LEFT.search(DART_ONE_LINE.sub(r"\1", dart_code(one))) for one in (line, *inside))
            deeper = []
    return heads[::-1], left


def dart_tests(text):
    """{name: (its own text with the heads around it and the calls of its function, why it is off)}.

    The format of Dart sets where a test ends: at the first line that closes something and stands as far left as its
    beginning. A line that begins with // does not count."""
    lines = [one for one in text.splitlines() if one.strip() and not one.lstrip().startswith("//")]
    text = "\n".join(lines)
    word = DART_OFF.search(dart_code(text))
    out = {}
    for one in DART_TEST.finditer(text):
        name = "".join(a or b for a, b in DART_TEXT.findall(one[1]))
        at = text.count("\n", 0, one.start())
        end = at
        while not lines[end].endswith(";") or indent(lines[end]) != indent(lines[at]):
            end += 1
        heads, left = dart_blocks(lines, at)
        calls = []
        if (holder := re.match(r"(?:\w+ )?(\w+)\(\) ", heads[0]) if heads else None) and holder[1] != "main":
            calls = [line for line in lines if re.search(rf"\b{holder[1]}\b", line) and line != heads[0]]
            left = left or not calls
        off = (
            (f"the file says {word[0]}, {ANOTHER_WAY}" if word else None)
            or ("its name stands there twice" if name in out else None)
            or ("nothing comes to it, or move the return, break or continue behind the test" if left else None)
            or ("it stands in a text" if any(text[: one.start()].count(q) % 2 for q in ("'''", '"""')) else None)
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


def switched_off_beside(file, root):
    """A conftest.py of its folder or of a folder above can switch off a test too."""
    for folder in (root / file).parents:
        if file.endswith(".py") and folder.is_relative_to(root) and (beside := folder / "conftest.py").is_file():
            tree = ast.parse(beside.read_text(encoding="utf-8"))
            if word := next((one for one in python_names(tree) if one in PYTHON_OFF), None):
                return f"{beside.relative_to(root)} says {word}"
    return None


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


def shortened(check, root):
    """The line that runs every test of this check and does not stand there any more, or not alone."""
    file, wanted = ALL_TESTS[check]
    text = WITHOUT_NOTES.sub(r"\1", (root / file).read_text(encoding="utf-8"))
    lines = [one.strip() for one in text.splitlines()]
    for line in wanted:
        if [one for one in lines if one.split(" ")[0] == line.split(" ")[0]] != [line] or "PYTEST_ADDOPTS" in text:
            return line
    return None


def check_gap(test, root):
    """Why the named check does not run this test."""
    file = test["file"]
    place = next((one for one in CHECKS if file.startswith(one[0])), None)
    if place is None:
        return f"no check runs {file}"
    _, check, flow, words = place
    if test["check"] != check:
        return f"{file} is run by {check}, not by {test['check']}"
    runs = WITHOUT_NOTES.sub(r"\1", (root / flow).read_text(encoding="utf-8"))
    if check in ALL_TESTS and (other := shortened(check, root)):
        return f"{ALL_TESTS[check][0]} no longer runs all of {place[0]} with the line: {other} ({NEW_LINE})"
    if words is None and BUILDS in runs:
        runs += (root / BUILDS).read_text(encoding="utf-8")
    if (words or f"{file}") not in runs:
        return f"{flow} does not run {words or file}"
    if file.startswith("apps/frontend/integration_test/"):
        part = part_of((root / file).read_text(encoding="utf-8"), test["name"])
        if part not in journey_parts((root / JOURNEYS).read_text(encoding="utf-8")):
            return f"{JOURNEYS} does not run part {part} of {file}, which holds {test['name']!r}"
    return None


def journey_cases(dart):
    """{part: its function}, as main of the journeys chooses between them."""
    return dict(re.findall(r"^ *case '(\d+)':\n *(\w+)\(\);", dart, re.MULTILINE))


def part_of(dart, name):
    """The part of the journeys that holds this test, or None."""
    own = dart_tests(dart)[name][0]
    return next(
        (part for part, holder in journey_cases(dart).items() if re.search(rf"^void {holder}\(\) ", own, re.MULTILINE)),
        None,
    )


def spelled_out(loop):
    return "; ".join(loop[2].replace('"$part"', part) for part in loop[1].split())


def journey_parts(script):
    """The parts that the phone script starts and whose end it reads; test_journeys_script.py proves it by running the script."""
    script = WITHOUT_NOTES.sub(r"\1", script)
    script = re.sub(r"\bfor part in ([\d ]+); do (.*?); done", spelled_out, script)
    started = set(re.findall(r"(?<![\w-])start (\d+)\b", script))
    return started & set(re.findall(r"(?<![\w-])finish (\d+) (?:passed|closed)\b", script))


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
            elif off := found[1] or switched_off_beside(test["file"], root):
                out.append(f"{who}: the test {test['name']!r} is switched off: {off}")
            elif sum_of(found[0]) != test.get("sha256"):
                out.append(
                    f"{who}: {test['file']}: {test['name']!r} has another text; read it, then renew its sum{beside}"
                )
            elif other := ruled_anew(test, book, root):
                out.append(
                    f"{who}: {other} rules {test['name']!r} and is not the file that was read; read it, then renew this test"
                )
            elif gap := check_gap(test, root):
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
