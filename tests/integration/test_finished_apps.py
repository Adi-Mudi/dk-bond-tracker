# traces: FEAT-236, SEC-02
"""config/scripts/journeys.sh <TEST app> finished <real app>: both finished files on an emulator, here with a stand-in for adb.

The stand-in shows one page for each app and remembers what was typed, so a fault of the app can be played."""

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REAL = "com.dkbondtracker.app"
TEST = "com.dkbondtracker.app.test"
OPEN = '<node package="{app}" text="" content-desc="Watchlist&#10;Tab 2 of 5" password="false" bounds="[0,0][10,10]" />'
LOCKED = '<node package="{app}" text="" content-desc="Unlock" password="false" bounds="[4,4][8,8]" />'
ASKS = '<node package="com.android.systemui" text="" content-desc="" password="true" bounds="[0,0][10,10]" />'

# pages/<app> is the page after the start; .back the one after Back, .tapped after a tap on Unlock, .typed after the PIN. Each start writes the app into "front".
ADB = r"""#!/bin/bash
shift 2; words="$*"; echo "$words" >> calls
case "$*" in
  *getprop*) echo 1;;
  *"pm install"*) echo Success;;
  *"am force-stop"*) rm -f "runs-${words##* }";;
  *"am start"*) app="${words#*-n }"; app="${app%%/*}"; echo "$app" > front; echo x >> "starts-$app"; rm -f looks; touch "runs-$app";;
  *"uiautomator dump"*) app="$(cat front)"; echo x >> looks
    # the script closes the TEST app before it opens the real one; both open together are the test of two_apps.sh
    if [ "$app" = com.dkbondtracker.app ] && [ -e runs-com.dkbondtracker.app.test ]; then
      echo '<hierarchy><node package="com.dkbondtracker.app" text="" content-desc="The app could not start" password="false" bounds="[0,0][1,1]" /></hierarchy>'
    elif [ -e "pages/$app.again" ] && [ "$(grep -c x "starts-$app")" -ge 2 ]; then cat "pages/$app.again"
    elif [ -e "pages/$app.later" ] && [ "$(grep -c x looks)" -ge 2 ]; then cat "pages/$app.later"
    elif [ -e typed ] && [ -e "pages/$app.typed" ]; then cat "pages/$app.typed"
    elif [ -e tapped ] && [ -e "pages/$app.tapped" ]; then cat "pages/$app.tapped"
    elif [ -e back ] && [ -e "pages/$app.back" ]; then cat "pages/$app.back"; else cat "pages/$app"; fi;;
  *"input text 1111"*) touch typed;;
  *"input tap"*) touch tapped; rm -f back;;
  *"keyevent BACK"*) touch back; rm -f tapped;;
esac
exit 0
"""


def finished(tmp_path, script=None, **pages):
    """Runs the script; pages: what each app shows at its start, and the real app after Back, Unlock and the PIN."""
    shown = {"test": OPEN, "real": ASKS, "back": LOCKED, "tapped": ASKS, "typed": OPEN, **pages}
    (tmp_path / "pages").mkdir()
    for name, file, app in (
        ("test", TEST, TEST),
        ("real", REAL, REAL),
        ("typed", f"{REAL}.typed", REAL),
        ("again", f"{TEST}.again", TEST),  # the second start
        ("later", f"{REAL}.later", REAL),  # the second look at the same start
        ("back", f"{REAL}.back", REAL),  # the question is sent away
        ("tapped", f"{REAL}.tapped", REAL),  # after a tap on Unlock
    ):
        if name not in shown:
            continue
        page = f"<hierarchy>{shown[name].format(app=app)}</hierarchy>"
        (tmp_path / "pages" / file).write_text(page, encoding="utf-8")
    for name, text in (("adb", ADB), ("sleep", "#!/bin/bash\n")):
        (tmp_path / "bin").mkdir(exist_ok=True)
        (tmp_path / "bin" / name).write_text(text, encoding="utf-8")
        (tmp_path / "bin" / name).chmod(0o755)
    done = subprocess.run(
        [
            "bash",
            str(script or ROOT / "config/scripts/journeys.sh"),
            "test.apk",
            "finished",
            "real.apk",
        ],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
            "DKBT_DEVICE": "emulator-5554",
        },
        capture_output=True,
        text=True,
        timeout=100,
        check=False,
    )
    return done, (tmp_path / "calls").read_text(encoding="utf-8")


