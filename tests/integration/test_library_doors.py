"""Every outside library stands behind one own file, and settings come from a file (line 11 of the audit list)."""

import ast
import importlib.util
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/stack"))
import check_library_changes as changes
import part_lists as parts


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"config/scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


doors, settings = load("check_wrappers"), load("gen_app_settings")
PAGE, SERVICE = "apps/frontend/lib/page.dart", "apps/backend/src/service.py"
APP_TEST, ENGINE_TEST = "apps/frontend/integration_test/a_test.dart", "apps/backend/tests/test_a.py"


@pytest.fixture
def project(tmp_path):
    given = {
        "app": {
            "own": ["app", "flutter"],
            "tools": ["flutter_test"],
            "doors": {"http": "apps/frontend/lib/web.dart"},
            "test_doors": {"http": "apps/frontend/test/double.dart"},
        },
        "engine": {
            "own": ["backend"],
            "tools": ["pytest"],
            "doors": {"flask": "apps/backend/src/web.py"},
            "test_doors": {},
        },
    }
    for name, text in {
        doors.DOORS: json.dumps(given),
        "apps/frontend/lib/web.dart": "export 'package:http/http.dart' show Client;\n",
        PAGE: "import 'package:app/web.dart';\nimport 'package:flutter/material.dart';\n",
        "apps/backend/src/web.py": "from flask import Flask\n",
        "apps/frontend/test/double.dart": "export 'package:http/testing.dart' show MockClient;\n",
        APP_TEST: "import 'package:app/web.dart';\nimport 'package:flutter_test/flutter_test.dart';\n",
        "apps/backend/tests/helper.py": "",
        ENGINE_TEST: "import helper\nimport pytest\nfrom backend.src.web import Flask\n",
        SERVICE: "import json\n\nfrom backend.src.web import Flask\n",
    }.items():
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
    return tmp_path


def test_the_project_passes():
    assert doors.main() == 0
    assert settings.main(True) == 0


def test_a_clean_project_passes(project):
    assert doors.problems(project) == []


@pytest.mark.parametrize(
    ("file", "line", "told"),
    [
        (PAGE, "import 'package:http/http.dart' as http;", "only apps/frontend/lib/web.dart imports http"),
        (PAGE, "import 'package:dio/dio.dart';", "dio has no door"),
        (SERVICE, "def f():\n    import flask", "only apps/backend/src/web.py imports flask"),
        (SERVICE, "from requests.auth import x", "requests has no door"),
        (APP_TEST, "import 'package:http/http.dart' as http;", "only apps/frontend/test/double.dart imports http"),
        (APP_TEST, "import 'package:flutter_riverpod/flutter_riverpod.dart';", "flutter_riverpod has no door"),
        (ENGINE_TEST, "from flask import request", "flask has no door"),
        (PAGE, "import 'package:flutter_test/flutter_test.dart';", "flutter_test has no door"),
        (PAGE, 'import "package:http/http.dart" as http;', "only apps/frontend/lib/web.dart imports http"),
        (PAGE, "import 'x.dart' if (dart.library.io) 'package:http/io_client.dart';", "imports http"),
        (PAGE, "import 'x.dart'\n    if (dart.library.io)\n        \"package:http/io_client.dart\";", "imports http"),
        (PAGE, "import 'x.dart'; import 'package:http/http.dart';", "imports http"),
        (PAGE, "import /* a */ 'package:http/http.dart'; // b", "imports http"),
        (PAGE, "import 'package:' 'http/http.dart';", "imports http"),
        ("apps/frontend/lib/l10n/app_localizations_help.dart", "import 'package:http/http.dart';", "imports http"),
        (SERVICE, "import importlib\nimportlib.import_module('flask')", "only apps/backend/src/web.py imports flask"),
        (SERVICE, "def f():\n    return __import__('requests')", "requests has no door"),
        (SERVICE, "import importlib\nimportlib.import_module('fla' + 'sk')", "loads code by a name"),
        (SERVICE, "from importlib import import_module as x\nx('flask')", "loads code by a name"),
        (SERVICE, "exec('import flask')", "loads code by a name"),
        (ENGINE_TEST, "__import__('flask')", "flask has no door"),
    ],
)
def test_a_library_beside_its_door_is_named(project, file, line, told):
    (project / file).parent.mkdir(exist_ok=True)
    (project / file).write_text(line + "\n", encoding="utf-8")
    assert any(one.startswith(file) and told in one for one in doors.problems(project))


