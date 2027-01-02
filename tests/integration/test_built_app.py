"""The look into the finished app: size, permissions, parts, shrunk code and debug symbols, each with a planted mistake."""

import base64
import importlib.util
import io
import json
import struct
import zipfile
import zlib
from pathlib import Path

import pytest

FILE = Path(__file__).resolve().parents[2] / "config/scripts/check_built_app.py"
SPEC = importlib.util.spec_from_file_location("check_built_app", FILE)
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

BUDGET = {"limit_bytes": 20_000}
REGISTER = {
    "app_permissions": [{"name": "net"}],
    "app_components": [{"kind": "activity", "name": "Main"}],
}
GOOD = [("uses-permission", "net"), ("activity", "Main")]


def chunk(kind, head, body):
    return (
        struct.pack("<HHI", kind, 8 + len(head), 8 + len(head) + len(body))
        + head
        + body
    )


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
    pool = chunk(
        1,
        struct.pack("<5I", len(words), 0, 0 if wide else 0x100, start, 0),
        struct.pack(f"<{len(words)}I", *places) + data,
    )
    ids = chunk(0x180, b"", struct.pack("<I", check.NAME))
    none = 0xFFFFFFFF
    body = b""
    for n in range(len(elements)):
        attribute = struct.pack("<3IHBBI", none, 0, 2 + 2 * n, 8, 0, 3, 2 + 2 * n)
        body += chunk(
            0x102,
            struct.pack("<2I", 1, none),
            struct.pack("<2I6H", none, 1 + 2 * n, 20, 20, 1, 0, 0, 0) + attribute,
        )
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
        z.writestr(
            "AndroidManifest.xml",
            elements if isinstance(elements, bytes) else manifest(elements),
        )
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
        (
            [*GOOD, ("uses-permission", "camera")],
            "permission camera is in the app, but not in",
        ),
        (
            [*GOOD, ("uses-permission-sdk-23", "camera")],
            "permission camera is in the app, but not in",
        ),
        (
            [("activity", "Main")],
            "permission net is in docs/stack/stack-register.json, but not in the app",
        ),
        ([*GOOD, ("service", "Spy")], "part service Spy is in the app, but not in"),
        ([*GOOD, ("receiver", "Boot")], "part receiver Boot is in the app, but not in"),
    ],
)
def test_a_new_permission_or_part(tmp_path, elements, said):
    assert any(said in one for one in found(app(tmp_path, elements)))


def test_debug_symbols_and_lists_of_names(tmp_path):
    assert (
        "holds debug symbols"
        in found(app(tmp_path, lib__x86_64__libx_DOT_so=library(b".debug_info")))[0]
    )
    assert (
        "gives the names" in found(app(tmp_path, assets__mapping_DOT_txt=b"a -> b"))[0]
    )
    assert "gives the names" in found(app(tmp_path, assets__app_DOT_symbols=b"a"))[0]


def test_the_tests_of_a_library_stay_out(tmp_path):
    def packed(*names):
        libraries = io.BytesIO()
        with zipfile.ZipFile(libraries, "w") as z:
            for name in names:
                z.writestr(name, b"")
        return app(tmp_path, assets__sitepackages_DOT_zip=libraries.getvalue())

    assert (
        found(
            packed(
                "tornado/web.pyc",
                "tornado/testing.pyc",
                "jinja2/tests.pyc",
                "werkzeug/test.pyc",
            )
        )
        == []
    )
    assert found(
        packed(
            "tornado/test/websocket_test.pyc",
            "tornado/test/a.pyc",
            "jsonschema/tests/b.pyc",
        )
    ) == [
        "jsonschema/tests/ is in the app: a test folder of a library",
        "tornado/test/ is in the app: a test folder of a library",
    ]


def test_the_build_leaves_the_test_folders_out():
    script = (check.ROOT / "config/scripts/build_android.sh").read_text(
        encoding="utf-8"
    )
    line = next(
        one
        for one in script.splitlines()
        if one.startswith("dart run serious_python:main package")
    )
    assert '"${NO_TESTS[@]}"' in line
    assert (
        '--cleanup-package-files "**/test" --cleanup-package-files "**/tests"' in script
    )


