"""The run on the emulator answers one message of Android, and a fault of our own app stays a fault."""

import re
import subprocess
from pathlib import Path

import pytest

SCRIPT = (Path(__file__).resolve().parents[2] / "config/scripts/journeys.sh").read_text(encoding="utf-8")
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
    lines = [function(name) for name in ("stop", "place_of", "answered", "calm")]
    phone = f"""
set -euo pipefail
cd {tmp_path}; sleep() {{ :; }}
shown_page() {{ local n; n="$(wc -l < taps)"; cat "$n" 2>/dev/null || cat {len(pages) - 1}; }}
phone() {{ echo "$2" >> taps; }}
PHONE=(phone)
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
    code = f'set -euo pipefail; PATH="{tmp_path}:$PATH"; DKBT_DEVICE=one\n{function("within")}\n{call}'
    ran = subprocess.run(["bash", "-c", code], input="a\nb\n", capture_output=True, text=True, timeout=60, check=False)
    return ran.returncode, ran.stdout, ran.stderr


def test_a_phone_that_never_answers_ends_the_run_and_the_command_is_named(tmp_path):
    code, said, fault = ask(tmp_path, "exec sleep 30", "within 1 shell pidof x; echo went on")
    assert (code, said) == (124, "")
    assert "no answer in 1 seconds: adb shell pidof x" in fault


def test_a_phone_that_answers_is_not_changed_by_the_limit(tmp_path):
    assert ask(tmp_path, 'echo "$@"; cat', "within 9 shell -T x") == (0, "-s one shell -T x\na\nb\n", "")
    assert ask(tmp_path, "exit 3", "within 9 shell x")[0] == 3


def test_every_command_to_the_phone_has_the_limit():
    lines = [line.split("#")[0] for line in SCRIPT.splitlines()]
    assert [line.strip() for line in lines if re.search(r"\badb -s\b", line)] == [
        'timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?'
    ]
    assert not [line for line in lines if re.search(r"^PHONE=|^SLOW=", line) and "(within " not in line]


def test_the_test_app_comes_back_also_when_the_phone_was_silent_once():
    assert 'am force-stop "$APP" || code=1' in function("put_back")
