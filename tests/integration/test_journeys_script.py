"""The run on the emulator answers one message of Android, and a fault of our own app stays a fault."""

import importlib.util
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_fault_list", ROOT / "config/scripts/check_fault_list.py")
faults = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(faults)
INSTALL = (ROOT / "config/scripts/phone_install.sh").read_text(encoding="utf-8")  # two_apps.sh loads it too
SCRIPT = INSTALL + (ROOT / "config/scripts/journeys.sh").read_text(encoding="utf-8")
LATE = "System UI isn't responding"
BUTTONS = '<node text="Close app" bounds="[0,100][200,200]"/><node text="Wait" bounds="[0,300][200,400]"/>'


def page(title):
    return f'<node text="{title}" bounds="[0,0][200,100]"/>{BUTTONS}'


def function(name):
    return re.search(rf"^{name}\(\) \{{.*?(?:\n\}}|\}})$", SCRIPT, re.MULTILINE | re.DOTALL)[0]


def calm(tmp_path, *pages):
    """The page of the emulator changes only when somebody taps; the last one stays."""
    for number, one in enumerate(pages):
        (tmp_path / str(number)).write_text(one, encoding="utf-8")
    lines = [function(name) for name in ("note", "stop", "place_of", "answered", "calm")]
    phone = f"""
set -euo pipefail
cd {tmp_path}; sleep() {{ :; }}
shown_page() {{ local n; n="$(wc -l < taps)"; cat "$n" 2>/dev/null || cat {len(pages) - 1}; }}
phone() {{ echo "$2" >> taps; }}
PHONE=(phone); RAN=""
: > taps
"""
    code = phone + "\n".join(lines) + "\ncalm; echo calm"
    ran = subprocess.run(["bash", "-c", code], capture_output=True, text=True, timeout=60)
    return ran.returncode, ran.stdout, (tmp_path / "taps").read_text().split("\n")[:-1]


def test_a_late_system_ui_is_told_to_wait_until_its_message_is_gone(tmp_path):
    code, said, taps = calm(tmp_path, page(LATE), page(LATE), page("Settings"))
    assert (code, taps) == (0, ["input tap 100 350"] * 2)
    assert said.endswith("calm\n")


@pytest.mark.parametrize(
    "title",
    ["TEST Bond Alert isn't responding", "TEST Bond Alert keeps stopping", "TEST Bond Alert isn\u2019t responding"],
)
def test_a_fault_of_our_app_is_never_closed(tmp_path, title):
    code, said, taps = calm(tmp_path, page(title))
    assert (code, taps) == (1, [])
    assert f'STOP: Android says: text="{title}"' in said


def test_a_system_ui_that_never_answers_ends_the_run(tmp_path):
    code, said, taps = calm(tmp_path, page(LATE))
    assert (code, len(taps)) == (1, 30)
    assert "does not answer" in said


@pytest.mark.parametrize("shown", ["", page("Settings"), page("Pixel Launcher isn't responding")])
def test_every_other_page_gets_no_tap(tmp_path, shown):
    assert calm(tmp_path, shown) == (0, "calm\n", [])


def test_nothing_is_tapped_on_the_phone_of_a_person():
    assert "calm() { :; }" in function("on_phone")
    assert "answered" not in function("on_phone") + function("speed")


def test_no_journey_and_no_update_waits_for_the_finger():
    update = function("update")
    assert update.index("finish 6 passed") < update.index("finger_test")
    assert SCRIPT.count("finger_test") == 2, "its own line and the one call"


def ask(tmp_path, adb, call):
    """What the script does with a phone that acts like this small adb."""
    (tmp_path / "adb").write_text(f"#!/bin/sh\n{adb}\n", encoding="utf-8")
    (tmp_path / "adb").chmod(0o755)
    code = f'set -euo pipefail; PATH="{tmp_path}:$PATH"; DKBT_DEVICE=one\n{function("verifier")}\n{function("answers")}\n{function("where")}\n{function("within")}\n{call}'
    ran = subprocess.run(["bash", "-c", code], input="a\nb\n", capture_output=True, text=True, timeout=60, check=False)
    return ran.returncode, ran.stdout, ran.stderr