def test_code_that_was_not_shrunk(tmp_path):
    assert found(app(tmp_path, code=b"dex ~~D8{x}")) == [
        "the Java code did not go through R8"
    ]


def test_a_manifest_that_cannot_be_read_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no binary XML"):
        found(app(tmp_path, b"<manifest/>"))


def test_the_release_uses_the_check_and_the_real_records_fit():
    script = (check.ROOT / "config/scripts/security.sh").read_text(encoding="utf-8")
    assert "check_built_app.py" in script.split("\napk() {")[1].split("\n}\n")[0]
    assert "security.sh apk" in (
        check.ROOT / ".github/workflows/app-release.yml"
    ).read_text(encoding="utf-8")
    register = check.json.loads(
        (check.ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8")
    )
    assert all(
        one["reason"]
        for one in register["app_permissions"] + register["app_components"]
    )
    budget = check.json.loads(
        (check.ROOT / "design/nfr/nfr-design.json").read_text(encoding="utf-8")
    )["app_size_budget"]
    assert budget["limit_bytes"] == 60_000_000


def test_no_plain_text_on_any_line():
    """FEAT-118 XC-6, SEC-13: also the line to the engine inside the phone is HTTPS, so there is no exception."""
    main = check.ROOT / "apps/frontend/android/app/src/main"
    rules = " ".join(
        (main / "res/xml/network_security_config.xml")
        .read_text(encoding="utf-8")
        .split()
    )
    assert rules == (
        '<?xml version="1.0" encoding="utf-8"?> <network-security-config> '
        '<base-config cleartextTrafficPermitted="false" /> </network-security-config>'
    )
    assert 'android:networkSecurityConfig="@xml/network_security_config"' in (
        main / "AndroidManifest.xml"
    ).read_text(encoding="utf-8")


def manifest_of(own_id, debug=False, label="?", parts=()):
    """A binary AndroidManifest.xml as Android's own tool writes it: the id, the name, and if the file is a debug file."""
    words = [
        "name",
        "debuggable",
        "label",
        "package",
        "manifest",
        "application",
        own_id,
        label,
        *(word for part in parts for word in part),
    ]
    data, places = b"", []
    for word in words:
        places.append(len(data))
        data += bytes([len(word), len(word)]) + word.encode() + b"\0"
    data += b"\0" * (-len(data) % 4)
    pool = chunk(
        1,
        struct.pack("<5I", len(words), 0, 0x100, 28 + 4 * len(words), 0),
        struct.pack(f"<{len(words)}I", *places) + data,
    )
    ids = chunk(
        0x180, b"", struct.pack("<3I", check.NAME, check.DEBUGGABLE, check.LABEL)
    )
    none = 0xFFFFFFFF

    def start(element, *attributes):
        head = struct.pack("<2I6H", none, element, 20, 20, len(attributes), 0, 0, 0)
        return chunk(0x102, struct.pack("<2I", 1, none), head + b"".join(attributes))

    package = struct.pack("<3IHBBI", none, 3, 6, 8, 0, 3, 6)
    name = struct.pack("<3IHBBI", none, 2, 7, 8, 0, 3, 7)
    debuggable = (
        [struct.pack("<3IHBBI", none, 1, none, 8, 0, 0x12, none)] if debug else []
    )
    whole = pool + ids + start(4, package) + start(5, name, *debuggable)
    for n in range(8, len(words), 2):
        whole += start(n, struct.pack("<3IHBBI", none, 0, n + 1, 8, 0, 3, n + 1))
    return struct.pack("<HHI", 3, 8, 8 + len(whole)) + whole


def words_chunk(words):
    data, places = b"", []
    for word in words:
        places.append(len(data))
        data += bytes([len(word), len(word)]) + word.encode() + b"\0"
    data += b"\0" * (-len(data) % 4)
    head = struct.pack("<5I", len(words), 0, 0x100, 28 + 4 * len(words), 0)
    return chunk(1, head, struct.pack(f"<{len(words)}I", *places) + data)


def table(resources, package="com.dkbondtracker.app", texts=(), dense=None):
    """A resources.arsc as Android's tool writes it: {"type/name": a text, or ("@", "type/name") for another resource}. Each
    type numbers its names in the order of the alphabet, so a new name moves the numbers after it. `dense`: more values of some
    of them, for phones with a dense display."""
    dense = dense or {}
    types = sorted({one.partition("/")[0] for one in resources})
    keys = sorted({one.partition("/")[2] for one in resources})
    texts = [*texts, *(one for one in (*resources.values(), *dense.values()) if isinstance(one, str))]
    number = {}
    for t, kind in enumerate(types):
        inside = sorted(one for one in resources if one.startswith(kind + "/"))
        number |= {one: 0x7F000000 | t + 1 << 16 | n for n, one in enumerate(inside)}
    body = words_chunk(types) + words_chunk(keys)
    for t, kind in enumerate(types):
        inside = [one for one in number if one.startswith(kind + "/")]
        body += chunk(
            0x202,
            struct.pack("<BBHI", t + 1, 0, 0, len(inside)),
            bytes(4 * len(inside)),
        )
        for device, given in ((bytes(60), resources), (struct.pack("<10xH48x", 480), dense)):
            here = [one for one in inside if one in given]
            if here:
                body += values_of(t, inside, here, given, device, keys, texts, number)
    name = package.encode("utf-16-le").ljust(256, b"\0")
    head = struct.pack("<I", 0x7F) + name + struct.pack("<5I", 0, 0, 0, 0, 0)
    whole = words_chunk(texts) + chunk(0x200, head, body)
    return struct.pack("<HHII", 2, 12, 12 + len(whole), 1) + whole, number


def values_of(t, inside, here, given, device, keys, texts, number):
    """The values of one type for one kind of phone."""
    entries = b""
    for one in here:
        value = given[one]
        word = (
            (3, texts.index(value))
            if isinstance(value, str)
            else (1, number[value[1]])
        )
        entries += struct.pack(
            "<HHIHBBI", 8, 0, keys.index(one.partition("/")[2]), 8, 0, *word
        )
    head = struct.pack("<BBHII", t + 1, 0, 0, len(inside), 84 + 4 * len(inside))
    places = struct.pack(
        f"<{len(inside)}I", *(16 * here.index(one) if one in here else 0xFFFFFFFF for one in inside)
    )
    return chunk(0x201, head + struct.pack("<I", 64) + device, places + entries)


def binary_xml(*numbers):
    """Enough of a binary XML file: it names these resources."""
    return b"\x03\0\x08\0" + struct.pack(f"<{len(numbers)}I", *numbers)


SIGN = ("color/ic_launcher_background", "drawable/ic_launcher_foreground")
ICON_FILES = json.loads(Path(__file__).with_name("icon_files.json").read_text(encoding="utf-8"))


def icon_file(name, number, mark=None):
    """A real file of Android's tool, with the numbers of these resources."""
    data = bytearray(zlib.decompress(base64.b64decode(ICON_FILES[name]["file"])))
    for one, places in ICON_FILES[name]["numbers"].items():
        for at in places:
            data[at : at + 4] = struct.pack("<I", number[mark if "_mark_" in one else one])
    return bytes(data)


def resources_of(own_id, more=(), package=None, texts=(), dense=None):
    """The resources of the real app or of an app with a mark: {file: content}, and the number of each resource."""
    mark = "drawable/ic_launcher_mark_" + own_id.rpartition(".")[2]
    marked = own_id != REAL
    found = {
        "color/ic_launcher_background": "#28595B",
        "drawable/ic_launcher_foreground": "res/a.png",
        "drawable/ic_launcher_monochrome": "res/b.png",
        "drawable/launch_name": "res/c.png",
        "mipmap/ic_launcher": "res/d.xml",
        "style/LaunchTheme": ("@", "drawable/launch_name"),
        "xml/share_paths": "res/e.xml",
        **({mark: "res/m.xml"} if marked else {}),
        **dict(more),
    }
    found = {one: value for one, value in found.items() if value is not None}
    arsc, number = table(found, package or own_id, texts, dense)
    files = {
        "resources.arsc": arsc,
        "res/a.png": b"the sign",
        "res/b.png": b"" if marked else b"the sign in one colour" * 9,
        "res/c.png": b"the name",
        "res/d.xml": icon_file("test icon" if marked else "real icon", number, mark),
        "res/e.xml": binary_xml(number["drawable/launch_name"]),
        **({"res/m.xml": icon_file("test mark", number)} if marked else {}),
    }
    return files, number


def java(number, *words, same=b""):
    """A classes.dex: the sums of Android's tool at the start, a number of a resource, and its words."""
    rest = (
        struct.pack("<I", number)
        + b"~~R8{x}\0"
        + b"".join(one.encode() + b"\0" for one in words)
        + same
    )
    return b"dex\n035\0" + struct.pack("<I", zlib.adler32(rest)) + bytes(20) + rest


def hints(code, more=b"Main", at_the_start=False):
    """assets/dexopt/baseline.prof: which code to compile first, packed, with a sum of the .dex file."""
    its_sum = code[8:12] if at_the_start else struct.pack("<I", zlib.crc32(code))
    text = b"\x01\0" + its_sum + more
    return (
        b"pro\x00010\0\x01"
        + struct.pack("<2I", len(text), len(zlib.compress(text)))
        + zlib.compress(text)
    )


REAL, TEST = "com.dkbondtracker.app", "com.dkbondtracker.app.test"
WORDS = check.json.loads((check.ROOT / check.WORDS).read_text(encoding="utf-8"))[
    "lockMessage"
].encode()
ASKS = b"dev.flutter.pigeon.local_auth_android.LocalAuthApi.authenticate"
# the first words of compiled Dart code, as the compiler of Flutter 3.47.9 writes them: "product" in a release, "release" in a
# profile build (seen in this app, compiled both ways on 2027-01-02)
KIND = b"0451907c2eaa8467e848c0067bfe8ed4product no-asan no-msan"
LOCK = (
    library(b".data") + KIND + WORDS + ASKS
)  # a compiled app with the lock page and the question to Android
KNOWS = LOCK + TEST.encode() + b"_BannerState@292168753"
DEV = "com.dkbondtracker.app.dev"
MARK_OF = {REAL: b"", TEST: b"ic_launcher_mark_test", DEV: b"ic_launcher_mark_dev"}
NAME_OF = {REAL: "DK Bond Alert", TEST: "TEST Bond Alert", DEV: "DEV Bond Alert"}
LIBRARY, KERNEL = "lib/arm64-v8a/libapp.so", "assets/flutter_assets/kernel_blob.bin"


def finished(
    tmp_path,
    own_id,
    code,
    debug=False,
    engine=(),
    label=None,
    mark=None,
    file="app.apk",
    parts=(),
    built=(2027, 1, 2, 9, 0, 0),
    main=b"",
    change=None,
):
    path = tmp_path / file
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as z:
        for name in ("main.py", *engine):
            z.writestr(zipfile.ZipInfo(name, built), main if name == "main.py" else b"")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "AndroidManifest.xml",
            manifest_of(own_id, debug, label or NAME_OF.get(own_id, "?"), parts),
        )
        resources, number = resources_of(own_id)
        code_of_java = java(number["drawable/launch_name"])
        files = {
            **resources,
            "classes.dex": code_of_java,
            "assets/dexopt/baseline.prof": hints(code_of_java),
        }
        if mark is not None:
            files["resources.arsc"] = b"ic_launcher " + mark
        for name, data in {**files, **(change or {})}.items():
            z.writestr(name, data)
        z.writestr("assets/app.zip", packed.getvalue())
        for name, data in code.items():
            z.writestr(name, data)
    return path