def test_a_door_without_its_library_is_named(project):
    (project / "apps/frontend/lib/web.dart").write_text("\n", encoding="utf-8")
    assert doors.problems(project) == ["apps/frontend/lib/web.dart: the door of http does not import it"]


def test_no_address_and_no_version_stands_in_the_code():
    network = ROOT / "apps/frontend/lib/core/network"
    for file in network.glob("*.dart"):
        text = re.sub(r"///.*", "", file.read_text(encoding="utf-8"))
        assert not re.search(r"127\.0\.0\.1|localhost|https?://\w|\b5000\b", text), file.name


NUMBER = re.compile(r'\bversion "|(?:Sdk|ndkVersion|jvmTarget|Compatibility) = .*\d')


BUILD_FILES = ("settings.gradle.kts", "build.gradle.kts", "app/build.gradle.kts")


def of_libraries(book):
    """The versions that a library of the catalog names by version.ref; Gradle itself stops when one is missing."""
    refs = (one.get("version") for one in book.get("libraries", {}).values() if isinstance(one, dict))
    return {ref["ref"] for ref in refs if isinstance(ref, dict) and "ref" in ref}


def unread(book, texts):
    """The versions of the catalog that nothing reads, and the read ones that it does not hold."""
    used = {a or b for a, b in re.findall(r'libs\.versions\.(\w+)\.get|version\("(\w+)"\)', "".join(texts))}
    return (used | of_libraries(book)) ^ set(book["versions"])


def test_every_version_of_the_android_build_stands_in_the_catalog():
    android = ROOT / "apps/frontend/android"
    book = tomllib.loads((android / "gradle/libs.versions.toml").read_text(encoding="utf-8"))
    assert {one["id"] for one in book["plugins"].values()} == {
        "com.android.application",
        "org.jetbrains.kotlin.android",
    }
    named = [
        line.strip()
        for file in BUILD_FILES
        for line in (android / file).read_text(encoding="utf-8").splitlines()
        if NUMBER.search(line)
    ]
    assert named == [
        'id("dev.flutter.flutter-plugin-loader") version "1.0.0"'
    ]  # a part of Flutter, in Flutter's own folder
    texts = [(android / file).read_text(encoding="utf-8") for file in BUILD_FILES]
    assert unread(book, texts) == set()
    assert [name for text in texts for name in parts.beside_the_catalog(text)] == []


def test_a_missing_or_wrong_version_stops_the_build():
    """Every version is read by one function of the settings file, which stops with the name of the entry."""
    text = (ROOT / "apps/frontend/android/settings.gradle.kts").read_text(encoding="utf-8")
    catalog = (ROOT / "apps/frontend/android/gradle/libs.versions.toml").read_text(encoding="utf-8")
    rule = (
        re.search(r'requireNotNull\(Regex\("(.+)"\)\.find\(catalog\)\)', text)[1]
        .replace('\\"', '"')
        .replace("\\\\", "\\")
    )
    asked = set(re.findall(r'version version\("(\w+)"\)', text)) | set(
        re.findall(r'"(\w+)"', re.search(r"listOf\((.+?)\)\.forEach", text)[1])
    )
    book = tomllib.loads(catalog)
    assert asked == set(book["versions"]) - of_libraries(book)
    assert "has no true version for $name" in text
    for name in asked:
        line = rule.replace("$name", name)
        assert re.search(line, catalog), name
        for wrong in ("", f'{name} = ""', f'{name} = "new"', f"{name} = 9"):
            assert not re.search(line, re.sub(rf"(?m)^{name} = .*$", wrong, catalog)), wrong


def test_a_new_library_goes_through_the_catalog():
    """The right way passes: the version in the catalog, the library beside it, and libs.gson in the build file."""
    android = ROOT / "apps/frontend/android"
    catalog = (android / "gradle/libs.versions.toml").read_text(encoding="utf-8")
    texts = [(android / file).read_text(encoding="utf-8") for file in BUILD_FILES]
    added = catalog.replace(
        "[plugins]", '[libraries]\ngson = { module = "g.c:gson", version.ref = "gson" }\n\n[plugins]'
    )
    added = added.replace("[versions]\n", '[versions]\ngson = "2.13.1"\n')
    book = tomllib.loads(added)
    texts[-1] += "\ndependencies {\n    implementation(libs.gson)\n}\n"
    assert unread(book, texts) == set()
    assert of_libraries(book) == {"gson"}
    assert parts.beside_the_catalog(texts[-1]) == []
    del book["libraries"]
    assert unread(book, texts) == {"gson"}  # a version that nothing uses


