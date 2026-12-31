"""The names that serious_python gives to the whole process stand there before Flutter starts its threads.

A name that is new makes the list of the process longer, and Android then moves the list. The drawing thread of Flutter
reads it at the same time and crashed once (Android 16). A name that is there with the same value is written in place."""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "apps/frontend"
CODE = (APP / "android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
READ_IN = "6.1.4"  # the version of serious_python_android whose AndroidPlugin.java was read for these names
NAMES = {
    '"ANDROID_NATIVE_LIBRARY_DIR"': "applicationInfo.nativeLibraryDir",
    '"ANDROID_APK_NATIVE_PREFIX"': "nativePrefix()",
    '"MAIN_ACTIVITY_HOST_CLASS_NAME"': "PythonActivity::class.java.canonicalName",
    '"MAIN_ACTIVITY_CLASS_NAME"': "javaClass.canonicalName",
}


def test_FEAT236_XC8_TC31_the_names_stand_there_before_flutter_starts():
    start = CODE.partition("private fun keepOneEngine() {")[2].partition("\n    }")[0]
    assert "nameThisProcess()" in start
    assert start.index("nameThisProcess()") < start.index("FlutterEngine(applicationContext)")


def test_FEAT236_XC8_TC32_each_name_has_the_value_of_the_part_we_use():
    given = CODE.partition("private fun nameThisProcess() {")[2].partition("\n    }")[0]
    for name, value in NAMES.items():
        assert f"{name} to {value}," in given


def test_FEAT236_XC8_TC33_a_new_version_of_the_part_is_read_first():
    lock = (APP / "pubspec.lock").read_text(encoding="utf-8")
    part = lock.partition("\n  serious_python_android:\n")[2]
    assert re.search(r'version: "([^"]+)"', part)[1] == READ_IN, "read AndroidPlugin.java of the new version, then change READ_IN"
