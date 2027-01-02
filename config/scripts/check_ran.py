"""Did the tests of docs/build/fault-list.json really run and pass? It reads the result list that the run wrote (issue 705).

Usage: check_ran.py <check> <result list>    check: test or engine-tests (JUnit XML of pytest, with -o junit_family=xunit1)
                                             or app-tests (the JSON lines of flutter test --file-reporter)
       check_ran.py phone-first <folder>     what journeys.sh and two_apps.sh wrote down on the phone with DKBT_RAN
       check_ran.py phone-journeys <folder>  the same, and what the app itself wrote about its tests
       check_ran.py renew <report>           takes the numbers of a green report of GitHub into docs/build/test-report-base.json
It first writes test-report.json beside the list and a short table on the page of the run, and then judges.
exit 1: the list is missing, broken or not finished, a test in it failed, a named test of this check did not run, was
skipped or has fewer passed cases than the fault list says, check_fault_list.py is red, or a test file has fewer passed
tests than in the last accepted state; in a test file that the pull request changes the number is exact.
The workflow calls it in a step of its own, so no script, Makefile or conftest.py can jump over it.
"""

import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves out this folder
import check_fault_list
import phone_jobs

ROOT = Path(__file__).resolve().parents[2]
BASE = "docs/build/test-report-base.json"  # how many tests of each file passed in the last accepted state
STATES = PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"
# a pytest run names its files from its own top folder
TOPS = {"test": "tests/", "engine-tests": "apps/backend/"}
# without the word of this test nobody knows that the others ran: --setup-only writes every test as passed
BAITS = {
    "test": ("tests/integration/test_this_run.py", "test_this_run_really_runs_its_tests"),
    "engine-tests": ("apps/backend/tests/test_engine_run_is_real.py", "test_this_run_really_runs_its_tests"),
}
LOCK = "test/feat236_test_app_without_lock_test.dart"  # release_tests.sh runs it as the real app and as the TEST app
DART_VALUE = re.compile(r"(?<!\\)\$(?:\w+|\{[^}]*\})")


PHONES = ("phone-first", "phone-journeys")
JOURNEYS = "apps/frontend/integration_test/journeys_test.dart"
REAL, TRIAL = "com.dkbondtracker.app", "com.dkbondtracker.app.test"
PARTS = {
    "journeys": ("11", "1", "2", "3", "4", "8", "9", "10"),
    "update": ("5", "6", "11", "7"),
}  # journeys.sh, each start
CLOSED = "3"  # this part closes its app, so only the script can tell its end
# the steps of one round of two_apps.sh
ROUND = (
    *(
        f"begin {TRIAL}",
        f"saved {TRIAL}",
        f"begin {REAL}",
        f"saved {REAL}",
        f"own {TRIAL}",
        f"own {REAL}",
        f"own {TRIAL}",
    ),
    *(
        "together",
        f"own {REAL}",
        f"alone {REAL}",
        f"begin {TRIAL}",
        "together",
        f"own {TRIAL}",
        f"alone {TRIAL}",
        "passed",
    ),
)


class Broken(Exception):
    """The list does not say how the run ended."""


def own_file(file, holder):
    """Our file of a test that a library makes: pytest names the library there, but the module is ours."""
    module = re.match(r"(?:\w+\.)*?test_\w+(?=\.|$)", holder)
    return module[0].replace(".", "/") + ".py" if module and "/site-packages/" in file else file


def of_pytest(check, text):
    """[(file, name without its group, group, how it ended)] and what is wrong with the whole run."""
    out, ran = [], False
    for one in ElementTree.fromstring(text).iter("testcase"):  # noqa: S314 - written by our own run
        name, holder = one.get("name", ""), one.get("classname", "")
        place = own_file(one.get("file") or "", holder)
        file = TOPS[check] + place if place else ""
        group = holder.removeprefix(place.removesuffix(".py").replace("/", ".")).strip(".")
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


