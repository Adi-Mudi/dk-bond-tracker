"""The lock hangs on one thing only: the id that Android gives to the app. No switch and no kind of build can change it.

Fixed rule of the Developer, 2027-01-02: every TEST app opens without PIN and finger, the real app always asks (SEC-02)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "apps/frontend"
TEST_ID = "com.dkbondtracker.app.test"
MAIN = (APP / "lib/main.dart").read_text(encoding="utf-8")
RULE_FILE = APP / "lib/core/storage/phone_lock.dart"
KOTLIN = (APP / "android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
GRADLE = (APP / "android/app/build.gradle.kts").read_text(encoding="utf-8")
BUILD = (ROOT / "config/scripts/build_android.sh").read_text(encoding="utf-8")
JOURNEYS = (ROOT / "config/scripts/journeys.sh").read_text(encoding="utf-8")
KINDS_AND_SWITCHES = re.compile(r"\bk(?:Debug|Profile|Release)Mode\b|\bfromEnvironment\b|\bPlatform\.environment\b")


def part(text, start):
    """From this line to the end of its statement."""
    assert text.count(start) == 1, f"{start!r} stands {text.count(start)} times"
    return text.partition(start)[2].partition(";")[0]


def test_FEAT236_XC9_TC38_the_rule_asks_no_switch_and_no_kind_of_build():
    assert not KINDS_AND_SWITCHES.search(RULE_FILE.read_text(encoding="utf-8"))
    assert part(MAIN, "final noLock =").strip() == "opensWithoutLock(widget.startWords)"
    assert MAIN.count("noLock") == 2, "made once, used once"
    old = "WITHOUT_" + "LOCK"
    files = [BUILD, JOURNEYS, *(one.read_text(encoding="utf-8") for one in APP.glob("lib/**/*.dart"))]
    assert not [one for one in files if old in one]


def test_FEAT236_XC9_TC38_the_word_is_the_id_that_android_gives():
    assert part(MAIN, "void main(List<String> ").startswith("startWords) {")
    assert "startWords: startWords," in MAIN
    start = KOTLIN.partition("private fun keepOneEngine() {")[2].partition("\n    }")[0]
    assert re.search(r"executeDartEntrypoint\([^\n]*createDefault\(\), listOf\(packageName\)\)", start)
    assert TEST_ID not in KOTLIN


def test_FEAT236_XC9_TC39_a_release_never_gets_the_real_id_for_the_emulator():
    """The switch for the real id makes a debug file only, and only the way to the emulator sets it."""
    line = next(one.strip() for one in GRADLE.splitlines() if "val isTest =" in one)
    assert line == 'val isTest = name != "release" && !(name == "debug" && realIdForEmulator)'
    switch = "ORG_GRADLE_PROJECT_dkbtRealIdForEmulator"
    lines = [one.strip() for one in BUILD.splitlines() if switch in one]
    assert lines[0].startswith(f"unset {switch}"), "a word from outside never counts"
    assert len(lines) == 2
    way = BUILD[: BUILD.index(lines[1])]
    assert way.rindex('if [ "$FOR" = emulator ]; then') > way.rindex('if [ "$MODE" = journeys ]; then')
    assert '[[ "${DKBT_DEVICE:-}" == emulator-* ]]' in way, "looked at before the build"


def test_FEAT236_XC9_TC39_the_phone_test_shows_both():
    """On GitHub's test phone: the TEST app first of all, and again with a PIN; then the same app with the real id."""
    emulator = JOURNEYS[JOURNEYS.index("then on_emulator; ") :]
    assert emulator.index("start 11; finish 11 passed") < emulator.index("start 1")
    finger = JOURNEYS.partition("\nfinger_test() {")[2].partition("\n}\n")[0]
    steps = ["enroll", "start 11; finish 11 passed", "only_an_emulator", "APP=com.dkbondtracker.app\n", "start 7", "finish 7 passed"]
    places = [finger.index(one) for one in steps]
    assert places == sorted(places)