@pytest.mark.parametrize(
    "line",
    [
        'implementation("g.c:gson:2.13.1")',
        "api 'g.c:gson:2.13.1'",
        'implementation(platform("g.c:gson:2.13.1"))',
        'implementation("g.c:gson:$gson")',
        'implementation("g.c:gson:${gson}")',
        'implementation(group = "g.c", name = "gson", version = "2.13.1")',
        'implementation(group = "g.c", name = "gson", version = gson)',
        "compile group: 'g.c', name: 'gson', version: '2.13.1'",
        'classpath("g.c:gson:2.13.1")',
        'id("g.c:gson") version "2.13.1"',
        'id("g.c:gson") version gson apply false',
        'implementation("g.c:gson:" + gson)',
        'implementation("g.c", "gson", "2.13.1")',
        'debugImplementation("g.c", "gson", gson)',
        'id("g.c:gson").version("2.13.1")',
        'id("g.c:gson").version(gson)',
        'implementation("g.c:gson") { version { require("2.1") } }',
        'implementation("g.c:gson") { version { strictly("2.1") } }',
        'implementation("g.c:gson") {\n    version {\n        strictly("2.1")\n    }\n}',
    ],
)
def test_a_library_with_its_own_version_is_refused(line):
    path = "apps/frontend/android/app/build.gradle.kts"
    found = changes.catalog_gaps(lambda _: line, [path, "legacy/build.gradle"])
    assert found == [
        f"{path}: g.c:gson does not come through the catalog; write it into gradle/libs.versions.toml and name it by libs"
    ]


@pytest.mark.parametrize(
    "line",
    [
        "implementation(libs.gson)",
        'implementation("g.c:gson")',
        'id("g.c") version version("agp")',
        'id("g.c") version libs.versions.agp.get()',
        'id("g.c") apply false',
        'id("g.c").version(libs.versions.agp.get())',
        'implementation("g.c", "gson")',
        'buildConfigField("String", "NAME", "1")',
        'implementation("g.c:gson:${libs.versions.gson.get()}")',
    ],
)
def test_a_version_of_the_catalog_is_no_own_version(line):
    assert parts.beside_the_catalog(line) == []


@pytest.mark.parametrize(
    ("path", "line", "refused"),
    [
        ("app/build.gradle.kts", 'implementation(files("libs/x.jar"))', "libs/x.jar"),
        ("app/build.gradle.kts", 'implementation(fileTree("libs"))', "libs"),
        ("app/build.gradle", "implementation fileTree(dir: 'libs', include: ['*.aar'])", "libs"),
        ("buildSrc/src/main/kotlin/Parts.kt", 'const val GSON = "g.c:gson:2.13.1"', "g.c:gson"),
        ("app/src/main/kotlin/MainActivity.kt", 'val time = "10:20:30"', None),
    ],
)
def test_a_library_beside_the_build_file_is_refused(path, line, refused):
    found = changes.catalog_gaps(lambda _: line, [f"apps/frontend/android/{path}"])
    assert any(f": {refused} does not come" in one for one in found) if refused else found == []


@pytest.mark.parametrize(
    ("line", "version"),
    [
        ('implementation(kotlin("stdlib", "2.4.0"))', "2.4.0"),
        ('implementation(kotlin("stdlib", version = "2.4.0"))', "2.4.0"),
        ('implementation(kotlin("stdlib", kotlinVersion))', "kotlinVersion"),
        ('kotlin("stdlib") version "2.4.0"', "2.4.0"),
    ],
)
def test_a_part_of_kotlin_with_its_own_version_is_seen(line, version):
    assert parts.gradle(line)["gradle", "org.jetbrains.kotlin.stdlib"] == version
    assert parts.beside_the_catalog(line) == ["org.jetbrains.kotlin.stdlib"]


def test_a_version_in_a_build_file_is_seen():
    for line in (
        'id("com.android.application") version "9.1.0"',
        "minSdk = 28",
        'ndkVersion = "28.2.1"',
        "targetCompatibility = JavaVersion.VERSION_17",
    ):
        assert NUMBER.search(line), line