def test_FEAT236_XC9_TC54_the_test_app_opens_and_the_real_app_asks(tmp_path):
    done, calls = finished(tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "the finished TEST app opens without a question" in done.stdout
    assert "the finished real app opens only with the PIN" in done.stdout
    for app in (
        TEST,
        REAL,
    ):  # nothing stays: the older app of the next test could not go over a release
        assert f"uninstall {app}\n" in calls
    assert "locksettings clear --old 1111" in calls


@pytest.mark.parametrize(
    "pages, said",
    [
        ({"test": LOCKED}, "the finished TEST app has a lock"),
        ({"test": ASKS}, "the finished TEST app has a lock"),
        ({"test": "{app}"}, "the finished TEST app never opened"),
        ({"real": OPEN}, "the finished real app is open without a question"),
        ({"real": "{app}"}, "the finished real app never showed its lock"),
        ({"typed": LOCKED}, "the finished real app did not open with the PIN"),
        ({"again": LOCKED}, "the finished TEST app has a lock"),
        ({"later": OPEN}, "the finished real app is open without a question"),
        ({"real": LOCKED, "later": OPEN}, "the finished real app is open without a question"),
        ({"real": LOCKED, "tapped": OPEN}, "the finished real app opened after Unlock without the PIN"),
        ({"tapped": OPEN}, "the finished real app opened after Unlock without the PIN"),
        ({"back": OPEN}, "the finished real app opened after Unlock without the PIN"),
        ({"back": ASKS}, "the finished real app did not open with the PIN"),
    ],
)
def test_FEAT236_XC9_TC54_a_finished_app_with_the_wrong_lock_is_a_fault(tmp_path, pages, said):
    done, calls = finished(tmp_path, **pages)
    assert done.returncode == 1
    assert said in done.stdout
    assert f"uninstall {REAL}\n" in calls and "locksettings clear" in calls


def test_FEAT236_XC9_TC54_a_fault_shows_the_last_page(tmp_path):
    page = OPEN.replace("Watchlist", "Something else")
    done, _ = finished(tmp_path, typed=page)
    assert "the finished real app did not open with the PIN" in done.stdout
    assert "Something else" in done.stdout


def test_FEAT236_XC9_TC54_never_on_the_phone_of_a_person(tmp_path):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/adb").write_text('#!/bin/bash\necho "$*" >> calls\n', encoding="utf-8")
    (tmp_path / "bin/adb").chmod(0o755)
    done = subprocess.run(
        [
            "bash",
            str(ROOT / "config/scripts/journeys.sh"),
            "test.apk",
            "finished",
            "real.apk",
        ],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
            "DKBT_DEVICE": "a-phone",
        },
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 1
    calls = (tmp_path / "calls").read_text(encoding="utf-8")
    assert "install" not in calls and "locksettings" not in calls


@pytest.mark.parametrize("window", ["com.android.settings", "com.android.systemui"])
def test_FEAT236_XC9_TC54_the_window_of_android_gets_the_pin(tmp_path, window):
    """Android 9 asks in its Settings, Android 16 in its System UI."""
    asks = ASKS.replace("com.android.systemui", window)
    done, calls = finished(tmp_path, real=asks, tapped=asks)
    assert done.returncode == 0, done.stdout + done.stderr
    assert calls.count("input text 1111") == 1


@pytest.mark.parametrize("window", ["com.other.window", REAL, "com.android.systemui.fake", "com.google.android.inputmethod.latin"])
def test_FEAT236_XC9_TC54_no_other_password_box_gets_the_pin(tmp_path, window):
    """A box of our own app or of another one is not the question of Android (issue 705)."""
    asks = ASKS.replace("com.android.systemui", window)
    done, calls = finished(tmp_path, tapped=asks)
    assert done.returncode == 1
    assert "the finished real app did not open with the PIN" in done.stdout
    assert "input text" not in calls


def test_FEAT236_XC9_TC54_a_question_that_came_late_is_sent_away_too(tmp_path):
    """The lock page is there before the question of the start: that question is not yet the answer to Unlock."""
    done, calls = finished(tmp_path, real=LOCKED)
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.findall(r"input (tap|keyevent BACK|text)", calls) == ["tap", "keyevent BACK", "tap", "text"]


@pytest.mark.parametrize(("window", "typed"), [("com.android.settings", True), ("com.other.window", False)])
def test_FEAT236_XC9_TC54_the_finger_is_set_up_with_the_pin_only_in_the_window_of_android(tmp_path, window, typed):
    script = (ROOT / "config/scripts/journeys.sh").read_text(encoding="utf-8")
    parts = [
        re.search(rf"^{name}\(\) \{{(?:.*\}}$|(?:.*\n)*?\}}$)", script, re.MULTILINE)[0]
        for name in ("stop", "place_of", "answered", "seen_of", "enroll")
    ]
    page = f"<hierarchy>{ASKS.replace('com.android.systemui', window)}</hierarchy>"
    code = f"""set -euo pipefail; cd {tmp_path}; PIN=1111; KNOWN=1; APP={TEST}
sleep() {{ :; }}; touch_with() {{ :; }}; shown_page() {{ echo '{page}'; }}
phone() {{ echo "$*" >> calls; }}; PHONE=(phone); SLOW=(phone)
fingers() {{ grep -c "input text 1111" calls || true; }}
"""
    words = code + "\n".join(parts) + "\nenroll"
    done = subprocess.run(["bash", "-c", words], capture_output=True, text=True, timeout=60, check=False)
    assert (done.returncode == 0) is typed, done.stdout + done.stderr
    assert ("input text" in (tmp_path / "calls").read_text(encoding="utf-8")) is typed
