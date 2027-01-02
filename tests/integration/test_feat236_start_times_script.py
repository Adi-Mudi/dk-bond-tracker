"""config/scripts/start_times.sh: a slower start turns it red, and it never passes without a proof (issue 705, FEAT-236).

Here the phone is simulated, but its app is a real process with a real wait, and the script measures it with its own clock."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "config/scripts/start_times.sh"
SCRIPT = FILE.read_text(encoding="utf-8")
APP = "com.dkbondtracker.app.test"
FIRST_PAGE = "No bonds in your watchlist yet"

# Each program of the phone. The installed "apk" is a few lines: seconds until the page stands there, and what the page says.
PROGRAMS = {
    "adb": """shift 2; echo "$*" >> "$PHONE/said"
case "$1" in
  shell) shift; if [ "$*" = "$QUIET" ]; then exec sleep 30; fi; exec sh -c "$*" ;;
  push) cp "$2" "$PHONE/phone.sh" ;;
  install) cp "$2" "$PHONE/app" ;;
  uninstall) [ -f "$PHONE/app" ] && rm "$PHONE/app" ;;
esac""",
    "sh": f'[ "$1" != /data/local/tmp/start_times.sh ] || {{ shift; set -- "$PHONE/phone.sh" "$@"; }}; exec /bin/sh "$@"',
    "getprop": "echo 1",
    "settings": ":",
    "rm": 'case "$*" in *data/local*) ;; *) exec /bin/rm "$@" ;; esac',
    "cat": 'case "$1" in /data/*) exec /bin/cat "$PHONE/page.xml" ;; *) exec /bin/cat "$@" ;; esac',
    "wm": "echo 'Physical size: 4x12'",
    "pm": f'[ ! -f "$PHONE/app" ] || echo package:{APP}',
    "pidof": '[ -f "$PHONE/id" ] && kill -0 "$(/bin/cat "$PHONE/id")" 2>/dev/null && /bin/cat "$PHONE/id"',
    "screencap": """printf '0123456789abcdef'; date +%N | cut -c1-8 | tr -d '\\n'; printf 'theclock'
if [ -n "$HIDDEN" ]; then echo black; else cat "$PHONE/screen"; fi; [ -z "$MOVES" ] || date +%N""",
    "am": """if [ "$1" = force-stop ]; then
  if [ -f "$PHONE/id" ]; then kill "$(/bin/cat "$PHONE/id")" 2>/dev/null; /bin/rm "$PHONE/id"; fi; echo icons > "$PHONE/screen"; exit 0