def lock_seen(steps):
    """The finished apps: the TEST app open twice, the real app locked twice, then the PIN, then open. Nothing else."""
    real, trial = re.escape(REAL), re.escape(TRIAL)
    good = rf"({trial} open;){{2}}({real} (locked|asks|asks locked);){{2}}({real} pin;)+{real} open;"
    return re.fullmatch(good, "".join(f"{one};" for one in steps)) is not None


def round_seen(steps):
    """Only the last round of two_apps.sh counts; one before it only when Android itself ended an app in it."""
    rounds = [[]]
    for one in steps:
        if one.startswith("round "):
            rounds.append([])
        else:
            rounds[-1].append(one)
    before, last = rounds[1:-1], rounds[-1]
    if (
        rounds[0]
        or len(rounds) < 2
        or "mixed" in steps
        or any(not any(one.startswith("ended ") for one in its) for its in before)
    ):
        return False
    if [" ".join(one.split(" ")[: 1 if one.startswith("together") else 2]) for one in last] != list(ROUND):
        return False
    started = {}
    for one in last:
        what, *words = one.split(" ")
        if what == "begin":
            started[words[0]] = words[1:]
        elif what == "together":
            test, real = started[TRIAL], started[REAL]
            numbers = all(part.isdigit() for part in words) and len(words) == 4
            if not numbers or words != [*test, *real] or test[0] == real[0] or test[1] == real[1]:
                return False
    return True


def of_phone(check, folder, around):
    """What the two scripts saw and what the app wrote, each with the word of this run."""
    missing = [one for one in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "API") if not around.get(one)]
    if missing:
        raise Broken(f"nobody knows which run this is: {', '.join(missing)}")
    word = "-".join(around[one] for one in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "API"))
    lines = [one.split(" ", 2) for one in folder.joinpath("steps").read_text(encoding="utf-8").splitlines()]
    if any(one[0] != word for one in lines):
        raise Broken("a line is of another run or phone")
    steps = {way: [one[2] for one in lines if one[1] == way] for way in ("finished", "two", *PARTS)}
    if check == "phone-first":
        return [
            ("config/scripts/journeys.sh", "finished_apps", "", PASSED if lock_seen(steps["finished"]) else FAILED),
            ("config/scripts/two_apps.sh", "together", "", PASSED if round_seen(steps["two"]) else FAILED),
        ], []
    out, bad = [], []
    for way, parts in PARTS.items():
        bad += [f"journeys.sh ({way}) stopped"] if "stop" in steps[way] else []
        for part in parts:
            ended = [one.split(" ", 2)[1:] for one in steps[way] if one.startswith(f"{part} ")]
            if len(ended) != 1 or ended[0][0] != ("closed" if part == CLOSED else "passed"):
                bad.append(f"journeys.sh ({way}) has no good end of part {part}")
            elif part == CLOSED:
                out.append((JOURNEYS, "the app was closed", f"{way} {part}", PASSED))
            else:
                made = json.loads(folder.joinpath(f"{way}-{part}.json").read_text(encoding="utf-8"))
                if (made["word"], made["part"]) != (word, part) or not made["results"]:
                    raise Broken(f"{way}-{part}.json is not the list of this start")
                skipped = "~" in ended[0][1] or not ended[0][1]
                for name, end in made["results"].items():
                    out.append(
                        (
                            JOURNEYS,
                            name,
                            f"{way} {part}",
                            FAILED if end != "success" else SKIPPED if skipped else PASSED,
                        )
                    )
    return out, bad


def read(check, ran, root=ROOT, around=os.environ):
    """The tests of the list, and what is wrong with the whole run. Raises Broken."""
    try:
        if check in PHONES:
            return of_phone(check, ran, around)
        text = ran.read_text(encoding="utf-8")
        tests, bad = of_pytest(check, text) if check in TOPS else of_flutter(text, root)
    except (OSError, ValueError, LookupError, TypeError, AttributeError, ElementTree.ParseError) as fault:
        raise Broken(f"no finished result list: {type(fault).__name__}") from fault
    if not tests:
        raise Broken("not one test ran")
    return tests, bad


