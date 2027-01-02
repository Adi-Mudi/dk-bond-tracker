"""The lists of error codes and page calls, and the rule that certificates are always checked: each with a planted mistake."""

import importlib.util
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_contract_lists", ROOT / "config/scripts/check_contract_lists.py")
lists = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lists)

READS = {"getGoals", "getAlerts", "getBonds", "getSyncState"}


def screen(on_open, on_tap=(), code=("goals",)):
    return [{"screen": "Goals", "pages": ["Goals"], "code": list(code), "on_open": on_open, "on_tap": list(on_tap)}]


def test_the_real_lists_are_true():
    assert lists.problems(ROOT) == []


def test_every_error_code_has_one_row():
    good = {"enum": ["a", "b"], "x-catalog": [{"code": "a"}, {"code": "b"}]}
    assert '"code": "b"' in lists.errors_text({"$defs": {"ErrorCode": good}})
    for rows in ([{"code": "a"}], [{"code": "a"}, {"code": "b"}, {"code": "b"}]):
        with pytest.raises(SystemExit, match="different codes"):
            lists.errors_text({"$defs": {"ErrorCode": good | {"x-catalog": rows}}})


def test_a_page_with_too_many_calls():
    assert lists.screen_gaps(screen([["getGoals", "getSyncState"], ["getAlerts"], ["getBonds"]]), {"Goals"}, READS) == []
    assert "4 calls one after the other" in lists.screen_gaps(screen([["getGoals"]] * 4), {"Goals"}, READS)[0]


def test_a_missing_page_and_an_unknown_operation():
    assert "page Alerts" in lists.screen_gaps(screen([["getGoals"]]), {"Goals", "Alerts"}, READS)[0]
    assert "getNothing is no read operation" in lists.screen_gaps(screen([], ["getNothing"]), {"Goals"}, READS)[0]


def test_a_call_in_the_code_that_the_list_does_not_name():
    code = {"goals": "await _api.getGoals(); await _api\n    .getAlerts();"}
    assert lists.code_gaps(screen([["getGoals"]], ["getAlerts"]), code) == []
    assert "goals calls getAlerts" in lists.code_gaps(screen([["getGoals"]]), code)[0]


SPEC_LINE = "**Contract:** `linkGoal` PATCH /bonds/{bondId}/goal, request: bondId (path, required); body {goalId*, note} → 200, 404 (* = required)"
LINK = {
    "linkGoal": {
        "address": "PATCH /bonds/{bondId}/goal",
        "inputs": {"bondId": True},
        "fields": {"goalId": True, "note": False},
        "answers": {"200", "404"},
    }
}


@pytest.mark.parametrize(
    "old, new, told",
    [
        ("", "", None),
        ("`linkGoal`", "`tieGoal`", "no operation tieGoal"),
        ("PATCH", "POST", "address"),
        ("/goal,", "/goals,", "address"),
        ("(path, required)", "(path)", "inputs"),
        ("goalId*", "goalId", "fields"),
        (", note", ", remark", "fields"),
        (", 404", "", "answers"),
    ],
)
def test_a_spec_that_says_something_else_than_the_contract(old, new, told):
    found = lists.spec_gaps({"spec.json": SPEC_LINE.replace(old, new)}, LINK)
    assert (found == []) if told is None else (len(found) == 1 and told in found[0])


@pytest.mark.parametrize(("inputs", "gaps"), [({}, 0), ({"If-Match": False}, 1)])
def test_a_spec_says_that_an_operation_takes_nothing(inputs, gaps):
    """gen_feature_spec.py writes these words for an operation without inputs (getPrefs, FEAT-157)."""
    line = "**Contract:** `getPrefs` GET /prefs, request: no parameters, no body → 200"
    real = {"getPrefs": {"address": "GET /prefs", "inputs": inputs, "fields": {}, "answers": {"200"}}}
    assert len(lists.spec_gaps({"spec.json": line}, real)) == gaps


def test_the_operations_are_read_with_every_reference():
    goal = lists.operations(ROOT)["updateGoal"]
    assert goal["address"] == "PATCH /goals/{goalId}"
    assert goal["inputs"]["goalId"] and goal["inputs"]["Idempotency-Key"]
    assert "name" in goal["fields"] and "412" in goal["answers"]


