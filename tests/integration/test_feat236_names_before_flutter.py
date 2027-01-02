"""Every name that the app or serious_python gives to the whole process stands there before Flutter starts its threads.

A name that is new makes the list of the process longer, and Android then moves the list. The drawing thread of Flutter
reads it at the same time and crashed once (Android 16). A name that is there already gets its new value without a move."""

import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "apps/frontend"
CODE = (APP / "android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
STARTS = [APP / "lib/core/network" / name for name in ("engine.dart", "python_engine.dart")]
# The version of serious_python_android whose AndroidPlugin.java and serious_python_android.dart were read for these names.
READ_IN = "6.1.4"
VALUES = {
    "ANDROID_NATIVE_LIBRARY_DIR": "applicationInfo.nativeLibraryDir",
    "ANDROID_APK_NATIVE_PREFIX": "nativePrefix()",
    "MAIN_ACTIVITY_HOST_CLASS_NAME": "PythonActivity::class.java.canonicalName",
    "MAIN_ACTIVITY_CLASS_NAME": "javaClass.canonicalName",
    "PYTHONDONTWRITEBYTECODE": '"1"',
    "PYTHONNOUSERSITE": '"1"',
    "PYTHONUNBUFFERED": '"1"',
    "LC_CTYPE": '"UTF-8"',
    "DKBT_BOOT_COUNT": "Settings.Global.getInt(contentResolver, Settings.Global.BOOT_COUNT, -1).toString()",
}
WITHOUT_VALUE = {"PYTHONHOME", "PYTHONPATH"}  # folders that only the start of Python knows


def body(name):
    return CODE.partition(f"private fun {name}() {{")[2].partition("\n    }")[0]


def names_of_our_start():
    return set(re.findall(r"^\s*'([A-Z_]+)': ", "\n".join(p.read_text(encoding="utf-8") for p in STARTS), re.M))


def given():
    return set(re.findall(r'"([A-Z][A-Z_]+)"', body("nameThisProcess").replace('"UTF-8"', "")))


def test_FEAT236_XC8_TC31_the_names_stand_there_before_flutter_starts():
    start = body("keepOneEngine")
    assert "nameThisProcess()" in start
    assert start.index("nameThisProcess()") < start.index("FlutterEngine(applicationContext)")


def test_FEAT236_XC8_TC32_each_name_has_the_value_of_the_part_we_use():
    for name, value in VALUES.items():
        assert f'"{name}" to {value},' in body("nameThisProcess")


def test_FEAT236_XC8_TC33_a_new_version_of_the_part_is_read_first():
    lock = (APP / "pubspec.lock").read_text(encoding="utf-8")
    part = lock.partition("\n  serious_python_android:\n")[2]
    assert re.search(r'version: "([^"]+)"', part)[1] == READ_IN, "read both files of the new version, then change READ_IN"


def test_FEAT236_XC8_TC34_no_name_comes_later_when_python_starts():
    assert {"DKBT_DATA_DIR", "DKBT_BUILD"} <= names_of_our_start()
    assert given() == set(VALUES) | WITHOUT_VALUE | names_of_our_start()