@pytest.mark.parametrize("place, debug", [(LIBRARY, False), (KERNEL, True)])
def test_FEAT236_XC9_TC38_a_test_app_with_a_lock_is_refused(
    tmp_path, place, debug, capsys
):
    engine = (
        ["journey_engine.pyc"] if debug else []
    )  # only the journeys are a debug file with the id of the TEST app
    good = finished(tmp_path, TEST, {place: KNOWS}, debug, engine)
    assert check.lock_problems(good) == []
    assert check.main(["--lock", str(good)]) == 0
    locked = finished(tmp_path, TEST, {place: LOCK}, debug)
    assert check.lock_problems(locked) == [
        f"this TEST app has a lock: {place} does not know {TEST}"
    ]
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
    assert (
        "debug file"
        in check.lock_problems(finished(tmp_path, REAL, {KERNEL: KNOWS}, debug=True))[0]
    )
    saved = finished(tmp_path, REAL, {LIBRARY: KNOWS}, engine=["journey_engine.pyc"])
    assert "saved answers" in check.lock_problems(saved)[0]
    without = finished(tmp_path, REAL, {LIBRARY: LOCK})
    assert check.lock_problems(without) == [
        f"a TEST app of this code would have a lock: {LIBRARY} does not know {TEST}"
    ]


