"""The lock hangs on one thing only: the id that Android gives to the app. No switch and no kind of build can change it.

Fixed rule of the Developer, 2027-01-02: every TEST app opens without PIN and finger, the real app always asks (SEC-02)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "apps/frontend"
TEST_ID = "com.dkbondtracker.app.test"
MAIN = (APP / "lib/main.dart").read_text(encoding="utf-8")
RULE_FILE = APP / "lib/core/storage/phone_lock.dart"
KOTLIN = (
    APP / "android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt"
).read_text(encoding="utf-8")
GRADLE = (APP / "android/app/build.gradle.kts").read_text(encoding="utf-8")
BUILD = (ROOT / "config/scripts/build_android.sh").read_text(encoding="utf-8")
JOURNEYS = (ROOT / "config/scripts/journeys.sh").read_text(encoding="utf-8")
# Everything that tells Dart code how it was built or where it runs
KINDS_AND_SWITCHES = re.compile(
    r"\bk(?:Debug|Profile|Release)Mode\b|\bkIs\w+|\w*Environment\b|\bappFlavor\b|\bassert\s*\(|\bPlatform\.|\bdefaultTargetPlatform\b"
)


def part(text, start):
    """From this line to the end of its statement."""
    assert text.count(start) == 1, f"{start!r} stands {text.count(start)} times"
    return text.partition(start)[2].partition(";")[0]


def names_in(code):
    """Every name in this code, also one inside "${...}" of a text."""
    inside = re.findall(r"\$\{([^}]*)\}|\$(\w+)", code)
    return set(re.findall(r"[A-Za-z_]\w*", re.sub(r"'[^']*'", "", code) + " ".join(a or b for a, b in inside)))


def code_of(file):
    """Dart code in one line, without comments."""
    text = file.read_text(encoding="utf-8")
    return " ".join(re.sub(r"^\s*//.*$", "", text, flags=re.MULTILINE).split())


def test_FEAT236_XC9_TC68_the_rule_uses_the_id_alone():
    """ "|| appFlavor == 'real'" opened the real app, and a list of forbidden words did not know this one. So the whole rule has
    its exact text, and the file with the rule and the question to Android may use only these names: a new name, whatever
    it asks, is read by a person first."""
    code = code_of(RULE_FILE)
    rule, start, question = code.partition("Future<bool> hasScreenLock(")
    assert (
        "const _ribbons = { 'com.dkbondtracker.app.test': 'TEST', 'com.dkbondtracker.app.dev': 'DEV', }; "
        "String? ribbonOf(List<String> startWords) => startWords.length == 1 ? _ribbons[startWords.single] : null; "
        "bool opensWithoutLock(List<String> startWords) => ribbonOf(startWords) != null; "
        "Future<bool> unlock("
    ) in rule
    assert names_in(rule) == set(
        """
        import export show const required return try on catch if await async null false bool String List Future
        _ribbons ribbonOf startWords length single opensWithoutLock
        unlock reason tapped window authenticate localizedReason sensitiveTransaction AppSettings askTwiceAfterAFace
        LocalAuthentication LocalAuthException LocalAuthExceptionCode e code noCredentialsSet MethodChannel invokeMethod
        """.split()
    )
    # FEAT-157 added one question for the page Settings at the end of the file. Its words are fixed, and its names
    # ("Exception", "true") are not allowed in the rule and in unlock().
    assert start + question == (
        "Future<bool> hasScreenLock({LocalAuthentication? window}) async { try { return await (window ?? "
        "LocalAuthentication()).isDeviceSupported(); } on Exception { return true; } }"
    )
    assert "hasScreenLock" not in MAIN


def test_FEAT236_XC9_TC38_the_rule_asks_no_switch_and_no_kind_of_build():
    assert not KINDS_AND_SWITCHES.search(code_of(RULE_FILE))
    assert part(MAIN, "final noLock =").strip() == "opensWithoutLock(widget.startWords)"
    assert MAIN.count("noLock") == 2, "made once, used once"
    old = "WITHOUT_" + "LOCK"
    files = [
        BUILD,
        JOURNEYS,
        *(one.read_text(encoding="utf-8") for one in APP.glob("lib/**/*.dart")),
    ]
    assert not [one for one in files if old in one]


def lines_with(word, text):
    """The lines of code that hold this word, without the comments."""
    return [
        line.strip()
        for line in text.splitlines()
        if re.search(word, line) and not line.strip().startswith("//")
    ]


def test_FEAT236_XC9_TC38_nothing_stands_beside_the_rule():
    """A fault beside the rule was seen by no test: "noLock || kReleaseMode", "noLock && !kReleaseMode" (TEST app 5210) and
    "unlock: kReleaseMode ? always yes : unlock". release_tests.sh runs the app as a release; here each line has its exact text."""
    assert lines_with(r"\bnoLock\b", MAIN) == [
        "final noLock = opensWithoutLock(widget.startWords);",
        "final shown = noLock",
    ]
    assert " ".join(part(MAIN, "final shown =").split()).startswith(
        "noLock ? page : AppLock( unlock: widget.unlock, "
    )
    assert lines_with(r"\bunlock\b", MAIN) == [
        "unlock: unlock,",
        "required this.unlock,",
        "final Unlock unlock;",
        "unlock: widget.unlock,",
    ]
    assert lines_with(r"\bribbon\b", MAIN) == [
        "final ribbon = ribbonOf(widget.startWords);",
        "return ribbon == null",
        "message: ribbon,",
    ]
    assert " ".join(part(MAIN, "return ribbon ==").split()).startswith(
        "null ? shown : Banner( message: ribbon, "
    )
    assert lines_with(r"\bstartWords\b", MAIN) == [
        "void main(List<String> startWords) {",
        "startWords: startWords,",
        "this.startWords = const [],",
        "final List<String> startWords;",
        "final noLock = opensWithoutLock(widget.startWords);",
        "final ribbon = ribbonOf(widget.startWords);",
    ]


def test_FEAT236_XC9_TC38_the_app_asks_for_its_kind_of_build_only_at_these_places():
    """A new place is read by a person first. None is in the rule, and none in the lock."""
    found = {}
    for file in sorted(APP.glob("lib/**/*.dart")):
        if lines := lines_with(KINDS_AND_SWITCHES, file.read_text(encoding="utf-8")):
            found[file.relative_to(APP / "lib").as_posix()] = lines
    assert found == {
        "core/storage/shell_log.dart": [
            "if (!kReleaseMode) event('DEBUG', 'screen_view', {'route': name});",
            "if (!kReleaseMode) FlutterError.presentError(details);",
            "return kReleaseMode;",
        ],
        "main.dart": [
            "'buildType': kReleaseMode ? 'release' : 'debug',",
            "final version = await engine.start(release: kReleaseMode);",
        ],
    }


def test_FEAT236_XC9_TC40_the_required_check_runs_the_app_as_a_release():
    """The check "code" calls make coverage-app; there the rule runs once more in an app that is compiled as a release."""
    made = (ROOT / "Makefile").read_text(encoding="utf-8")
    run = "config/scripts/release_tests.sh test/feat236_test_app_without_lock_test.dart"
    assert f"APP_RELEASE_TEST := bash {run}\n" in made
    way = made.partition("\ncoverage-app:")[2].partition("coverage-check:")[0]
    assert "\n\t$(APP_RELEASE_TEST)\n" in way
    assert "run: make coverage-app" in (
        ROOT / ".github/workflows/code-checks.yml"
    ).read_text(encoding="utf-8")
    script = (ROOT / "config/scripts/release_tests.sh").read_text(encoding="utf-8")
    assert "-Ddart.vm.product=true" in script and "--disable-dart-asserts" in script
    words = re.search(r"\n  for flavour in ([\w ]+); do", script)[1].split()
    assert set(words) == set(flavours()) - {"dev"}, "the DEV app is never a release"
    assert '"-DFLUTTER_APP_FLAVOR=$flavour"' in script


def test_FEAT236_XC9_TC43_the_speed_test_gets_the_words_of_the_start():
    """Without them the speed of a locked app would be measured, which is not the TEST app."""
    for name in ("journeys_test", "speed_test"):
        text = (APP / f"integration_test/{name}.dart").read_text(encoding="utf-8")
        assert (
            "Future<void> main(List<String> words) async {\n  startWords = words;"
            in text
        )
        assert "        startWords: startWords,\n" in text


def test_FEAT236_XC9_TC38_the_word_is_the_id_that_android_gives():
    assert part(MAIN, "void main(List<String> ").startswith("startWords) {")
    assert "startWords: startWords," in MAIN
    start = KOTLIN.partition("private fun keepOneEngine() {")[2].partition("\n    }")[0]
    assert re.search(
        r"executeDartEntrypoint\([^\n]*createDefault\(\), listOf\(packageName\)\)",
        start,
    )
    assert TEST_ID not in KOTLIN


def test_FEAT236_XC9_TC55_no_code_gives_the_app_another_name():
    """MainActivity asks Android for the id. Code that answers in Android's place would open the real app."""
    code = [
        one
        for end in ("kt", "java")
        for one in sorted((APP / "android/app/src").rglob(f"*.{end}"))
    ]
    lines = [
        line.strip()
        for one in code
        for line in one.read_text(encoding="utf-8").splitlines()
        if "ackageName" in line
    ]
    assert lines == [
        'val isTestApp = packageName.endsWith(".test")',
        "engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault(), listOf(packageName))",
        'val address = FileProvider.getUriForFile(this, "$packageName.share", file)',
        "val app = packageManager.getPackageInfo(packageName, 0)",
        ".getHistoricalProcessExitReasons(packageName, 0, 1).firstOrNull() ?: return null",
    ]
    # SEC-12: the first line only decides about the picture in the list of open apps, never about the lock.
    assert KOTLIN.count("isTestApp") == 2
    assert "else if (!isTestApp) window.setFlags(secure, secure)" in KOTLIN