def test_a_phone_that_never_answers_ends_the_run_and_the_command_is_named(tmp_path):
    code, said, fault = ask(tmp_path, "exec sleep 30", "within 1 shell pidof x; echo went on")
    assert (code, said) == (124, "")
    assert "no answer in 1 seconds: adb shell pidof x" in fault
    assert fault.count("no answer in") == 2, "a phone that is silent all over is asked only one thing more"
    assert "the phone answers nothing at all" in fault


def test_a_phone_that_answers_is_not_changed_by_the_limit(tmp_path):
    assert ask(tmp_path, 'echo "$@"; cat', "within 9 shell -T x") == (0, "-s one shell -T x\na\nb\n", "")
    assert ask(tmp_path, "exit 3", "within 9 shell x")[0] == 3


def test_every_command_to_the_phone_has_the_limit():
    lines = [line.split("#")[0] for line in SCRIPT.splitlines()]
    assert [line.strip() for line in lines if re.search(r"\badb -s\b", line)] == [
        'timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?'
    ]
    assert not [line for line in lines if re.search(r"^PHONE=|^SLOW=", line) and "(within " not in line]


# an emulator whose installation stands still while every other question is answered, as in the runs 53186283222,
# 53196500056 and 53203064113 of 2027-01-01: the next command of the workflow had its answer in less than a second
STANDING = """echo "$*" >> "$(dirname "$0")/asked"
case "$*" in
  *" install "*) exec sleep 30;;
  *getprop*) echo 1;;
  *meminfo*) echo "MemAvailable: 1234 kB";;
  *"df -h"*) echo "/dev/vda 5.8G 5.7G 0.1G 99% /data";;
  *get-current-user*) echo 0;;
  *"pm path android"*) echo "package:/system/framework/framework-res.apk";;
  *"package installs"*) echo "Session 77: mCommitted=false";;
  *"package verifiers"*) echo "package_verifier_enable: 1"; echo "Required: a.verifier (uid=10001)";;
  *"uiautomator dump"*) echo '<node text="Send app for a security check?" bounds="[0,0][9,9]"/>';;
  *screencap*) echo "a picture";;
  *logcat*) for n in $(seq 1 250); do echo "D/PackageManager: line $n"; done;;
esac"""