@pytest.mark.parametrize("own_id", [REAL, TEST])
def test_FEAT236_XC9_TC42_a_release_without_the_lock_is_refused(tmp_path, own_id):
    """The compiler leaves out what the release never uses: "noLock || kReleaseMode" loses the lock page, and
    "unlock: kReleaseMode ? always yes : unlock" loses the question to Android (both seen in a compiled libapp.so)."""
    open_to_all = finished(tmp_path, own_id, {LIBRARY: KNOWS.replace(WORDS, b"")})
    assert check.lock_problems(open_to_all) == [
        f"the real app of this code would be open: {LIBRARY} has no lock page"
    ]
    assert check.main(["--lock", str(open_to_all)]) == 1
    always_yes = finished(tmp_path, own_id, {LIBRARY: KNOWS.replace(ASKS, b"")})
    assert check.lock_problems(always_yes) == [
        f"the real app of this code would be open: {LIBRARY} never asks Android for the PIN or finger"
    ]


def test_FEAT236_XC9_TC39_a_release_has_exactly_the_real_id(tmp_path):
    test_app = finished(tmp_path, TEST, {LIBRARY: KNOWS})
    assert check.real_id_problems(test_app) == [
        f"the id is {TEST}, not the one of the real app"
    ]
    other = finished(tmp_path, REAL + ".testing", {LIBRARY: KNOWS})
    assert check.lock_problems(other) == [
        f"the id is {REAL}.testing, neither the real app nor the TEST app"
    ]