def test_FEAT236_XC9_TC38_the_lock_itself_asks_nothing_about_the_phone_or_the_build():
    """"_locked = !File('/system/app').existsSync()" and a look into the stack trace opened only the finished real app on a
    phone. So the lock may use only these names and files; a new one is read by a person first."""
    text = (APP / "lib/core/widgets/app_lock.dart").read_text(encoding="utf-8")
    assert re.findall(r"^(?:import|export|part) .*", text, re.MULTILINE) == [
        "import 'dart:async';",
        "import 'package:flutter/material.dart';",
        "import 'package:flutter/services.dart';",
        "import 'package:app/core/theme/app_theme.dart';",
        "import 'package:app/core/widgets/start_page.dart';",
        "import 'package:app/l10n/app_localizations.dart';",
    ]
    lock = text.partition("class AppLock ")[2].partition("class LockPage ")[0]
    lock = re.sub(r"^\s*//.*$| // .*$", "", lock, flags=re.MULTILINE)
    assert names_in(lock) == set(
        """
        AppColor AppLifecycleState AppLocalizations AppLock BuildContext ColoredBox Duration Exception ExcludeFocus
        Function Future LockPage Object Offstage Stack StackFit State StatefulWidget String SystemNavigator TickerMode
        Unlock Widget WidgetsBinding WidgetsBindingObserver _ _AppLockState _ask _asking _calm _leave _left _locked
        _look _looking _missed _open _phoneSaysYes _prove _question addObserver addPostFrameCallback async await bool
        build canvas child children class color const context createState detached didChangeAppLifecycleState
        didPopRoute didUpdateWidget dispose enabled excluding expand extends false final findAncestorStateOfType fit
        hidden if initState instance int key lockMessage look mayOpen mounted nothingPrivate of offstage old on
        onUnlock open override pop prove question reason removeObserver required resumed return seconds setState state
        static super tapped this timeout true try unawaited unlock var void wait widget with yes
        """.split()
    )
    # The owner's setting comes from outside the lock: only from the store that asks the engine (FEAT-157).
    assert part(MAIN, "Future<bool> _mayOpen() =>").strip() == "ref.read(appLockRepositoryProvider).mayOpen()"
    assert MAIN.count("_mayOpen") == 2, "made once, used once"