def fits(wanted, file, name, group):
    """Is this the named test? A name of Dart with $ stands for every value."""
    if file != wanted["file"]:
        return False
    if file.endswith(".sh"):
        return name == wanted["name"]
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
    if (
        len(found) > 1
        and wanted["file"].endswith(".dart")
        and wanted["file"] != JOURNEYS
        and not DART_VALUE.search(wanted["name"])
    ):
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
        tests, bad = read(check, ran, root)
    except Broken as fault:
        return [f"{ran.name}: {fault}"]
    return bad + faults_of(check, ran, tests, book)


def runs(check, test):
    """Is this check the one that runs the named test? The fault list says journey-tests for both jobs of the phones."""
    if check in PHONES:
        return test["check"] == "journey-tests" and (test["file"] == JOURNEYS) == (check == "phone-journeys")
    return test["check"] == check


def faults_of(check, ran, tests, book):
    out = [
        f"{file or 'no file'}: {' '.join([group, name]).strip()} failed"
        for file, name, group, state in tests
        if state == FAILED
    ]
    for fault in (one for one in book["faults"] if one["state"] == "guarded"):
        for test in (one for one in fault["tests"] if runs(check, one)):
            if wrong := named(test, tests):
                out.append(f"{fault['id']}: {test['file']}: {test['name']!r} {wrong}")
    return out + (as_a_release(ran) if check == "app-tests" else [])