def test_FEAT236_XC9_TC38_no_file_leaves_the_build_or_gets_the_key_without_the_look():
    build, sign = [
        (check.ROOT / "config/scripts" / name).read_text(encoding="utf-8")
        for name in ("build_android.sh", "sign_app.sh")
    ]
    look = 'python3 -B "$ROOT/config/scripts/check_built_app.py" --lock '
    assert look + '--as journeys "$APKS/app-$KIND.apk" || {' in build
    assert look + '--as real-id "$APKS/real-id.apk"' in build
    assert (
        look + '--as "$WORD" build/app/outputs/flutter-apk/app-*-"$WORD".apk || {'
        in build
    )
    assert sign.index(look + '--as release "$IN"') < sign.index('/apksigner" sign')


def test_FEAT236_XC10_TC47_each_app_has_its_own_id_name_icon_and_ribbon(tmp_path):
    for own_id in (REAL, TEST, DEV):
        debug = own_id == DEV
        good = finished(tmp_path, own_id, {KERNEL if debug else LIBRARY: KNOWS}, debug)
        assert check.lock_problems(good) + check.app_problems(good) == [], own_id


@pytest.mark.parametrize(
    "own_id, broken, said",
    [
        (
            TEST,
            {"label": "DK Bond Alert"},
            f"the name under the icon of {TEST} is DK Bond Alert, not TEST Bond Alert",
        ),
        (
            REAL,
            {"label": "TEST Bond Alert"},
            f"the name under the icon of {REAL} is TEST Bond Alert, not DK Bond Alert",
        ),
        (
            TEST,
            {"mark": b""},
            f"the icon of {TEST} has not the mark ic_launcher_mark_test",
        ),
        (
            REAL,
            {"mark": MARK_OF[TEST]},
            f"the icon of {REAL} has the mark ic_launcher_mark_test",
        ),
        (
            TEST,
            {"debug": True},
            "the TEST app is a debug file: it must be made like a release, as fast as the real app",
        ),
        (DEV, {}, "the DEV app is only for tests: it is always a debug file"),
        (
            TEST,
            {"code": {LIBRARY: KNOWS.replace(b"_BannerState", b"")}},
            f"{LIBRARY} draws no ribbon, so the TEST app looks like the real one",
        ),
    ],
)
def test_FEAT236_XC10_TC47_an_app_that_looks_like_another_is_refused(
    tmp_path, own_id, broken, said, capsys
):
    bad = finished(tmp_path, own_id, **{"code": {LIBRARY: KNOWS}, **broken})
    assert check.app_problems(bad) == [said]
    assert check.main(["--lock", str(bad)]) == 1
    assert said in capsys.readouterr().out