def test_FEAT236_XC9_TC55_nobody_answers_in_the_place_of_android():
    """The question for PIN and finger goes to Android over such a line. Our own code may hold only the one of dkbt/phone."""
    code = [
        one
        for end in ("kt", "java")
        for one in sorted((APP / "android/app/src").rglob(f"*.{end}"))
        if one.name != "GeneratedPluginRegistrant.java"
    ]
    found = [line for one in code for line in lines_with(r"(?i)messenger|messagehandler|channel\(|plugin|setproperty", one.read_text(encoding="utf-8"))]
    assert found == [
        "import io.flutter.plugin.common.MethodChannel",
        'MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "dkbt/phone").setMethodCallHandler { call, result ->'
    ]


def test_FEAT236_XC10_TC49_no_other_line_of_gradle_changes_an_id():
    files = [one for end in ("kts", "gradle", "properties") for one in sorted((APP / "android").rglob(f"*.{end}"))]
    found = [line for one in files for line in lines_with("(?i)applicationId|androidComponents|setProperty", one.read_text(encoding="utf-8"))]
    assert found == [
        'applicationId = "com.dkbondtracker.app"',
        'applicationIdSuffix = ".test"',
        'applicationIdSuffix = ".dev"',
    ]


def test_FEAT236_XC9_TC38_a_name_inside_a_text_is_seen():
    assert names_in("""a('b ${File('/x').existsSync()} $c');""") >= {"a", "File", "existsSync", "c"}