def report(check, tests, broken, around, day):
    """What is kept of a run: names, results and numbers, never the text of an error, a reason or a path of a computer."""
    files = {}
    for file, name, group, state in tests:
        files.setdefault(file, {one: [] for one in STATES})[state].append(" ".join([group, name]).strip())
    return {
        "check": check,
        "android": int(around["API"]) if check.startswith("phone-") and around.get("API") else None,
        "commit": around.get("GITHUB_SHA"),
        "run": "-".join(around[one] for one in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT") if around.get(one)) or None,
        "day": day,
        "broken": broken,
        "sums": {one: sum(len(its[one]) for its in files.values()) for one in STATES},
        "files": dict(sorted(files.items())),
    }


def table(made):
    """The same in a few lines for the page of the run; a name cannot write anything there but its own letters."""
    lines = ["| check | passed | failed | skipped |", "|---|---|---|---|"]
    lines += ["| " + " | ".join([made["check"], *(str(made["sums"][one]) for one in STATES)]) + " |", ""]
    lines += [made["broken"]] if made["broken"] else []
    lines += [f"- {clean(f'{file}: {name}')} failed" for file, its in made["files"].items() for name in its[FAILED]]
    return "\n".join(lines) + "\n"


def clean(name):
    return re.sub(r"[^\w .,:;/()=+$-]+", " ", name)


def compared(now, base, changed):
    """{file: how many passed} of this run against the last accepted state; changed: the files of the pull request."""
    out = []
    for file in sorted({*now, *base}):
        line = f'write: "{file}": {{"passed": {now.get(file)}}}'
        if file not in now:
            out.append(
                f"{file} is missing in the run"
                + (f"; if that is right, take its lines out of {BASE}" if file in changed else "")
            )
        elif file not in base:
            if file in changed:
                out.append(f"{file} has {now[file]} passed tests and no line in {BASE}; {line}")
        elif now[file] < base[file] or (now[file] != base[file] and file in changed):
            out.append(f"{file} has {now[file]} passed tests, not {base[file]}; if that is right, {line}")
    return out


def numbers(files):
    return {
        file: its["passed"] if isinstance(its["passed"], int) else len(its["passed"]) for file, its in files.items()
    }


def renew(file, base=ROOT / BASE):
    """The numbers of a green report become the accepted state; only the files that stand in it change."""
    made, book = json.loads(file.read_text(encoding="utf-8")), json.loads(base.read_text(encoding="utf-8"))
    if made["broken"] or made["sums"][FAILED] or not made["files"]:
        print(f"RED {file.name}: a red or empty run is no accepted state")
        return 1
    ours = {
        **book["checks"].get(made["check"], {}),
        **{file: {"passed": n} for file, n in numbers(made["files"]).items()},
    }
    book["checks"] = dict(sorted({**book["checks"], made["check"]: dict(sorted(ours.items()))}.items()))
    base.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{made['check']}: {len(made['files'])} files of run {made['run']}; now raise versionStage in {BASE}")
    return 0


def weaker(old, new, was, now):
    """What the reader of the pull request must look at: each line of the two lists that asks for less or for something else."""
    out, guarded = [], [{}, {}]
    for book, lines in zip((old, new), guarded, strict=True):
        for fault in book["faults"]:
            lines |= {(fault["id"], one["file"], one["name"]): (fault["state"], one) for one in fault["tests"]}
    for key, (state, one) in guarded[0].items():
        who = f"{key[0]}: {key[2]!r}"
        then, its = guarded[1].get(key, (None, {}))
        if then is None:
            out.append(f"{who} left the list")
            continue
        if state == "guarded" != then:
            out.append(f"{who} is no longer guarded")
        if one.get("sha256") != its.get("sha256"):
            out.append(f"{who} has a new sum: its text was changed")
        if its.get("cases", 1) < one.get("cases", 1):
            out.append(f"{who} has {its.get('cases', 1)} cases, before {one['cases']}")
    before, beside = old.get("beside", {}), new.get("beside", {})
    out += [f"{one} has a new sum" for one in sorted({*before, *beside}) if before.get(one) != beside.get(one)]
    for check, files in was.items():
        for file, its in files.items():
            n = now.get(check, {}).get(file)
            if n is None:
                out.append(f"{check}: {file}: no line any more, before {its['passed']}")
            elif n["passed"] < its["passed"]:
                out.append(f"{check}: {file}: {n['passed']} passed tests, before {its['passed']}")
    return out


def before(name, root=ROOT):
    """A record as it stands in the base branch of the pull request, or None when it is new."""
    said = subprocess.run(["git", "show", f"HEAD^1:{name}"], cwd=root, capture_output=True, text=True, check=False)
    return json.loads(said.stdout) if said.returncode == 0 else None


def run_it(check, ran, around=os.environ, root=ROOT):
    """Writes the report and the table, and then tells everything that is wrong."""
    book = json.loads((root / check_fault_list.RECORD).read_text(encoding="utf-8"))
    broken, tests, bad = None, [], []
    try:
        tests, bad = read(check, ran, root, around)
    except Broken as fault:
        broken = str(fault)
    made = report(check, tests, broken, around, datetime.now(UTC).date().isoformat())
    ran.parent.joinpath("test-report.json").write_text(
        json.dumps(made, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    if page := around.get("GITHUB_STEP_SUMMARY"):
        with Path(page).open("a", encoding="utf-8") as file:
            file.write(table(made))
    if broken:
        return [f"{ran.name}: {broken}"]
    bad += faults_of(check, ran, tests, book)
    base = json.loads((root / BASE).read_text(encoding="utf-8"))["checks"]
    changed = []
    if around.get("GITHUB_EVENT_NAME") == "pull_request":
        try:
            changed = phone_jobs.changed(root)
        except (subprocess.SubprocessError, OSError):
            bad.append("nobody knows which test files this pull request changes: git has no HEAD^1")
        old = before(check_fault_list.RECORD, root) or {"faults": []}
        was = (before(BASE, root) or {"checks": {}})["checks"]
        print(*(f"LOOK {one}" for one in weaker(old, book, was, base)), sep="\n")
    return bad + compared(
        numbers(made["files"]), {file: its["passed"] for file, its in base.get(check, {}).items()}, changed
    )


def main(args):
    if len(args) == 2 and args[0] == "renew":
        return renew(Path(args[1]))
    if len(args) != 2 or args[0] not in (*TOPS, *PHONES, "app-tests"):
        print(__doc__)
        return 2
    bad = run_it(args[0], Path(args[1]))
    print(*(f"RED {one}" for one in bad), sep="\n")
    return int(bool(check_fault_list.main([])) or bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