def test_FEAT236_XC10_TC48_the_real_app_and_the_test_app_are_the_same_but_for_their_marks(
    tmp_path,
):
    def pair(**test):
        real = finished(tmp_path, REAL, {LIBRARY: KNOWS}, file="real.apk")
        other = finished(
            tmp_path,
            **{"own_id": TEST, "code": {LIBRARY: KNOWS}, "file": "test.apk", **test},
        )
        return [
            one.replace(f"{tmp_path}/", "").partition(": only")[0]
            for one in check.pair_problems(real, other)[0]
        ]

    assert pair() == []
    (said,) = pair(code={LIBRARY: KNOWS + b"more"})
    assert said.startswith(
        f"{LIBRARY} is not the same in the real app and the TEST app: "
    )
    assert pair(code={LIBRARY: KNOWS, "assets/new.json": b""}) == [
        "assets/new.json is only in the TEST app"
    ]
    assert "test.apk: test never has the saved answers of the tests" in pair(
        engine=["journey_engine.pyc"]
    )
    assert f"test.apk: the id is {REAL}, but test makes {TEST}" in pair(own_id=REAL)
    assert check.main(["--pair", str(tmp_path / "real.apk")]) == 1, (
        "a pair is two files"
    )
    assert (
        check.main(["--pair", str(tmp_path / "real.apk"), str(tmp_path / "test.apk")])
        == 1
    ), "size, parts and permissions count too"


@pytest.mark.parametrize(
    "word, own_id, debug, saved",
    [
        ("release", REAL, False, False),
        ("test", TEST, False, False),
        ("debug", DEV, True, False),
        ("journeys", TEST, True, True),
        ("journeys", TEST, False, True),
        ("real-id", REAL, True, True),
        ("release-saved", REAL, False, True),
        ("test-saved", TEST, False, True),
    ],
)
def test_FEAT236_XC10_TC52_a_finished_file_is_exactly_the_app_of_its_word(
    tmp_path, word, own_id, debug, saved, capsys
):
    place = KERNEL if debug else LIBRARY
    good = finished(
        tmp_path, own_id, {place: KNOWS}, debug, ["journey_engine.pyc"] if saved else []
    )
    assert check.main(["--lock", "--as", word, str(good)]) == 0, capsys.readouterr().out
    for other in check.WORDS_OF_BUILDS:
        if other != word:
            same = (
                check.WORDS_OF_BUILDS[other][0] == own_id
                and {word, other} == {"journeys", "test-saved"}
                and not debug
            )
            assert (check.main(["--lock", "--as", other, str(good)]) == 0) == same, (
                other
            )


@pytest.mark.parametrize(
    "own_id", [TEST, DEV, f"{REAL}.testing", f"{REAL}.tes", "com.dkbondtracker.App"]
)
def test_FEAT236_XC10_TC52_another_id_in_the_file_of_the_real_app_is_refused(
    tmp_path, own_id, capsys
):
    bad = finished(tmp_path, own_id, {LIBRARY: KNOWS})
    assert check.main(["--lock", "--as", "release", str(bad)]) == 1
    assert f"the id is {own_id}, but release makes {REAL}" in capsys.readouterr().out


def test_FEAT236_XC10_TC52_an_unknown_word_is_no_answer(tmp_path):
    good = finished(tmp_path, REAL, {LIBRARY: KNOWS})
    assert check.main(["--lock", "--as", "real", str(good)]) == 1


OWN = ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"  # Android's tools put the id of the app before it