def test_a_record_with_an_operation_that_is_gone():
    rows = [("one row", "contract: createGoal, tieGoal; tables goal:C")]
    assert ["tieGoal" in one for one in lists.gone(rows, "operationId: createGoal")] == [True]


def test_a_second_copy_of_a_contract_file(tmp_path):
    for name, text in {
        "contracts/goal.json": '{"goal": 1}',
        "docs/goal.json": '{"goal": 1}',
        "docs/api.yaml": "openapi: 3.1.0",
        "legacy/goal.json": '{"goal": 1}',
        "docs/other.json": '{"goal": 2}',
    }.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    files = [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.*")]
    assert sorted(one.split()[0] for one in lists.copies(files, tmp_path)) == ["docs/api.yaml", "docs/goal.json"]


def test_the_engine_opens_to_no_website():
    assert lists.cors_gaps({"a.py": 'r.headers["Access-Control-Allow-Origin"] = "*"'}) == ["a.py sends an Access-Control header"]


def import_check(folder, path, text):
    (folder / "lib").mkdir()
    (folder / "lib/main.dart").write_text("void main() {}\n", encoding="utf-8")
    file = folder / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    script = str(ROOT / "config/scripts/check_flutter_imports.sh")
    return subprocess.run(["/bin/bash", script, str(folder / "lib")], capture_output=True, text=True, check=False)


@pytest.mark.parametrize(
    "path, text",
    [
        ("lib/core/network/x.dart", "client.badCertificateCallback = (a, b, c) => true;"),
        ("lib/core/network/x.dart", "HttpOverrides.global = Mine();"),
        ("lib/core/network/x.dart", "SecurityContext(withTrustedRoots: false).setTrustedCertificatesBytes(own);"),
        ("lib/core/network/web_client.dart", "client.badCertificateCallback = (a, b, c) => true;"),
        ("lib/core/network/web_client.dart", "context.setTrustedCertificates(path);"),
        ("android/app/src/main/kotlin/X.kt", "object : X509TrustManager {}"),
        ("android/app/src/main/res/xml/n.xml", '<certificates src="user"/>'),
        ("android/app/src/main/AndroidManifest.xml", '<application android:usesCleartextTraffic="true"/>'),
    ],
)
def test_code_that_trusts_a_wrong_certificate(tmp_path, path, text):
    done = import_check(tmp_path, path, text)
    assert done.returncode == 1
    assert "certificates are always checked" in done.stdout


def test_only_the_certificate_of_the_engine_may_be_trusted(tmp_path):
    """ADR-0068: one file of the app trusts one certificate, the one that the phone made for the engine at this start."""
    ours = "SecurityContext(withTrustedRoots: false)..setTrustedCertificatesBytes(certificate);"
    done = import_check(tmp_path, "lib/core/network/web_client.dart", ours)
    assert done.returncode == 0, done.stdout


PROCESS_NAMES = {
    "ANDROID_NATIVE_LIBRARY_DIR",
    "ANDROID_APK_NATIVE_PREFIX",
    "MAIN_ACTIVITY_HOST_CLASS_NAME",
    "MAIN_ACTIVITY_CLASS_NAME",
    "PYTHONDONTWRITEBYTECODE",
    "PYTHONNOUSERSITE",
    "PYTHONUNBUFFERED",
    "LC_CTYPE",
    "PYTHONHOME",
    "PYTHONPATH",
    "DKBT_DATA_DIR",
    "DKBT_BUILD",
    "DKBT_SECRETS_PORT",
    "DKBT_BOOT_COUNT",
}


def names_too_many(kotlin):
    """The names in capitals that the start of the app gives to its process and that design/security/roles.json does not allow."""
    start = kotlin.partition("private fun nameThisProcess() {")[2].partition("\n    }")[0]
    return sorted(set(re.findall(r'"([A-Z][A-Z_]+)"', start)) - PROCESS_NAMES)


def test_the_app_gives_its_process_no_key_and_no_name_too_many():
    kotlin = (ROOT / "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
    assert kotlin.count("Os.setenv(") == 1
    assert names_too_many(kotlin) == []
    planted = kotlin.replace('"DKBT_BUILD",', '"DKBT_BUILD", "DKBT_NONCE",')
    assert planted != kotlin and names_too_many(planted) == ["DKBT_NONCE"]


def is_free(kotlin, app_id):
    """True when no flag hides the pictures of this app on Android 9 to 12 (SEC-12)."""
    assert re.search(r"\n +else if \(!isTestApp\) window\.setFlags\(secure, secure\)\n", kotlin)
    return app_id.endswith(re.search(r'val isTestApp = packageName\.endsWith\("([^"]+)"\)\n', kotlin)[1])


def test_only_the_test_app_may_show_its_picture_in_the_list_of_open_apps():
    app = ROOT / "apps/frontend/android/app"
    kotlin = (app / "src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
    gradle = (app / "build.gradle.kts").read_text(encoding="utf-8")
    real = re.search(r'applicationId = "([^"]+)"', gradle)[1]
    test = real + re.search(r'applicationIdSuffix = "([^"]+)"', gradle)[1]
    assert [is_free(kotlin, one) for one in (real, test, "org.unknown", "")] == [False, True, False, False]
    planted = kotlin.replace('endsWith(".test")', 'endsWith("app")')
    assert is_free(planted, real)


def open_parts(manifest):
    """The parts that another app may call (android:exported) and the permissions the app asks for (uses-permission)."""
    tree = ElementTree.fromstring(manifest)  # noqa: S314 - reads only the files of this project
    name, opened = ("{http://schemas.android.com/apk/res/android}" + one for one in ("name", "exported"))
    parts = [one for one in tree.iter() if one.get(opened) not in (None, "false") or one.find("intent-filter") is not None]
    return sorted(one.get(name) for one in parts), sorted(one.get(name) for one in tree.iter() if one.tag.startswith("uses-permission"))


def test_FEAT236_XC9_TC38_another_app_cannot_say_that_this_is_the_test_app():
    """MainActivity is exported, so every app may start it. Flutter reads the words of such a start only when the page has no
    engine of its own; then another app could say the id of the TEST app, which opens without the lock."""
    kotlin = (ROOT / "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
    assert "override fun getCachedEngineId() = ENGINE" in kotlin
    assert kotlin.count("executeDartEntrypoint(") == 1
    assert "getDartEntrypointArgs" not in kotlin


def test_the_app_opens_only_its_first_page_and_asks_for_three_permissions():
    """The look into the finished app compares the names of all parts, but not which of them are open to other apps."""
    manifest = (ROOT / "apps/frontend/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    asked = [f"android.permission.{one}" for one in ("ACCESS_NETWORK_STATE", "INTERNET", "USE_BIOMETRIC")]
    assert open_parts(manifest) == ([".MainActivity"], asked)
    planted = manifest.replace('android:exported="false"', 'android:exported="true"')
    assert open_parts(planted) == ([".MainActivity", ".ShareFiles"], asked)
    camera = '<uses-permission android:name="android.permission.CAMERA"/><application'
    assert "android.permission.CAMERA" in open_parts(manifest.replace("<application", camera, 1))[1]


@pytest.mark.parametrize("build", ["debug", "profile"])
def test_the_builds_for_tests_open_no_part_and_ask_for_no_other_permission(build):
    """The test app may show its picture (SEC-12), so nothing more of it stands open than of the real app."""
    manifest = (ROOT / f"apps/frontend/android/app/src/{build}/AndroidManifest.xml").read_text(encoding="utf-8")
    assert open_parts(manifest) == ([], ["android.permission.INTERNET"])
    camera = '<uses-permission android:name="android.permission.CAMERA"/></manifest>'
    assert "android.permission.CAMERA" in open_parts(manifest.replace("</manifest>", camera, 1))[1]


def reads_from_outside(kotlin):
    """Places where the first page takes something from the call that opened it."""
    return re.findall(r"(?<![\w.])(?:getIntent\b|intent\b|onNewIntent\b)", kotlin)


def test_FEAT118_XC9_TC54_the_open_first_page_takes_no_port_from_another_app():
    """MainActivity is android:exported, so every app may open it with words of its own. Were the port taken from there,
    another app could send ours to its own engine. Only the private file run/port tells it (ADR-0073)."""
    kotlin = (ROOT / "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt").read_text(encoding="utf-8")
    assert reads_from_outside(kotlin) == []
    assert "DKBT_PORT" not in kotlin
    planted = kotlin.replace('"LC_CTYPE" to "UTF-8",', '"LC_CTYPE" to intent.getStringExtra("port"),')
    assert planted != kotlin and reads_from_outside(planted) == ["intent"]