def flavours():
    """Every app of the Android build, each with its settings."""
    block = GRADLE.partition("\n    productFlavors {\n")[2].partition("\n    }\n")[0]
    found = re.findall(r'create\("(\w+)"\) \{\n(.*?)\n        \}', block, re.DOTALL)
    return {
        name: [line.strip() for line in lines.splitlines()] for name, lines in found
    }


def test_FEAT236_XC10_TC49_three_apps_and_no_kind_of_build_changes_one():
    label = 'manifestPlaceholders["appLabel"] = '
    assert flavours() == {
        "real": ['dimension = "app"', f'{label}"DK Bond Alert"'],
        "trial": [
            'dimension = "app"',
            'applicationIdSuffix = ".test"',
            'versionNameSuffix = "-test"',
            f'{label}"TEST Bond Alert"',
        ],
        "dev": [
            'dimension = "app"',
            'applicationIdSuffix = ".dev"',
            'versionNameSuffix = "-dev"',
            f'{label}"DEV Bond Alert"',
        ],
    }
    kinds = GRADLE.partition("\n    buildTypes {\n")[2].partition("\n    }\n")[0]
    assert (
        "applicationId" not in kinds
        and "appLabel" not in kinds
        and "versionName" not in kinds
    )
    assert "gradleProperty" not in GRADLE, "no switch from outside"
    for name, mark in (("trial", "test"), ("dev", "dev")):
        icon = (
            APP / f"android/app/src/{name}/res/mipmap-anydpi-v26/ic_launcher.xml"
        ).read_text(encoding="utf-8")
        assert (
            f'"@drawable/ic_launcher_mark_{mark}"' in icon
            and '"@drawable/ic_launcher_foreground"' in icon
        )
        assert (
            APP / f"android/app/src/{name}/res/drawable/ic_launcher_mark_{mark}.xml"
        ).is_file()
    assert not [
        one
        for one in (APP / "android/app/src/main").rglob("*")
        if "ic_launcher_mark" in one.name
    ]