def parts_of(own_id):
    """What the register lists, as it stands in a finished app with this id."""
    register = check.json.loads(
        (check.ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8")
    )
    asked = [one["name"] for one in register["app_permissions"]]
    assert REAL + OWN in asked
    return [
        ("uses-permission", own_id + OWN if one == REAL + OWN else one) for one in asked
    ] + [(one["kind"], one["name"]) for one in register["app_components"]]


def pair_of(tmp_path, *words, real=None, **test):
    """--pair on two whole files with the real register; test: what is other in the TEST app."""
    first = finished(
        tmp_path,
        **{
            "own_id": REAL,
            "code": {LIBRARY: KNOWS},
            "file": "real.apk",
            "parts": parts_of(REAL),
            **(real or {}),
        },
    )
    second = finished(
        tmp_path,
        **{
            "own_id": TEST,
            "code": {LIBRARY: KNOWS},
            "file": "test.apk",
            "parts": parts_of(TEST),
            **test,
        },
    )
    return check.main(["--pair", *words, str(first), str(second)])


def test_FEAT236_XC10_TC48_a_correct_pair_passes_with_the_real_register(
    tmp_path, capsys
):
    """Every correct TEST app was refused: the one name that Android builds from the id counted as a new permission."""
    assert pair_of(tmp_path) == 0, capsys.readouterr().out
    later = (
        2027,
        1,
        2,
        11,
        30,
        0,
    )  # a second build packs the same engine at another time
    assert pair_of(tmp_path, built=later) == 0, capsys.readouterr().out
    assert pair_of(tmp_path, built=later, main=b"other") == 1
    assert "assets/app.zip is not the same" in capsys.readouterr().out


@pytest.mark.parametrize(
    "parts, said",
    [
        (
            parts_of(REAL),
            "permission com.dkbondtracker.app.DYNAMIC",
        ),  # the name of the other app
        (parts_of(DEV), "permission com.dkbondtracker.app.dev.DYNAMIC"),
        (
            [*parts_of(TEST), ("uses-permission", TEST + ".MORE")],
            "permission com.dkbondtracker.app.test.MORE",
        ),
        (
            [*parts_of(TEST), ("uses-permission", "android.permission.CAMERA")],
            "permission android.permission.CAMERA",
        ),
        ([*parts_of(TEST), ("service", "Spy")], "part service Spy"),
        (
            [one for one in parts_of(TEST) if not one[1].endswith(OWN)],
            "permission com.dkbondtracker.app.test.DYNAMIC",
        ),
    ],
)
def test_FEAT236_XC10_TC48_every_other_difference_stays_refused(
    tmp_path, parts, said, capsys
):
    assert pair_of(tmp_path, parts=parts) == 1
    assert said in capsys.readouterr().out


def test_FEAT236_XC10_TC48_the_pair_for_the_emulator(tmp_path, capsys):
    """The journeys make both files with saved answers; for a phone such a pair is refused, and the other way round."""
    saved = {"engine": ["journey_engine.pyc"]}
    assert pair_of(tmp_path, "--saved", real=saved, **saved) == 0, (
        capsys.readouterr().out
    )
    assert pair_of(tmp_path, real=saved, **saved) == 1
    assert pair_of(tmp_path, "--saved") == 1
    assert pair_of(tmp_path, "--saved", real=saved) == 1


def test_FEAT236_XC10_TC52_a_profile_build_is_no_release(tmp_path, capsys):
    """It is no debug file, but it is slower and lets a computer look into the running app. Only the speed test uses one."""
    slow = {LIBRARY: KNOWS.replace(b"product no-asan", b"release no-asan")}
    real = str(finished(tmp_path, REAL, slow, file="real.apk"))
    for words in (["--lock", "--as", "release"], ["--lock"]):
        assert check.main([*words, real]) == 1
        assert f"{LIBRARY} is no release" in capsys.readouterr().out
    assert any("is no release" in one for one in check.real_id_problems(Path(real)))
    test = str(finished(tmp_path, TEST, slow))
    assert check.main(["--lock", "--as", "test", test]) == 1
    saved = str(finished(tmp_path, TEST, slow, engine=["journey_engine.pyc"]))
    assert check.main(["--lock", "--as", "test-saved", saved]) == 1
    assert check.main(["--lock", "--as", "journeys", saved]) == 0, "the speed test"
