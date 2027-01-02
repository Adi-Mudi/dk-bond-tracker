# traces: FEAT-236, FEAT-118
"""What the phone scripts write down about a run, and what config/scripts/check_ran.py says about it (issue 705).

The real scripts run here with the stand-ins for a phone of their own tests; only the program judges."""

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from test_feat118_two_apps_script import SCRIPT as TWO_APPS
from test_feat118_two_apps_script import whole  # noqa: F401 - a fixture
from test_finished_apps import LOCKED, OPEN, finished
from test_journeys_script import GOOD, INSTALL, ONE_FAILS, WAYS, run_it

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_ran", ROOT / "config/scripts/check_ran.py")
check_ran = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_ran)
JOURNEYS, TWO, DART = "config/scripts/journeys.sh", "config/scripts/two_apps.sh", "apps/frontend/integration_test/journeys_test.dart"
THIS_RUN = {"GITHUB_RUN_ID": "77", "GITHUB_RUN_ATTEMPT": "1", "API": "28"}
WORD = "77-1-28"


def book(*names):
    tests = [{"file": file, "name": name, "check": "journey-tests"} for file, name in names]
    return {"faults": [{"id": "1", "state": "guarded", "tests": tests}]}


FIRST = book((JOURNEYS, "finished_apps"), (TWO, "together"))
LOCK_IS_RED, TWO_ARE_RED = f"{JOURNEYS}: finished_apps failed", f"{TWO}: together failed"


def judged(check, folder, faults, around=THIS_RUN):
    try:
        tests, bad = check_ran.read(check, folder, ROOT, around)
    except check_ran.Broken as fault:
        return [str(fault)]
    return bad + check_ran.faults_of(check, folder, tests, faults)


@pytest.fixture
def first(tmp_path, monkeypatch, whole):  # noqa: F811
    """The scripts of the job "first" with this run word: with pages the lock test, with two the text of two_apps.sh."""
    ran = tmp_path / "ran"

    def one(pages=None, journeys=None, two=None, fault=""):
        for name, value in {**THIS_RUN, "DKBT_RAN": str(ran)}.items():
            monkeypatch.setenv(name, value)
        place = tmp_path / "first"
        place.mkdir()
        (place / "calls").touch()  # a script that ends at once asks the phone nothing
        if pages is not None:
            script = None
            if journeys:
                (tmp_path / "config/scripts").mkdir(parents=True)
                script = tmp_path / JOURNEYS
                script.write_text(journeys, encoding="utf-8")
                script.with_name("phone_install.sh").write_text(INSTALL, encoding="utf-8")
            finished(place, script=script, **pages)
        if two is not None:
            whole(fault, two, {**THIS_RUN, "DKBT_RAN": str(ran)})
        return ran

    return one


def test_an_honest_run_of_the_first_job_is_green(first):
    ran = first({}, two=TWO_APPS)
    assert judged("phone-first", ran, FIRST) == []
    lines = (ran / "steps").read_text(encoding="utf-8").splitlines()
    assert all(one.startswith(f"{WORD} ") for one in lines), "each line says which run wrote it"


@pytest.mark.parametrize("fault", ["android once", "little memory once", "android 9 asks"])
def test_a_round_that_android_ended_is_not_judged(first, fault):
    assert TWO_ARE_RED not in judged("phone-first", first(two=TWO_APPS, fault=fault), FIRST)


@pytest.mark.parametrize(
    "pages",
    [
        {"test": LOCKED},
        {"again": LOCKED},
        {"real": OPEN},
        {"later": OPEN},
        {"typed": LOCKED},
        {"real": LOCKED, "tapped": OPEN},
        {"tapped": OPEN},
    ],
)
def test_a_wrong_lock_is_red(first, pages):
    assert LOCK_IS_RED in judged("phone-first", first(pages), FIRST)