def test_FEAT236_XC10_TC49_the_packages_of_the_test_app_are_locked_like_those_of_the_real_app():
    names = {f"{name}ReleaseRuntimeClasspath" for name in ("real", "trial")}
    assert set(re.findall(r'it\.name == "(\w+)"', GRADLE)) == names
    locked = (APP / "android/app/gradle.lockfile").read_text(encoding="utf-8")
    rows = [
        line
        for line in locked.splitlines()
        if line and not line.startswith(("#", "empty="))
    ]
    assert len(rows) > 50 and {line.partition("=")[2] for line in rows} == {
        ",".join(sorted(names))
    }


def test_FEAT236_XC10_TC50_every_build_and_switch_stands_in_the_coding_standards():
    """Kit 05 Coding Review 7.7: an unlisted flavour or flag blocks the merge."""
    listed = json.loads(
        (ROOT / "docs/coding-standards.json").read_text(encoding="utf-8")
    )
    apps, switches = listed["build_variants"], listed["switches"]
    assert listed["build_variant_count"] == len(apps) and listed["switch_count"] == len(
        switches
    )
    assert {one["flavour"] for one in apps} == set(flavours())
    modes = re.search(r'\[\[ "\$MODE" =~ \^\(([\w|]+)\)\$ \]\]', BUILD)[1].split("|")
    assert {one["made_with"] for one in apps} == {
        f"config/scripts/build_android.sh {one}" for one in modes
    }
    gradle = "".join(
        one.read_text(encoding="utf-8")
        for one in (APP / "android").glob("**/*.gradle.kts")
    )
    dart = "".join(
        one.read_text(encoding="utf-8")
        for folder in ("lib", "integration_test", "test")
        for one in (APP / folder).rglob("*.dart")
    )
    found = set(re.findall(r"fromEnvironment\(\s*'(\w+)'", dart))
    found |= set(
        re.findall(
            r'(?:getenv|gradleProperty|environmentVariable)\("([\w.]+)"\)', gradle
        )
    )
    found |= set(re.findall(r"\$\{(DKBT_\w+)", BUILD))
    assert found == {one["name"] for one in switches}


def test_FEAT236_XC10_TC51_no_script_edits_the_code_before_a_build():
    """TEST app 5210 was the real app with one line of build.gradle.kts changed by a script (kit 04 Env Setup 2.4). The build
    itself is looked at in test_build_android_script.py; here every other script and workflow."""
    writes = re.compile(
        r"\bsed\b[^|\n]*\s-i|\bperl\b[^|\n]*\s-\w*i|\bpatch\b\s|git apply|(?:>|\btee\b)\s*\S*(?:android/|build\.gradle|apps/frontend/lib)"
    )
    files = [
        *(ROOT / "config/scripts").glob("*.sh"),
        *(ROOT / ".github/workflows").glob("*.yml"),
        ROOT / "Makefile",
    ]
    found = [
        f"{one.name}: {line.strip()}"
        for one in files
        for line in one.read_text(encoding="utf-8").splitlines()
        if writes.search(line.split(" #")[0])
    ]
    emulator = "emulator.sh: sed -i '/^disk.dataPartition.size/d' \"$ANDROID_AVD_HOME/journeys.avd/config.ini\""
    assert found == [emulator], (
        "only the settings of the emulator itself, no code of the app"
    )


def test_FEAT236_XC9_TC39_the_phone_test_shows_both():
    """On GitHub's test phone: the TEST app first of all, and again with a PIN; then the same app with the real id."""
    emulator = JOURNEYS[JOURNEYS.index("then on_emulator; ") :]
    assert emulator.index("start 11; finish 11 passed") < emulator.index("start 1;")
    finger = JOURNEYS.partition("\nfinger_test() {")[2].partition("\n}\n")[0]
    steps = [
        "enroll",
        "start 11; finish 11 passed",
        "only_an_emulator",
        "APP=com.dkbondtracker.app\n",
        "start 7",
        "finish 7 passed",
    ]
    places = [finger.index(one) for one in steps]
    assert places == sorted(places)
