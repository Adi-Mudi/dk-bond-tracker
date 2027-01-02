"""Did the tests of docs/build/fault-list.json really run and pass? It reads the result list that the run wrote (issue 705).

Usage: check_ran.py <check> <result list>    check: test or engine-tests (JUnit XML of pytest, with -o junit_family=xunit1)
                                             or app-tests (the JSON lines of flutter test --file-reporter)
exit 1: the list is missing, broken or not finished, a test in it failed, a named test of this check did not run, was
skipped or has fewer passed cases than the fault list says, or check_fault_list.py is red.
The workflow calls it in a step of its own, so no script, Makefile or conftest.py can jump over it.
"""

import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves out this folder
import check_fault_list

ROOT = Path(__file__).resolve().parents[2]
PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"
# a pytest run names its files from its own top folder
TOPS = {"test": "tests/", "engine-tests": "apps/backend/"}
# without the word of this test nobody knows that the others ran: --setup-only writes every test as passed
BAITS = {
    "test": ("tests/integration/test_this_run.py", "test_this_run_really_runs_its_tests"),
    "engine-tests": ("apps/backend/tests/test_feat236_this_run.py", "test_this_run_really_runs_its_tests"),
}
LOCK = "test/feat236_test_app_without_lock_test.dart"  # release_tests.sh runs it as the real app and as the TEST app
DART_VALUE = re.compile(r"(?<!\\)\$(?:\w+|\{[^}]*\})")


class Broken(Exception):
    """The list does not say how the run ended."""


def of_pytest(check, text):
    """[(file, name without its group, group, how it ended)] and what is wrong with the whole run."""
    out, ran = [], False
    for one in ElementTree.fromstring(text).iter("testcase"):  # noqa: S314 - written by our own run
        file = TOPS[check] + one.get("file") if one.get("file") else ""
        name, holder = one.get("name", ""), one.get("classname", "")
        group = holder.removeprefix((one.get("file") or "").removesuffix(".py").replace("/", ".")).strip(".")
        failed = one.find("failure") is not None or one.find("error") is not None
        state = FAILED if failed else SKIPPED if one.find("skipped") is not None else PASSED
        out.append((file, name, group, state))
        words = {(word.get("name"), word.get("value")) for word in one.iter("property")}
        ran = ran or ((file, name) == BAITS[check] and state == PASSED and ("ran", "yes") in words)
    return out, [] if ran else [f"the run did not run its tests: the word of {BAITS[check][0]} is missing"]


def of_flutter(text, root):
    """The same out of the lines of Flutter. The name of a test begins with the names of its groups."""
    suites, groups, tests, out, end = {}, {}, {}, [], None
    for line in text.splitlines():
        one = json.loads(line)
        if one["type"] == "suite":
            suites[one["suite"]["id"]] = Path(one["suite"]["path"]).relative_to(root).as_posix()
        elif one["type"] == "group":
            groups[one["group"]["id"]] = one["group"]["name"]
        elif one["type"] == "testStart":
            tests[one["test"]["id"]] = one["test"]
        elif one["type"] == "testDone" and not (one["hidden"] and one["result"] == "success"):
            test = tests[one["testID"]]
            group = next((groups[n] for n in reversed(test["groupIDs"]) if groups[n]), "")
            name = test["name"].removeprefix(group).strip().replace(f"{root}/", "")
            state = FAILED if one["result"] != "success" else SKIPPED if one["skipped"] else PASSED
            out.append((suites[test["suiteID"]], name, group, state))
        elif one["type"] == "done":
            end = one["success"]
    if end is None:
        raise Broken("the run did not come to its end")
    return out, [] if end else ["the run itself says that it failed"]


def read(check, ran, root=ROOT):
    """The tests of the list, and what is wrong with the whole run. Raises Broken."""
    try:
        text = ran.read_text(encoding="utf-8")
        tests, bad = of_pytest(check, text) if check in TOPS else of_flutter(text, root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ElementTree.ParseError) as fault:
        raise Broken(f"no finished result list: {type(fault).__name__}") from fault
    if not tests:
        raise Broken("not one test ran")
    return tests, bad


def fits(wanted, file, name, group):
    """Is this the named test? A name of Dart with $ stands for every value."""
    if file != wanted["file"]:
        return False
    if file.endswith(".py"):
        return not group and name.partition("[")[0] == wanted["name"]
    pieces = [re.escape(re.sub(r"\\(.)", r"\1", one)) for one in DART_VALUE.split(wanted["name"])]
    return re.fullmatch(".*".join(pieces), name, re.DOTALL) is not None


def named(wanted, tests):
    """What is wrong with this one test of the fault list, or None."""
    found = [state for *who, state in tests if fits(wanted, *who)]
    passed, cases = found.count(PASSED), wanted.get("cases", 1)
    if not found:
        return "did not run"
    if len(found) > 1 and wanted["file"].endswith(".dart") and not DART_VALUE.search(wanted["name"]):
        return "is not clear: two tests have this name"
    if other := next((one for one in (FAILED, SKIPPED) if one in found), None):
        return f"was {other}" if other == SKIPPED else other
    return f"has {passed} passed cases, not {cases}" if passed < cases else None


def as_a_release(ran):
    """release_tests.sh writes a line after each green run, beside the list."""
    file = ran.with_suffix(".release")
    lines = file.read_text(encoding="utf-8").splitlines() if file.is_file() else []
    return [
        f"{LOCK} did not run as a release in the app {app}" for app in ("real", "trial") if f"{LOCK} {app}" not in lines
    ]


def judge(check, ran, book, root=ROOT):
    """Everything that is wrong with this run."""
    try:
        tests, out = read(check, ran, root)
    except Broken as fault:
        return [f"{ran.name}: {fault}"]
    out += [
        f"{file or 'no file'}: {' '.join([group, name]).strip()} failed"
        for file, name, group, state in tests
        if state == FAILED
    ]
    for fault in (one for one in book["faults"] if one["state"] == "guarded"):
        for test in (one for one in fault["tests"] if one["check"] == check):
            if wrong := named(test, tests):
                out.append(f"{fault['id']}: {test['file']}: {test['name']!r} {wrong}")
    return out + (as_a_release(ran) if check == "app-tests" else [])


def main(args):
    if len(args) != 2 or args[0] not in (*TOPS, "app-tests"):
        print(__doc__)
        return 2
    book = json.loads((ROOT / check_fault_list.RECORD).read_text(encoding="utf-8"))
    bad = judge(args[0], Path(args[1]), book)
    print(*(f"RED {one}" for one in bad), sep="\n")
    return bool(check_fault_list.main([])) or bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