def test_the_times_of_the_settings_file_reach_the_app():
    given = json.loads(settings.SETTINGS.read_text(encoding="utf-8"))
    given["wait_ms"]["read"] = 700
    given["engine"]["start_limit_ms"] = 9000
    text = settings.body(given)
    assert "waitRead = Duration(milliseconds: 700);" in text
    assert "startLimit = Duration(seconds: 9);" in text


def test_no_page_and_no_test_uses_a_name_of_the_state_library():
    """The door gives names of our own, so another library changes the door alone."""
    names = r"\b(Consumer(Widget|StatefulWidget|State)|WidgetRef|Provider(Scope|Container)?|(Async)?Notifier(Provider)?"
    names += r"|FutureProvider|AsyncData|AsyncError)\b"
    door = ROOT / "apps/frontend/lib/core/utils/state.dart"
    for folder in ("lib", "test", "integration_test"):
        for file in (ROOT / "apps/frontend" / folder).rglob("*.dart"):
            found = None if file == door else re.search(names, file.read_text(encoding="utf-8"))
            assert not found, f"{file.name}: {found}"


def test_only_the_files_that_flutter_writes_are_not_read(project):
    words = project / "apps/frontend/lib/l10n"
    words.mkdir()
    (words / "app_en.arb").write_text("{}", encoding="utf-8")
    for name in ("app_localizations.dart", "app_localizations_en.dart"):
        (words / name).write_text("import 'package:intl/intl.dart' as intl;\n", encoding="utf-8")
    assert doors.problems(project) == []


def test_a_file_that_loads_no_code_by_a_name_any_more_leaves_the_list(project):
    file = project / doors.DOORS
    given = json.loads(file.read_text(encoding="utf-8"))
    given["engine"]["loads_by_name"] = {SERVICE: "an example"}
    file.write_text(json.dumps(given), encoding="utf-8")
    assert doors.problems(project) == [f"{SERVICE}: it loads no code by a name any more"]


OPTION_FILES = (
    "app.py",
    "shared/web*.py",
    "shared/http/__init__.py",
    "features/sync/gateways/*.py",
    "features/sync/gateways/nse/*.py",
)
OPTIONS = {
    "timeout",
    "trust_env",
    "follow_redirects",
    "threads",
    "ident",
    "connect",
    "read",
    "http2",
    "max_redirects",
    "verify",
}


def options_in_the_code(text):
    """Numbers with a name of their own, and options of a library that are given as a plain value."""
    for node in ast.walk(tree := ast.parse(text)):
        if isinstance(node, ast.Call):
            yield from (
                one.arg
                for one in node.keywords
                if one.arg in OPTIONS and isinstance(one.value, ast.Constant) and one.value.value is not None
            )
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value:
            value = node.value.left if isinstance(node.value, ast.BinOp) else node.value
            if isinstance(value, ast.Constant) and type(value.value) in (int, float):
                yield ast.unparse(node)


def test_no_option_of_a_library_stands_in_the_engine():
    source = ROOT / "apps/backend/src"
    files = [file for pattern in OPTION_FILES for file in source.glob(pattern)]
    assert len(files) > 12
    assert {
        file.name: found for file in files if (found := list(options_in_the_code(file.read_text(encoding="utf-8"))))
    } == {}


@pytest.mark.parametrize("line", ["ATTEMPTS = 3", "LONG: int = 64 * 1024", "Client(trust_env=False)", "f(timeout=5)"])
def test_an_option_in_the_code_is_found(line):
    assert list(options_in_the_code(line))


def test_no_option_of_a_library_stands_in_the_app():
    given = json.loads((ROOT / doors.DOORS).read_text(encoding="utf-8"))
    names = r"\b(resetOnError|sensitiveTransaction|biometricOnly|persistAcrossBackgrounding|encryptedSharedPreferences)"
    names += r": *(true|false)|Duration\(\w+: \d"
    for door in given["app"]["doors"].values():
        assert not (found := re.search(names, (ROOT / door).read_text(encoding="utf-8"))), f"{door}: {found}"


def test_no_name_of_the_web_library_stands_outside_its_door():
    """Another library has other names for its errors: a name kept as a text would change the caller too."""
    names = re.compile(
        r"""["'](ReadError|WriteError|RemoteProtocolError|ConnectError|ReadTimeout|ConnectTimeout|PoolTimeout)["']"""
    )
    for file in (ROOT / "apps/backend/src").rglob("*.py"):
        if file.name != "web_client.py":
            assert not names.search(file.read_text(encoding="utf-8")), file.name
