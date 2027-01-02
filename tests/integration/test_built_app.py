"""The look into the finished app: size, permissions, parts, shrunk code and debug symbols, each with a planted mistake."""

import importlib.util
import io
import struct
import zipfile
from pathlib import Path

import pytest

FILE = Path(__file__).resolve().parents[2] / "config/scripts/check_built_app.py"
SPEC = importlib.util.spec_from_file_location("check_built_app", FILE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

BUDGET = {"limit_bytes": 20_000}
REGISTER = {"app_permissions": [{"name": "net"}], "app_components": [{"kind": "activity", "name": "Main"}]}
GOOD = [("uses-permission", "net"), ("activity", "Main")]


def chunk(kind, head, body):
    return struct.pack("<HHI", kind, 8 + len(head), 8 + len(head) + len(body)) + head + body


def manifest(elements, wide=False):
    """A binary AndroidManifest.xml with these elements and their android:name."""
    words = ["name", *(w for pair in elements for w in pair)]
    places, data = [], b""
    for word in words:
        places.append(len(data))
        if wide:
            data += struct.pack("<H", len(word)) + word.encode("utf-16-le") + b"\0\0"
        else:
            data += bytes([len(word), len(word)]) + word.encode() + b"\0"
    data += b"\0" * (-len(data) % 4)
    start = 28 + 4 * len(words)
    pool = chunk(1, struct.pack("<5I", len(words), 0, 0 if wide else 0x100, start, 0), struct.pack(f"<{len(words)}I", *places) + data)
    ids = chunk(0x180, b"", struct.pack("<I", check.NAME))
    none = 0xFFFFFFFF
    body = b""
    for n in range(len(elements)):
        attribute = struct.pack("<3IHBBI", none, 0, 2 + 2 * n, 8, 0, 3, 2 + 2 * n)
        body += chunk(0x102, struct.pack("<2I", 1, none), struct.pack("<2I6H", none, 1 + 2 * n, 20, 20, 1, 0, 0, 0) + attribute)
    whole = pool + ids + body
    return struct.pack("<HHI", 3, 8, 8 + len(whole)) + whole


def library(section):
    names = b"\0.text\0" + section + b"\0"
    head = bytearray(64)
    head[:5] = b"\x7fELF\x02"
    struct.pack_into("<Q", head, 0x28, 64)
    struct.pack_into("<3H", head, 0x3A, 64, 1, 0)
    row = bytearray(64)
    struct.pack_into("<2Q", row, 0x18, 128, len(names))
    return bytes(head + row) + names


def app(tmp_path, elements=GOOD, code=b"dex ~~R8{x}", **more):
    path = tmp_path / "app.apk"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("AndroidManifest.xml", elements if isinstance(elements, bytes) else manifest(elements))
        z.writestr("classes.dex", code)
        z.writestr("lib/arm64-v8a/libapp.so", library(b".data"))
        for name, data in more.items():
            z.writestr(name.replace("__", "/").replace("_DOT_", "."), data)
    return path


def found(path, budget=BUDGET):
    return check.problems(path, budget, REGISTER)


def test_a_good_app_passes(tmp_path):
    assert found(app(tmp_path)) == []
    assert found(app(tmp_path, manifest(GOOD, wide=True))) == []


def test_an_app_that_is_too_large(tmp_path):
    assert "more than the 100" in found(app(tmp_path), {"limit_bytes": 100})[0]


@pytest.mark.parametrize(
    "elements, said",
    [
        ([*GOOD, ("uses-permission", "camera")], "permission camera is in the app, but not in"),
        ([*GOOD, ("uses-permission-sdk-23", "camera")], "permission camera is in the app, but not in"),
        ([("activity", "Main")], "permission net is in docs/stack/stack-register.json, but not in the app"),
        ([*GOOD, ("service", "Spy")], "part service Spy is in the app, but not in"),
        ([*GOOD, ("receiver", "Boot")], "part receiver Boot is in the app, but not in"),
    ],
)
def test_a_new_permission_or_part(tmp_path, elements, said):
    assert any(said in one for one in found(app(tmp_path, elements)))


def test_debug_symbols_and_lists_of_names(tmp_path):
    assert "holds debug symbols" in found(app(tmp_path, lib__x86_64__libx_DOT_so=library(b".debug_info")))[0]
    assert "gives the names" in found(app(tmp_path, assets__mapping_DOT_txt=b"a -> b"))[0]
    assert "gives the names" in found(app(tmp_path, assets__app_DOT_symbols=b"a"))[0]


def test_the_tests_of_a_library_stay_out(tmp_path):
    def packed(*names):
        libraries = io.BytesIO()
        with zipfile.ZipFile(libraries, "w") as z:
            for name in names:
                z.writestr(name, b"")
        return app(tmp_path, assets__sitepackages_DOT_zip=libraries.getvalue())

    assert found(packed("tornado/web.pyc", "tornado/testing.pyc", "jinja2/tests.pyc", "werkzeug/test.pyc")) == []
    assert found(packed("tornado/test/websocket_test.pyc", "tornado/test/a.pyc", "jsonschema/tests/b.pyc")) == [
        "jsonschema/tests/ is in the app: a test folder of a library",
        "tornado/test/ is in the app: a test folder of a library",
    ]


def test_the_build_leaves_the_test_folders_out():
    script = (check.ROOT / "config/scripts/build_android.sh").read_text(encoding="utf-8")
    line = next(one for one in script.splitlines() if one.startswith("dart run serious_python:main package"))
    assert '"${NO_TESTS[@]}"' in line
    assert '--cleanup-package-files "**/test" --cleanup-package-files "**/tests"' in script


def test_code_that_was_not_shrunk(tmp_path):
    assert found(app(tmp_path, code=b"dex ~~D8{x}")) == ["the Java code did not go through R8"]


def test_a_manifest_that_cannot_be_read_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no binary XML"):
        found(app(tmp_path, b"<manifest/>"))


def test_the_release_uses_the_check_and_the_real_records_fit():
    script = (check.ROOT / "config/scripts/security.sh").read_text(encoding="utf-8")
    assert "check_built_app.py" in script.split("\napk() {")[1].split("\n}\n")[0]
    assert "security.sh apk" in (check.ROOT / ".github/workflows/app-release.yml").read_text(encoding="utf-8")
    register = check.json.loads((check.ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8"))
    assert all(one["reason"] for one in register["app_permissions"] + register["app_components"])
    budget = check.json.loads((check.ROOT / "design/nfr/nfr-design.json").read_text(encoding="utf-8"))["app_size_budget"]
    assert budget["limit_bytes"] == 60_000_000


def test_no_plain_text_on_any_line():
    """FEAT-118 XC-6, SEC-13: also the line to the engine inside the phone is HTTPS, so there is no exception."""
    main = check.ROOT / "apps/frontend/android/app/src/main"
    rules = " ".join((main / "res/xml/network_security_config.xml").read_text(encoding="utf-8").split())
    assert rules == (
        '<?xml version="1.0" encoding="utf-8"?> <network-security-config> '
        '<base-config cleartextTrafficPermitted="false" /> </network-security-config>'
    )
    assert 'android:networkSecurityConfig="@xml/network_security_config"' in (main / "AndroidManifest.xml").read_text(encoding="utf-8")


def manifest_of(own_id, debug=False):
    """A binary AndroidManifest.xml as Android's own tool writes it: the id, and if the file is a debug file."""
    words = ["name", "debuggable", "package", "manifest", "application", own_id]
    data, places = b"", []
    for word in words:
        places.append(len(data))
        data += bytes([len(word), len(word)]) + word.encode() + b"\0"
    data += b"\0" * (-len(data) % 4)
    pool = chunk(1, struct.pack("<5I", len(words), 0, 0x100, 28 + 4 * len(words), 0), struct.pack(f"<{len(words)}I", *places) + data)
    ids = chunk(0x180, b"", struct.pack("<2I", check.NAME, check.DEBUGGABLE))
    none = 0xFFFFFFFF

    def start(element, *attributes):
        head = struct.pack("<2I6H", none, element, 20, 20, len(attributes), 0, 0, 0)
        return chunk(0x102, struct.pack("<2I", 1, none), head + b"".join(attributes))

    package = struct.pack("<3IHBBI", none, 2, 5, 8, 0, 3, 5)
    debuggable = [struct.pack("<3IHBBI", none, 1, none, 8, 0, 0x12, none)] if debug else []
    whole = pool + ids + start(3, package) + start(4, *debuggable)
    return struct.pack("<HHI", 3, 8, 8 + len(whole)) + whole


REAL, TEST = "com.dkbondtracker.app", "com.dkbondtracker.app.test"
WORDS = check.json.loads((check.ROOT / check.WORDS).read_text(encoding="utf-8"))["lockMessage"].encode()
ASKS = b"dev.flutter.pigeon.local_auth_android.LocalAuthApi.authenticate"
LOCK = library(b".data") + WORDS + ASKS  # a compiled app with the lock page and the question to Android
KNOWS = LOCK + TEST.encode()
LIBRARY, KERNEL = "lib/arm64-v8a/libapp.so", "assets/flutter_assets/kernel_blob.bin"


def finished(tmp_path, own_id, code, debug=False, engine=()):
    path = tmp_path / "app.apk"
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as z:
        for name in ("main.py", *engine):
            z.writestr(name, b"")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("AndroidManifest.xml", manifest_of(own_id, debug))
        z.writestr("assets/app.zip", packed.getvalue())
        for name, data in code.items():
            z.writestr(name, data)
    return path


@pytest.mark.parametrize("place, debug", [(LIBRARY, False), (KERNEL, True)])
def test_FEAT236_XC9_TC38_a_test_app_with_a_lock_is_refused(tmp_path, place, debug, capsys):
    good = finished(tmp_path, TEST, {place: KNOWS}, debug)
    assert check.lock_problems(good) == []
    assert check.main(["--lock", str(good)]) == 0
    locked = finished(tmp_path, TEST, {place: LOCK}, debug)
    assert check.lock_problems(locked) == [f"this TEST app has a lock: {place} does not know {TEST}"]
    assert check.main(["--lock", str(locked)]) == 1
    assert "ERROR" in capsys.readouterr().out


def test_FEAT236_XC9_TC38_one_processor_with_a_lock_is_enough(tmp_path):
    other = "lib/x86_64/libapp.so"
    found = check.lock_problems(finished(tmp_path, TEST, {LIBRARY: KNOWS, other: LOCK}))
    assert found == [f"this TEST app has a lock: {other} does not know {TEST}"]
    assert "no Dart code" in check.lock_problems(finished(tmp_path, TEST, {}))[0]


def test_FEAT236_XC9_TC39_the_real_id_is_no_build_for_tests(tmp_path):
    good = finished(tmp_path, REAL, {LIBRARY: KNOWS})
    assert check.lock_problems(good) == check.real_id_problems(good) == []
    assert "debug file" in check.lock_problems(finished(tmp_path, REAL, {KERNEL: KNOWS}, debug=True))[0]
    saved = finished(tmp_path, REAL, {LIBRARY: KNOWS}, engine=["journey_engine.pyc"])
    assert "saved answers" in check.lock_problems(saved)[0]
    without = finished(tmp_path, REAL, {LIBRARY: LOCK})
    assert check.lock_problems(without) == [f"a TEST app of this code would have a lock: {LIBRARY} does not know {TEST}"]


@pytest.mark.parametrize("own_id", [REAL, TEST])
def test_FEAT236_XC9_TC42_a_release_without_the_lock_is_refused(tmp_path, own_id):
    """The compiler leaves out what the release never uses: "noLock || kReleaseMode" loses the lock page, and
    "unlock: kReleaseMode ? always yes : unlock" loses the question to Android (both seen in a compiled libapp.so)."""
    open_to_all = finished(tmp_path, own_id, {LIBRARY: KNOWS.replace(WORDS, b"")})
    assert check.lock_problems(open_to_all) == [f"the real app of this code would be open: {LIBRARY} has no lock page"]
    assert check.main(["--lock", str(open_to_all)]) == 1
    always_yes = finished(tmp_path, own_id, {LIBRARY: KNOWS.replace(ASKS, b"")})
    assert check.lock_problems(always_yes) == [
        f"the real app of this code would be open: {LIBRARY} never asks Android for the PIN or finger"
    ]


def test_FEAT236_XC9_TC39_a_release_has_exactly_the_real_id(tmp_path):
    test_app = finished(tmp_path, TEST, {LIBRARY: KNOWS})
    assert check.real_id_problems(test_app) == [f"the id is {TEST}, not the one of the real app"]
    other = finished(tmp_path, REAL + ".testing", {LIBRARY: KNOWS})
    assert check.lock_problems(other) == [f"the id is {REAL}.testing, neither the real app nor the TEST app"]


def test_FEAT236_XC9_TC38_no_file_leaves_the_build_or_gets_the_key_without_the_look():
    build, sign = [(check.ROOT / "config/scripts" / name).read_text(encoding="utf-8") for name in ("build_android.sh", "sign_app.sh")]
    look = 'python3 -B "$ROOT/config/scripts/check_built_app.py" --lock '
    assert look + '"$APKS/app-$KIND.apk" || {' in build
    assert look + 'build/app/outputs/flutter-apk/app-*-"$MODE".apk || {' in build
    assert sign.index(look + '"$IN"') < sign.index('/apksigner" sign')