fi
echo loading > "$PHONE/screen"
setsid bash -c '. "$PHONE/app"; sleep "$TAKES"; echo "$SAYS" > "$PHONE/screen"; exec sleep 60' >/dev/null 2>&1 &
echo $! > "$PHONE/id" """,
    "uiautomator": """printf '<hierarchy><node text="" content-desc="%s" bounds="[0,0][4,4]"/></hierarchy>' "$(/bin/cat "$PHONE/screen")" > "$PHONE/page.xml" """,
}


@pytest.fixture
def phone(tmp_path):
    (tmp_path / "bin").mkdir()
    for name, text in PROGRAMS.items():
        (tmp_path / "bin" / name).write_text(f"#!/bin/bash\n{text}\n", encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    tools = tmp_path / "sdk/build-tools/36"
    tools.mkdir(parents=True)
    (tools / "aapt2").write_text('#!/bin/bash\n. "$3"; echo "$ID"\n', encoding="utf-8")
    (tools / "aapt2").chmod(0o755)
    around = {
        "PATH": f"{tmp_path}/bin:/usr/bin:/bin",
        "PHONE": str(tmp_path),
        "TMPDIR": str(tmp_path),
        "ANDROID_HOME": str(tmp_path / "sdk"),
        "DKBT_DEVICE": "emulator-5554",
    }

    def run(older, newer, *limit, script=SCRIPT, **more):
        (tmp_path / "s.sh").write_text(script.replace("    sleep 1\n", "    sleep 0.1\n"), encoding="utf-8")
        for name, one in (("old.apk", older), ("new.apk", newer)):
            lines = {"ID": APP, "TAKES": "0.1", "SAYS": FIRST_PAGE} | one
            (tmp_path / name).write_text("".join(f"{k}='{v}'\n" for k, v in lines.items()), encoding="utf-8")
        return subprocess.run(
            ["bash", str(tmp_path / "s.sh"), str(tmp_path / "old.apk"), str(tmp_path / "new.apk"), *limit],
            env=around | more,
            capture_output=True,
            text=True,
            timeout=120,
        )

    yield run
    subprocess.run([str(tmp_path / "bin/am"), "force-stop", APP], env=around, check=True)


def test_FEAT236_XC12_TC69_a_planted_delay_is_red(phone):
    ran = phone({}, {"TAKES": "0.6"}, "300")
    assert ran.returncode == 1 and "SLOWER: more than the limit of 300 ms" in ran.stderr, ran.stdout + ran.stderr
    assert re.findall(r"^(older|newer) (\d+): \d+ ms", ran.stdout, re.M) == [
        (name, str(n)) for n in range(1, 11) for name in ("older", "newer")
    ]
    assert len(re.findall(r"(?m)^(?:older|newer): .* \| middle \d+ ms, worst \d+ ms$", ran.stdout)) == 2


def test_FEAT236_XC12_TC70_identical_files_are_green_and_give_a_limit(phone, tmp_path):
    ran = phone({}, {}, "300")
    assert ran.returncode == 0 and "not slower than the limit" in ran.stdout, ran.stdout + ran.stderr
    assert re.search(r"identical files: a limit from this run is \d+ ms", ran.stdout)
    said = (tmp_path / "said").read_text(encoding="utf-8").splitlines()
    kinds = [one.split()[0] for one in said if one.startswith(("install", "uninstall"))]
    assert kinds == ["uninstall", "install"] * 20  # never two apps together


def judged(folder, older, newer, limit="", same=""):
    (folder / "times").write_text("".join(f"older {a}\nnewer {b}\n" for a, b in zip(older, newer, strict=True)), encoding="ascii")
    steps = SCRIPT[SCRIPT.index("judge() {") : SCRIPT.index("away() {")]
    (folder / "j.sh").write_text(f'{steps}\njudge "$@"\n', encoding="utf-8")
    return subprocess.run(
        ["bash", str(folder / "j.sh"), str(folder / "times"), limit, same], capture_output=True, text=True, timeout=60
    )


OLD = [3000, 3040, 3010, 3090, 3020, 3060, 3030, 3080, 3050, 3070]  # middle 3045


@pytest.mark.parametrize(("more", "code"), [(100, 0), (101, 1), (-500, 0)])
def test_FEAT236_XC12_TC69_the_middle_is_judged_exactly(tmp_path, more, code):
    ran = judged(tmp_path, OLD, [one + more for one in OLD], "100")
    assert ran.returncode == code and f"the newer app is {more:+d} ms" in ran.stdout
    assert "middle 3045 ms, worst 3090 ms" in ran.stdout and "UNSURE" not in ran.stdout


def test_FEAT236_XC12_TC70_one_late_start_is_no_slower_app_but_is_shown(tmp_path):
    ran = judged(tmp_path, OLD, [*OLD[:-1], 9000], "100")
    assert ran.returncode == 0 and "worst 9000 ms" in ran.stdout


def test_FEAT236_XC12_TC70_a_machine_that_swings_is_named(tmp_path):
    wild = [1000, 5000, 1500, 4500, 2000, 4000, 2500, 3500, 1200, 4800]
    for newer in (wild[::-1], [one - 400 for one in wild]):
        unsure = judged(tmp_path, wild, newer, "100")
        assert unsure.returncode == 3 and unsure.stderr.startswith("UNSURE: this machine swings more than the limit of 100 ms")
        assert "not slower" not in unsure.stdout
    slower = judged(tmp_path, wild, [one + 9000 for one in wild], "100")
    assert slower.returncode == 1 and "SLOWER" in slower.stderr
    found = judged(tmp_path, wild, wild[::-1], "", "yes")
    assert found.returncode == 0 and int(re.search(r"this run is (\d+) ms", found.stdout)[1]) > 1000


@pytest.mark.parametrize(
    ("newer", "more", "words"),
    [
        ({"SAYS": "App locked"}, {}, "asks for the PIN"),
        ({"SAYS": "The app could not start"}, {}, "never showed"),
        ({"TAKES": "30"}, {}, "never showed"),
        ({"ID": "com.dkbondtracker.app"}, {}, "the same id"),
        ({"ID": "org.other"}, {}, "is not our app"),
        ({}, {"HIDDEN": "1"}, "stood there before the first picture"),
        ({}, {"MOVES": "1"}, "moves, so its picture is no sign"),
        ({}, {"QUIET": "wm size"}, "gave no answer in 1 seconds"),
    ],
)
def test_FEAT236_XC12_TC71_what_is_not_measured_is_red(phone, newer, more, words):
    short = SCRIPT.replace("WAIT=90", "WAIT=3").replace("within 60 shell", "within 1 shell" if "QUIET" in more else "within 60 shell")
    assert short != SCRIPT
    ran = phone({}, newer, "5000", script=short, **more)
    assert ran.returncode != 0 and words in ran.stderr and "allows" not in ran.stdout, ran.stdout + ran.stderr


@pytest.mark.parametrize(
    ("limit", "more", "words"),
    [
        ((), {}, "no limit is named"),
        (("0",), {}, "must be whole milliseconds"),
        (("fast",), {}, "must be whole milliseconds"),
        (("100",), {"DKBT_STARTS": "9"}, "must be 10 or more"),
        (("100",), {"DKBT_STARTS": "09"}, "must be 10 or more"),
        (("100",), {"DKBT_DEVICE": "RMX1801"}, "is no emulator"),
    ],
)
def test_FEAT236_XC12_TC71_a_wrong_call_does_nothing(phone, tmp_path, limit, more, words):
    ran = phone({}, {"TAKES": "0.2"}, *limit, **more)
    assert ran.returncode == 1 and words in ran.stderr
    assert not (tmp_path / "said").exists()


def test_FEAT236_XC12_TC72_the_sign_is_the_empty_page_and_works_with_release_files():
    texts = json.loads((ROOT / "apps/frontend/lib/l10n/app_en.arb").read_text(encoding="utf-8"))
    assert f'FIRST_PAGE="{texts["emptyTitle"]}"' in SCRIPT and f"PASSWORD|{texts['appLocked']}" in SCRIPT
    steps = re.sub(r"(?m)#.*$", "", SCRIPT)
    assert "run-as" not in steps and "logcat" not in steps, "a release file allows neither"
    assert os.access(FILE, os.X_OK) == os.access(FILE.with_name("journeys.sh"), os.X_OK)