@pytest.mark.parametrize("pages", [{"test": LOCKED}, {"real": OPEN}, {"tapped": OPEN}])
def test_a_stop_that_does_not_stop_is_red(first, pages):
    """34-2: without "set -e" and with a stop that goes on."""
    script = (ROOT / JOURNEYS).read_text(encoding="utf-8")
    old = 'stop() { note stop; echo "STOP: $*"; exit 1; }'
    assert script.count(old) == 1
    soft = script.replace(old, "stop() { note stop; }").replace("set -euo", "set -uo")
    assert LOCK_IS_RED in judged("phone-first", first(pages, journeys=soft), FIRST)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("finished_apps; exit 0", "exit 0"),  # the call is gone
        ("for _ in 1 2; do   # the first start, and after it was left", "for _ in 1; do"),
        ("for _ in 1 2; do   # a lock that opens by itself", "for _ in 1; do   # a lock that opens by itself"),
        ('if [ -n "$FINISHED" ]; then', 'exit 0; if [ -n "$FINISHED" ]; then'),
    ],
)
def test_a_part_of_the_lock_test_that_is_left_out_is_red(first, old, new):
    script = (ROOT / JOURNEYS).read_text(encoding="utf-8")
    assert script.count(old) == 1
    ran = first({}, journeys=script.replace(old, new))
    ran.mkdir(exist_ok=True)
    (ran / "steps").touch()  # the script can end before its first line
    assert LOCK_IS_RED in judged("phone-first", ran, FIRST)


@pytest.mark.parametrize("fault", ["one port", "foreign bond", "never together", "another process", "another port", "crash", "android always", "no process", "foreign bond, then ended"])
def test_two_apps_that_do_not_run_together_are_red_also_when_the_shell_goes_on(first, fault):
    """34-2: "rounds || true" and no "set -e"."""
    soft = re.sub(r"(?m)^rounds$", "rounds || true", TWO_APPS).replace("set -euo pipefail", "set -uo pipefail").replace("(set -e; round)", "(round)")
    assert soft != TWO_APPS
    assert TWO_ARE_RED in judged("phone-first", first(two=soft, fault=fault), FIRST)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("\nrounds\n", "\n"),
        ('  only_own "$TEST"; only_own "$REAL"; only_own "$TEST"\n  together\n', ""),
        ("  together\n  phone am force-stop", "  phone am force-stop"),
        ('  alone "$REAL"\n', ""),
        ('  alone "$TEST"\n}', "}"),
        ('begin "$REAL"; remember; save "$REAL"', 'begin "$REAL"; remember'),
        ("together() {", "together() { return 0; }\nother_name() {"),
    ],
)
def test_a_step_of_the_round_that_is_left_out_is_red(first, old, new):
    assert f"{TWO_APPS}\n".count(old) == 1
    ran = first(two=f"{TWO_APPS}\n".replace(old, new))
    ran.mkdir(exist_ok=True)
    (ran / "steps").touch()
    assert TWO_ARE_RED in judged("phone-first", ran, FIRST)


def test_the_lines_themselves_are_judged(first):
    """One honest run, and then each change of what it wrote."""
    ran = first({}, two=TWO_APPS)
    honest = (ran / "steps").read_text(encoding="utf-8")
    assert judged("phone-first", ran, FIRST) == []
    pair = rf"{WORD} two together (\S+) (\S+) (\S+) (\S+)"
    for line, new, said in (
        (pair, rf"{WORD} two together \1 \2 \3 \2", TWO_ARE_RED),  # one port
        (pair, rf"{WORD} two together \1 \2 \1 \4", TWO_ARE_RED),  # one process
        (pair, rf"{WORD} two together 1 \2 \3 \4", TWO_ARE_RED),  # not the one of the start
        (r"\Z", f"{WORD} two mixed\n", TWO_ARE_RED),
        (r"\Z", f"{WORD} two stop\n", TWO_ARE_RED),
        (r"(?m)^\S+ finished \S+ pin\n", "", LOCK_IS_RED),  # open without a PIN
        (r"\Z", f"{WORD} finished stop\n", LOCK_IS_RED),
        (WORD, "76-1-28", "a line is of another run or phone"),
        (WORD, "77-1-36", "a line is of another run or phone"),
    ):
        changed = re.sub(line, new, honest)
        assert changed != honest, line
        (ran / "steps").write_text(changed, encoding="utf-8")
        assert said in judged("phone-first", ran, FIRST), (line, new)


def test_without_a_line_or_a_word_of_the_run_it_is_red(tmp_path):
    for check in ("phone-first", "phone-journeys"):
        assert judged(check, tmp_path / "ran", FIRST) != []
    with pytest.raises(check_ran.Broken, match="API"):
        check_ran.read("phone-first", tmp_path, ROOT, {"GITHUB_RUN_ID": "1", "GITHUB_RUN_ATTEMPT": "1"})