def whole_run(tmp_path, *more, adb=STANDING, **names):
    """The real script from its first line; only the clock is faster: each limit is one second."""
    for name, words in {
        "adb": adb,
        "timeout": f'for last; do case "$last" in adb) break;; esac; shift; done; exec {shutil.which("timeout")} -k 1 1 "$@"',
    }.items():
        (tmp_path / name).write_text(f"#!/bin/bash\n{words}\n", encoding="utf-8")
        (tmp_path / name).chmod(0o755)
    (tmp_path / "app.apk").write_text("an app", encoding="utf-8")
    path = f"{tmp_path}:{os.environ['PATH']}"
    ran = subprocess.run(
        ["bash", ROOT / "config/scripts/journeys.sh", tmp_path / "app.apk", *more],
        env={**os.environ, "PATH": path, "DKBT_DEVICE": "emulator-1", **names},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return ran.returncode, ran.stderr, (tmp_path / "asked").read_text(encoding="utf-8")


@pytest.mark.parametrize("more", [(), ("older", "older.apk")], ids=["the app", "the older app"])
@pytest.mark.parametrize(
    ("still", "step", "command"),
    [
        (" push ", "step 1 of 2, bringing", "adb push"),
        (" install ", "step 2 of 2, installing", "adb shell pm install -r"),
    ],
)
def test_an_installation_that_stands_still_names_its_step_and_where_the_phone_stands(
    tmp_path, more, still, step, command
):
    code, fault, asked = whole_run(tmp_path, *more, adb=STANDING.replace(" install ", still, 1))
    assert code == 124
    assert f"gave no answer in 300 seconds: {command}" in fault
    assert f"the app is not installed: {step}" in fault
    for word in ("MemAvailable: 1234 kB", "99% /data", "Session 77", "PackageManager: line 51\n", "PackageManager: line 250"):
        assert word in fault, word
    assert "PackageManager: line 50\n" not in fault, "only the last lines"
    assert "nothing at all" not in fault, "only the installer stands still"
    assert "system_server answers" in fault and "the package service answers" in fault
    assert asked.count(still) == 1, "no silent second try"
    assert asked.count(" install ") == (still == " install "), "nothing is installed from half a file"
    assert asked.count("shell rm -f /data/local/tmp/journeys.apk") == 1, "the file does not stay"


@pytest.mark.parametrize(
    ("silent", "said"),
    [
        ("df -h", "99% /data"),
        ("get-current-user", "system_server answers"),
        ("pm path android", "the package service answers"),
        ("package verifiers", "Required: a.verifier"),
        ("uiautomator dump", "security check"),
        ("package installs", "Session 77"),
        ("logcat", "PackageManager: line 250"),
    ],
)
def test_a_note_that_gets_no_answer_hides_neither_the_others_nor_the_first_error(tmp_path, silent, said):
    adb = STANDING.replace('case "$*" in\n', f'case "$*" in\n  *"{silent}"*) exec sleep 30;;\n', 1)
    code, fault, _ = whole_run(tmp_path, adb=adb)
    assert code == 124
    asked_before = silent == "package verifiers"  # journeys.sh asks for it before the first installation too
    stopped = fault.index("the phone gave no answer in 300 seconds: adb shell pm install -r")
    assert asked_before or stopped == 0, "the first error stays the first line"
    assert "the app is not installed: step 2 of 2" in fault
    notes = {
        "99% /data",
        "system_server answers",
        "the package service answers",
        "Required: a.verifier",
        "security check",
        "Session 77",
        "PackageManager: line 250",
    }
    assert {one for one in notes if one not in fault} == {said}
    assert fault.count("gave no answer in 20 seconds") == 1 + 2 * asked_before
    for name, words in (("system_server", "get-current-user"), ("the package service", "pm path android")):
        assert (f"{name} gives no answer" in fault) is (silent == words)


def test_each_note_has_a_limit_of_20_seconds_of_its_own():
    notes = function("where") + function("verifier") + function("answers")
    assert set(re.findall(r"\bwithin (\d+)", notes)) == {"20"}
    assert "PHONE[@]" not in notes and "SLOW[@]" not in notes
    assert "flutter" not in notes, "no line of our own app is read"


def test_a_question_that_waits_on_the_page_is_seen_after_a_stopped_installation(tmp_path):
    """On the phone of the Developer Play Protect asked, and adb waited until its limit (2027-01-02)."""
    _, fault, asked = whole_run(tmp_path, RUNNER_TEMP=str(tmp_path / "runner"))
    assert 'text="Send app for a security check?"' in fault
    assert "Required: a.verifier (uid=10001)" in fault
    assert "a picture of the page is kept: zz-where.png" in fault
    assert (tmp_path / "runner/seen/zz-where.png").read_text(encoding="utf-8") == "a picture\n"
    assert "input tap" not in asked, "the question is shown, never answered"


@pytest.mark.parametrize("answer", ["exec sleep 30", "sleep 0.1; exec sleep 30", "echo", "exit 1"])
def test_until_a_device_says_it_is_an_emulator_nothing_of_its_page_is_shown(tmp_path, answer):
    """A phone of a person without the name of its installed app: its silence proves no emulator."""
    adb = STANDING.replace("*getprop*) echo 1;;", f"*getprop*) {answer};;")
    # a setting of the computer with the same name is no answer of the device
    code, fault, asked = whole_run(tmp_path, adb=adb, RUNNER_TEMP=str(tmp_path / "runner"), EMULATOR="1")
    assert code != 0
    assert "getprop" in asked
    assert not re.search("dumpsys|screencap|uiautomator|logcat|settings|force-stop|push", asked)
    assert "security check" not in fault
    assert not (tmp_path / "runner").exists()
    if "sleep 30" in answer:
        assert "gave no answer in 60 seconds: adb shell getprop" in fault
        assert "MemAvailable: 1234 kB" in fault
        assert "not known to be an emulator" in fault


def test_a_phone_that_gives_no_picture_does_not_hide_the_rest(tmp_path):
    adb = STANDING.replace('echo "a picture"', "exit 1")
    code, fault, _ = whole_run(tmp_path, adb=adb, RUNNER_TEMP=str(tmp_path / "runner"))
    assert code == 124
    assert "the phone gave no picture" in fault
    assert "Session 77" in fault


def put(tmp_path, adb):
    adb = f'echo "$*" >> {tmp_path}/asked\n{adb}'
    call = f"PHONE=(within 60); SLOW=(within 300)\n{function('put_app')}\nput_app my.apk; echo went on"
    code, said, fault = ask(tmp_path, adb, call)
    return code, said, fault, (tmp_path / "asked").read_text(encoding="utf-8").splitlines()


def test_an_app_is_brought_installed_and_its_file_deleted(tmp_path):
    code, said, _, asked = put(tmp_path, 'case "$*" in *" install "*) echo Success;; esac')
    assert code == 0
    assert said.endswith("went on\n")
    assert asked == [
        "-s one push my.apk /data/local/tmp/journeys.apk",
        "-s one shell pm install -r /data/local/tmp/journeys.apk",
        "-s one shell rm -f /data/local/tmp/journeys.apk",
    ]


@pytest.mark.parametrize("end", ["exit 1", "exit 0"])
def test_an_app_that_android_refuses_ends_the_run(tmp_path, end):
    code, said, fault, asked = put(tmp_path, f'case "$*" in *" install "*) echo "Failure [OLDER]"; {end};; esac')
    assert code == 1
    assert "went on" not in said
    assert "Failure [OLDER]" in said + fault
    assert "step 2 of 2" in fault
    assert len(asked) == 3


def test_every_installation_goes_these_two_steps():
    rest = SCRIPT.replace(function("put_app"), "")
    assert not re.search(r"(\}\"|within \d+|pm) install\b", rest)
    assert re.findall(r"put_app \"\$(\w+)\"", rest) == ["APK", "OLDER", "APK", "real", "APK", "FINISHED", "KEPT", "APK"]


def test_both_phone_scripts_load_the_one_way_to_install():
    two = (ROOT / "config/scripts/two_apps.sh").read_text(encoding="utf-8")
    for text in (two, SCRIPT.removeprefix(INSTALL)):
        assert text.count('source "$(dirname "$0")/phone_install.sh"\n') == 1
        assert not re.search(r"^(within|where|verifier|put_app)\(\)", text, re.MULTILINE), "no copy"
    assert re.findall(r'put_app "\$(\w+)"', two) == ["TEST_APK", "REAL_APK"]
    assert not re.search(r"(\}\"|within \d+|pm) install\b", two)


def test_what_the_phone_says_never_gets_into_an_answer_and_takes_no_input(tmp_path):
    adb = 'case "$*" in *pidof*) exec sleep 30;; *) cat; echo about the phone;; esac'
    code, said, fault = ask(tmp_path, adb, 'x="$(within 1 shell pidof x)" || echo "code $? said $x"; cat')
    assert (code, said) == (0, "code 124 said \na\nb\n")
    assert "about the phone" in fault


def test_on_the_phone_of_a_person_no_list_of_its_apps_is_shown(tmp_path):
    adb = 'case "$*" in *" install "*) exec sleep 30;; *) echo "asked: $*";; esac'
    _, _, fault = ask(tmp_path, adb, "KEPT=installed.apk; within 1 install x")
    assert "meminfo" in fault
    assert not re.search("logcat|dumpsys|screencap|uiautomator|settings", fault)
    assert "a question can wait there for an answer, for example of Google Play Protect" in fault


def test_no_run_changes_who_looks_at_an_app(tmp_path):
    """The look is only told, on an emulator before the first installation; on the phone of a person nobody asks for it."""
    verifier = [line for line in run_it(tmp_path)[2].splitlines() if "verifier" in line]
    assert len(verifier) == 1
    assert "settings get global" in verifier[0]
    (tmp_path / "person").mkdir()
    asked = run_it(tmp_path / "person", tmp_path / "person/kept.apk")[2]
    assert "verifier" not in asked
    assert not re.search(r"settings (put|delete)", SCRIPT)


# A phone that does everything right: it remembers what was asked, which file was brought last and which part runs.
GOOD = """
here="$(dirname "$0")"; shift 2; asked="$*"; echo "$asked" >> "$here/asked"
case "$asked" in
  push*) echo "$2" > "$here/brought";;
  *"pm install"*) cp "$(cat "$here/brought")" "$here/on-the-phone"; echo Success;;
  *"pm path"*) sha256sum "$here/on-the-phone";;
  *getprop*) echo 1;;
  *"dumpsys power"*) echo mWakefulness=Awake;;
  *stay_on_while*) echo 3;;
  *journey-part*) echo "$asked" | sed 's/.*echo \\([0-9]*\\) .*/\\1/' > "$here/part"; rm -f "$here/ended";;
  *"date +%s"*) echo 1700000000000;;
  *pidof*) [ -e "$here/ended" ] || echo 77;;
  *"logcat -d"*) if [ "$(cat "$here/part")" = 3 ]; then touch "$here/ended"; echo "JOURNEYS: the app is closed now"
                 else echo "All tests passed!"; fi;;
  *seen-answers*) echo "the answers of the phone";;
esac"""


def run_it(tmp_path, *more, adb=GOOD, script=None, **names):
    """The real script with a clock that does not wait, in a folder of its own."""
    for name, words in {
        "adb": adb,
        "sleep": ":",
        "python3": ":",
        "aapt2": "echo \"package: name='com.dkbondtracker.app.test' \"",
    }.items():
        place = tmp_path / "sdk/build-tools/1" / name if name == "aapt2" else tmp_path / name
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(f"#!/bin/bash\n{words}\n", encoding="utf-8")
        place.chmod(0o755)
    for name in ("app.apk", "older.apk", "kept.apk"):
        (tmp_path / name).write_text(name, encoding="utf-8")
    (tmp_path / "on-the-phone").write_text("kept.apk", encoding="utf-8")
    work = tmp_path / "project"
    work.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in {"RUNNER_TEMP", "DKBT_SPEED", "DKBT_RAN"}}
    path = f"{tmp_path}:{os.environ['PATH']}"
    ran = subprocess.run(
        ["bash", script or ROOT / "config/scripts/journeys.sh", tmp_path / "app.apk", *more],
        env={**env, "PATH": path, "DKBT_DEVICE": "emulator-1", "ANDROID_HOME": str(tmp_path / "sdk"), **names},
        cwd=work,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return ran.returncode, ran.stdout + ran.stderr, (tmp_path / "asked").read_text(encoding="utf-8")


def test_the_answers_of_the_phone_stay_out_of_the_project_folder(tmp_path):
    code, said, _ = run_it(tmp_path)
    assert (code, said.splitlines()[-2:]) == (0, ["the answers of the phone", "all journeys passed"])
    assert list((tmp_path / "project").iterdir()) == []


def test_on_github_the_answers_of_the_phone_are_kept_with_the_pictures(tmp_path):
    (tmp_path / "runner/seen").mkdir(parents=True)
    code, said, _ = run_it(tmp_path, RUNNER_TEMP=str(tmp_path / "runner"))
    assert code == 0
    assert "the answers of the phone" in said
    assert (tmp_path / "runner/seen/zz-answers.txt").read_text(encoding="utf-8") == "the answers of the phone\n"


def refusing(name, step="install"):
    """The good phone, but this one file cannot be brought, or not be installed."""
    test = f'case "$*" in *push*{name}*) echo "$*" >> "$(dirname "$0")/asked"; exit 7;; esac'
    if step == "install":
        test = f'case "$*" in *"pm install"*) ! grep -q "{name}" "$(dirname "$0")/brought" || exit 7;; esac'
    return f"{test}\n{GOOD}"


@pytest.mark.parametrize("step", ["push", "install"])
def test_an_update_whose_new_app_does_not_arrive_ends_the_run(tmp_path, step):
    """The older app is in, the new one is not: no part may run, or the older app is taken for the new one."""
    code, said, asked = run_it(tmp_path, "older", tmp_path / "older.apk", adb=refusing("app.apk", step))
    assert code == 7
    assert "the app is not installed: step" in said
    assert (tmp_path / "on-the-phone").read_text(encoding="utf-8") == "older.apk", "the run got as far as the update"
    assert "journey-part" not in asked
    assert "the update kept everything" not in said


@pytest.mark.parametrize("step", ["push", "install"])
def test_on_the_phone_of_a_person_a_failed_app_ends_the_run_and_the_test_app_stays(tmp_path, step):
    code, said, asked = run_it(tmp_path, tmp_path / "kept.apk", adb=refusing("app.apk", step))
    assert code == 7
    assert "the test app is back, the same file as before" in said
    assert "journey-part" not in asked
    assert "all journeys passed" not in said


@pytest.mark.parametrize("step", ["push", "install"])
def test_a_test_app_that_cannot_be_put_back_is_named_and_the_run_is_red(tmp_path, step):
    """All journeys passed, and only the last step fails: the run must still say so and end red."""
    code, said, asked = run_it(tmp_path, tmp_path / "kept.apk", adb=refusing("kept.apk", step))
    assert "all journeys passed" in said
    assert code == 1
    assert "the test app is NOT back, install" in said
    assert asked.count("kept.apk") == 1, "no silent second try"


@pytest.mark.parametrize("before", [0, 7])
@pytest.mark.parametrize(
    ("fault", "said"),
    [
        ("", "the test app is back"),
        ("within() { return 124; }", "the test app is back"),  # the app is not ended
        ("inside() { return 3; }", "the test app is back"),  # the folder of the journeys stays
        ("private() { echo other; }", "the bonds or secrets of the test app CHANGED"),
        ("put_app() { echo put; return 3; }", "the test app is back"),  # although the phone shows the right file
        ("installed() { echo 2; }", "the test app is NOT back"),
    ],
)
def test_one_failed_step_of_the_put_back_is_red_and_every_other_step_is_done(fault, said, before):
    good = """set -euo pipefail
within() { :; }; PHONE=(within); READY=1; APP=x; FOLDER=f; KEPT=kept.apk; BEFORE=same
inside() { :; }; private() { echo same; }; put_app() { echo put; }; sum() { echo 1; }; installed() { echo 1; }"""
    words = f"{good}\n{fault}\n{function('put_back')}\n(exit {before}) || put_back\nput_back"
    ran = subprocess.run(["bash", "-c", words], capture_output=True, text=True, timeout=20, check=False)
    assert ran.returncode == (1 if fault else before)
    lines = ran.stdout.splitlines()
    assert lines[1] == "put", "the test app is put back after every fault"
    assert len(lines) == 3 and said in ran.stdout


@pytest.mark.parametrize("rm", ["exit 1", "exec sleep 30"])
def test_a_file_that_cannot_be_deleted_is_named_and_changes_nothing_else(tmp_path, rm):
    adb = f'case "$*" in *" install "*) echo Success;; *" rm -f "*) {rm};; esac'
    call = f"PHONE=(within 1); SLOW=(within 300)\n{function('put_app')}\nput_app my.apk; echo went on"
    code, said, fault = ask(tmp_path, adb, call)
    assert (code, said.endswith("went on\n")) == (0, True)
    assert "the file /data/local/tmp/journeys.apk is still on the phone" in fault
    assert "not installed" not in fault and "where the phone stands" not in fault


def test_a_failed_delete_does_not_hide_a_failed_installation(tmp_path):
    code, _, fault, asked = put(tmp_path, 'case "$*" in *" install "*) exit 5;; *" rm -f "*) exit 1;; esac')
    assert (code, len(asked)) == (5, 3)
    assert "still on the phone" in fault and "step 2 of 2" in fault


# The good phone, on which one part of the journeys can fail. It also holds an older app, and Android that knows one finger.
ONE_FAILS = r"""
here="$(dirname "$0")"; part="$(cat "$here/part" 2>/dev/null)"
case "$*" in
  *journey-part*) echo "$*" | sed 's/.*echo \([0-9]*\) .*/\1/' >> "$here/parts";;
  *"finger touch 9"*) echo x >> "$here/refused";;
  *"finger touch 1"*) touch "$here/known";;
  *"dumpsys fingerprint"*) echo "{\"count\":1,\"reject\":$(cat "$here/refused" 2>/dev/null | wc -l)}"; exit 0;;
  *"ls files"*) echo bonds.before-v3.db; exit 0;;
  *"logcat -d"*)
    if [ "$part" = 7 ]; then echo "JOURNEYS: the lock page is there"; [ -e "$here/known" ] || exit 0; fi
    if [ "$part" = "$FAILS" ]; then echo "Some tests failed"; exit 0; fi
    if [ "$part" = 7 ]; then echo "JOURNEYS: the real app is open"; fi;;
esac
"""
# the two ways in which journey-tests.yml runs the journeys, and the parts of each
WAYS = {
    "journeys": ((), {"11", "1", "2", "3", "4", "8", "9", "10"}),
    "update": (("older", "older.apk"), {"5", "6", "11", "7"}),
}


def parts_run(folder, way, fails=""):
    """How the real script ends when this one part fails, and the parts that it started."""
    folder.mkdir()
    (folder / "real-id.apk").write_text("the real id", encoding="utf-8")
    code, said, _ = run_it(folder, *WAYS[way][0], adb=ONE_FAILS + GOOD, FAILS=fails)
    return code, said, (folder / "parts").read_text(encoding="utf-8").split()


@pytest.mark.parametrize("way", WAYS)
def test_every_part_of_the_journeys_runs_and_its_failure_is_red(tmp_path, way):
    """Issue 705, point 7: "for part in 9 10" left out part 8, and everything stayed green."""
    code, said, started = parts_run(tmp_path / "good", way)
    assert (code, sorted(started)) == (0, sorted(WAYS[way][1])), said
    with ThreadPoolExecutor() as side_by_side:
        ends = side_by_side.map(lambda part: parts_run(tmp_path / part, way, part)[0], started)
        assert dict(zip(started, ends, strict=True)) == dict.fromkeys(started, 1)


def test_no_part_of_the_journeys_is_left_out():
    """Each part of the code is in one of the two ways, and check_fault_list.py reads the same parts out of the script."""
    dart = (ROOT / "apps/frontend/integration_test/journeys_test.dart").read_text(encoding="utf-8")
    assert set(faults.journey_cases(dart)) == faults.journey_parts(SCRIPT) == set.union(*(parts for _, parts in WAYS.values()))