# a phone whose app writes down how its tests ended, as journeys_test.dart does; RESULT is what its test says
WRITES = r"""
here="$(dirname "$0")"; part="$(cat "$here/part" 2>/dev/null)"
case "$*" in
  *journey-word*) echo "$*" | sed 's/.*echo \([0-9a-z-]*\) > [a-z]*\/journey-word.*/\1/' > "$here/word";;
  *journey-results*) echo "{\"word\": \"$(cat "$here/word")\", \"part\": \"$part\", \"results\": {\"test of part $part\": \"${RESULT:-success}\"}}"; exit 0;;
  *"logcat -d"*) if [ "$part" != 3 ] && [ "$part" != 7 ]; then echo "00:12 +1${SAID:-}: All tests passed!"; exit 0; fi;;
esac
"""


def journeys(folder, script=None, **names):
    """Both ways of the job "journeys"."""
    ran = folder / "ran"
    for way, (more, _) in WAYS.items():
        place = folder / way
        place.mkdir()
        (place / "real-id.apk").write_text("the real id", encoding="utf-8")
        run_it(place, *more, adb=WRITES + ONE_FAILS + GOOD, script=script, FAILS="", DKBT_RAN=str(ran), **THIS_RUN, **names)
    return ran


EIGHT = book((DART, "test of part 8"))


def test_honest_journeys_are_green(tmp_path):
    ran = journeys(tmp_path)
    assert judged("phone-journeys", ran, EIGHT) == []
    tests = check_ran.read("phone-journeys", ran, ROOT, THIS_RUN)[0]
    assert {(group, name) for _, name, group, _ in tests} >= {("journeys 11", "test of part 11"), ("update 11", "test of part 11"), ("journeys 3", "the app was closed")}


def test_the_parts_of_the_program_are_the_ones_of_the_script():
    assert {way: set(parts) for way, parts in check_ran.PARTS.items()} == {way: parts for way, (_, parts) in WAYS.items()}


@pytest.mark.parametrize(
    ("old", "new"),
    [("for part in 8 9 10; do", "for part in 9 10; do"), ("start 3; finish 3 closed\n", ""), ("  start 6; finish 6 passed\n", ""), ("start 4; finish 4 passed\n", "")],
)
def test_a_part_that_is_left_out_is_red(tmp_path, old, new):
    """29-1."""
    text = (ROOT / JOURNEYS).read_text(encoding="utf-8")
    assert text.count(old) == 1, text.count(old)
    (tmp_path / "config/scripts").mkdir(parents=True)
    (tmp_path / JOURNEYS).write_text(text.replace(old, new), encoding="utf-8")
    (tmp_path / JOURNEYS).with_name("phone_install.sh").write_text(INSTALL, encoding="utf-8")
    assert judged("phone-journeys", journeys(tmp_path, tmp_path / JOURNEYS), EIGHT) != []


@pytest.mark.parametrize("names", [{"RESULT": "failed"}, {"SAID": " ~1"}])
def test_a_failed_or_skipped_test_on_the_phone_is_red(tmp_path, names):
    """34-3 and 34-7: what the app wrote counts, also when the script goes on."""
    assert judged("phone-journeys", journeys(tmp_path, **names), EIGHT) != []


def test_the_list_of_another_start_is_red(tmp_path):
    ran = journeys(tmp_path)
    file = ran / "journeys-8.json"
    honest = file.read_text(encoding="utf-8")
    for change in ({"word": "76-1-28"}, {"part": "9"}, {"results": {}}):
        file.write_text(json.dumps({**json.loads(honest), **change}), encoding="utf-8")
        assert judged("phone-journeys", ran, EIGHT) == ["journeys-8.json is not the list of this start"]
    file.unlink()
    assert judged("phone-journeys", ran, EIGHT) != []


def test_on_a_computer_without_the_folder_nothing_is_written_down(tmp_path):
    place = tmp_path / "here"
    place.mkdir()
    code, said, asked = run_it(place)
    assert code == 0, said
    assert "cat files/journey-results" not in asked


def test_the_app_writes_its_results_before_it_says_the_end():
    dart = (ROOT / DART).read_text(encoding="utf-8")
    assert dart.index("ensureInitialized();") < dart.index("tearDownAll(") < dart.index("switch (part)")
    assert "journey-results.json" in dart and "journey-word" in dart
    assert shutil.which("bash") and subprocess.run(["bash", "-n", ROOT / JOURNEYS], check=True, timeout=20).returncode == 0
