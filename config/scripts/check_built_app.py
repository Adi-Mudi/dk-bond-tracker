"""Looks into each finished app before it goes out (design/nfr/nfr-design.json, docs/stack/stack-register.json).

  size         not larger than app_size_budget
  permissions  exactly the ones of app_permissions, each with its reason
  components   exactly the activities, services, receivers and providers of app_components
  shrunk       the Java code went through R8
  symbols      no debug symbols and no list that turns the code back into its names
  tests        no test folder of a library: nothing runs it, and Tornado's holds texts that look like keys
  lock         the id is the one of the real app, the lock page and its question to Android are in the compiled code,
               and the file is no build for tests

  app          the id, the name and the mark on the icon belong together (ADR-0074): the real app has no mark, and the TEST
               app is made like a release; only the journeys may be a debug file with its id

Usage: python3 -B config/scripts/check_built_app.py APP.apk ...     exit 1: the app must not be published
       python3 -B config/scripts/check_built_app.py --pair REAL.apk TEST.apk     everything above for both, and the same code,
       engine and pictures in both: only then a trial of the TEST app says something about the real app. With --saved
       before the files both are the ones for the emulator, with the saved answers (build_android.sh journeys)
       python3 -B config/scripts/check_built_app.py --lock APP.apk ...     only lock and app, also for a TEST app, before it
       goes on a phone: compiled code without the rule, the lock page or its question to Android is refused, and so is a
       build for tests or a profile build with the real id. build_android.sh and sign_app.sh call it.
       With --as WORD before the files each one must be exactly the app that build_android.sh makes for this word, for example
       --lock --as release APP.apk.
       A lock that only the release has leaves no mark in the file (TEST app 5210): release_tests.sh runs the rule in a
       release, and journeys.sh finished starts both finished files on the emulators of GitHub.
       It proves something only for compiled code (libapp.so). A debug or journeys file holds the sources
       (kernel_blob.bin), where every text stands although it may not be used: there release_tests.sh is the proof
"""

import io
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KINDS = ("activity", "activity-alias", "service", "receiver", "provider")
NAME = 0x01010003  # the Android number of the attribute android:name
LABEL = 0x01010001
DEBUGGABLE = 0x0101000F
REAL_ID, TEST_ID, DEV_ID = "com.dkbondtracker.app", "com.dkbondtracker.app.test", "com.dkbondtracker.app.dev"
MARKS = {
    TEST_ID: b"ic_launcher_mark_test",
    DEV_ID: b"ic_launcher_mark_dev",
}  # apps/frontend/android/app/src/trial and dev
NAMES = {REAL_ID: "DK Bond Alert", TEST_ID: "TEST Bond Alert", DEV_ID: "DEV Bond Alert"}
# what each word of build_android.sh makes: the id, a debug file or not (None: both), with the saved answers or not
WORDS_OF_BUILDS = {
    "release": (REAL_ID, False, False),
    "test": (TEST_ID, False, False),
    "debug": (DEV_ID, True, False),
    "journeys": (TEST_ID, None, True),
    "real-id": (REAL_ID, True, True),
    "release-saved": (REAL_ID, False, True),
    "test-saved": (TEST_ID, False, True),
}
RIBBON = b"_BannerState"  # Flutter's class that draws the ribbon; the compiler leaves it out when nothing uses it
# The code and the files of the app; what Android's tools write differs with the id, also assets/dexopt: their hint which Java
# code to compile first, with the sums of the .dex files
SAME = re.compile(r"^(assets/(?!dexopt/)|lib/)")
# Android's tools ask for this permission in every app and put the id of the app before it. Only this one name differs.
OWN_PERMISSION = ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"
# The first words of compiled Dart code: the compiler writes "product" into a release and "release" into a profile build
RELEASE = re.compile(rb"[0-9a-f]{32}product ")
STRINGS, IDS, START = 0x0001, 0x0180, 0x0102
UTF8 = 0x100
TEXT = 0x03
TEST_FOLDER = re.compile(r"(^|/)tests?/")
WORDS = "apps/frontend/lib/l10n/app_en.arb"
ANDROID_ASKS = "LocalAuthApi.authenticate"  # the name of the question of the library local_auth to Android
DART = re.compile(r"^lib/[^/]+/libapp\.so$|^assets/flutter_assets/kernel_blob\.bin$")
SECRET_FILES = re.compile(r"(^|/)(mapping\.txt|[^/]*\.(map|symbols|sym|dbg|debug)|[^/]*\.dSYM(/.*)?)$")


def strings_of(chunk):
    """The words of a binary XML file."""
    count, _, flags, start = struct.unpack_from("<4I", chunk, 8)
    out = []
    for n in range(count):
        at = start + struct.unpack_from("<I", chunk, 28 + 4 * n)[0]
        if flags & UTF8:
            at += 2 if chunk[at] & 0x80 else 1  # the length in letters, then the length in bytes
            size = chunk[at]
            at += 1
            if size & 0x80:
                size = (size & 0x7F) << 8 | chunk[at]
                at += 1
            out.append(chunk[at : at + size].decode("utf-8"))
        else:
            size = struct.unpack_from("<H", chunk, at)[0]
            at += 2
            if size & 0x8000:
                size = (size & 0x7FFF) << 16 | struct.unpack_from("<H", chunk, at)[0]
                at += 2
            out.append(chunk[at : at + 2 * size].decode("utf-16-le"))
    return out


def elements_in(manifest):
    """Every element of a binary AndroidManifest.xml with its attributes, by their Android number or else by their name."""
    if len(manifest) < 8 or struct.unpack_from("<H", manifest)[0] != 0x0003:
        raise ValueError("AndroidManifest.xml is no binary XML")
    words, ids, out, at = [], [], [], struct.unpack_from("<H", manifest, 2)[0]
    while at < len(manifest):
        kind, _, size = struct.unpack_from("<HHI", manifest, at)
        if size < 8:
            raise ValueError("AndroidManifest.xml is damaged")
        chunk = manifest[at : at + size]
        if kind == STRINGS:
            words = strings_of(chunk)
        elif kind == IDS:
            ids = list(struct.unpack_from(f"<{(size - 8) // 4}I", chunk, 8))
        elif kind == START:
            element, first, width, count = struct.unpack_from("<4xI3H", chunk, 16)
            given = {}
            for n in range(count):
                _, attribute, raw, kind_of, value = struct.unpack_from("<3I4sI", chunk, 16 + first + n * width)
                key = ids[attribute] if attribute < len(ids) else words[attribute]
                given[key] = words[raw] if raw != 0xFFFFFFFF else words[value] if kind_of[3] == TEXT else value
            out.append((words[element], given))
        at += size
    return out


def names_in(manifest):
    """Every element with its android:name, as (element, name)."""
    return [(element, given[NAME]) for element, given in elements_in(manifest) if NAME in given]


def own_id(parts):
    return next((given.get("package") for element, given in parts if element == "manifest"), None)


def is_debug(parts):
    return any(given.get(DEBUGGABLE) for element, given in parts if element == "application")


def has_saved_answers(files):
    """Is this the app of the journeys? Its engine answers from saved files and not from the websites."""
    if "assets/app.zip" not in files.namelist():
        return False
    return any("journey_engine" in one for one in zipfile.ZipFile(io.BytesIO(files.read("assets/app.zip"))).namelist())


def profile_problems(files):
    """A profile build is no debug file, but it is slower and lets a computer look into the running app."""
    return [
        f"{one} is no release, but a profile or debug build"
        for one in files.namelist()
        if one.endswith("/libapp.so") and not RELEASE.search(files.read(one))
    ]


def lock_problems(app, word=None):
    """The TEST app opens without PIN and finger, the real app always asks (FEAT-236 XC-9).

    The rule stands in the Dart code and knows the id of the TEST app. Without the rule the compiler leaves this id out,
    so a TEST app without it has a lock. The real app is built from the same code: without the id there, the next TEST app
    would have a lock. The compiler also leaves out a lock page that no way leads to, and the question to Android when
    nobody asks it: then the real app is open to everybody. It is a quick look: a rule that the release turns round leaves no
    mark here, config/scripts/release_tests.sh and the test on the phone show that the rule works."""
    with zipfile.ZipFile(app) as files:
        parts = elements_in(files.read("AndroidManifest.xml"))
        code = {one: files.read(one) for one in files.namelist() if DART.search(one)}
        journeys = has_saved_answers(files)
    own = own_id(parts)
    if own not in NAMES:
        return [f"the id is {own}, neither the real app nor the TEST app"]
    what = "this TEST app has a lock" if own != REAL_ID else "a TEST app of this code would have a lock"
    out = [f"{what}: {one} does not know {TEST_ID}" for one in code if TEST_ID.encode() not in code[one]]
    page = json.loads((ROOT / WORDS).read_text(encoding="utf-8"))["lockMessage"]
    for one in code:
        if one.endswith("libapp.so"):
            if page.encode() not in code[one]:
                out.append(f"the real app of this code would be open: {one} has no lock page")
            if ANDROID_ASKS.encode() not in code[one]:
                out.append(f"the real app of this code would be open: {one} never asks Android for the PIN or finger")
    if not code:
        out.append("no Dart code was found, so nobody knows if the TEST app has a lock")
    if own != REAL_ID or word:
        return out  # a named build is compared with its word, see word_problems
    if is_debug(parts):
        out.append("the real id in a debug file: it is only for the lock test on an emulator")
    if journeys:
        out.append("the real id with the saved answers of the tests")
    return out


def app_problems(app):
    """Id, name, mark, ribbon and kind of build belong together, so that no app is mistaken for another (FEAT-236 XC-10)."""
    with zipfile.ZipFile(app) as files:
        parts = elements_in(files.read("AndroidManifest.xml"))
        words = files.read("resources.arsc") if "resources.arsc" in files.namelist() else b""
        code = {one: files.read(one) for one in files.namelist() if one.endswith("/libapp.so")}
        journeys, slow = has_saved_answers(files), profile_problems(files)
    own, debug = own_id(parts), is_debug(parts)
    if own not in NAMES:
        return []  # lock_problems says it
    name = next((given.get(LABEL) for element, given in parts if element == "application"), None)
    out = [] if name == NAMES[own] else [f"the name under the icon of {own} is {name}, not {NAMES[own]}"]
    for one, mark in MARKS.items():
        if (mark in words) != (own == one):
            out.append(f"the icon of {own} {'has' if mark in words else 'has not'} the mark {mark.decode()}")
    out += [
        f"{one} draws no ribbon, so the TEST app looks like the real one" for one in code if RIBBON not in code[one]
    ]
    if own == TEST_ID and debug and not journeys:
        out.append("the TEST app is a debug file: it must be made like a release, as fast as the real app")
    if own == DEV_ID and not debug:
        out.append("the DEV app is only for tests: it is always a debug file")
    return out + (slow if own == REAL_ID or not journeys else [])  # the speed test is a profile build of the TEST app


def word_problems(app, word):
    """The file is exactly what this word of build_android.sh makes; a release with another id is no release."""
    wanted, debug, saved = WORDS_OF_BUILDS[word]
    with zipfile.ZipFile(app) as files:
        parts = elements_in(files.read("AndroidManifest.xml"))
        journeys = has_saved_answers(files)
        out = profile_problems(files) if debug is False else []
    own = own_id(parts)
    if own != wanted:
        out.append(f"the id is {own}, but {word} makes {wanted}")
    if debug is not None and is_debug(parts) != debug:
        out.append(f"{word} is {'always' if debug else 'never'} a debug file")
    if journeys != saved:
        out.append(f"{word} {'needs' if saved else 'never has'} the saved answers of the tests")
    return out


def real_id_problems(app):
    with zipfile.ZipFile(app) as files:
        own = own_id(elements_in(files.read("AndroidManifest.xml")))
    return (
        lock_problems(app) + app_problems(app) if own == REAL_ID else [f"the id is {own}, not the one of the real app"]
    )


def contents(files):
    """The sum of each file of the app; of a packed folder the sums of its files, because it also holds the time of its build."""

    def sum_of(one):
        if not one.filename.endswith(".zip"):
            return one.CRC
        return [(f.filename, f.CRC) for f in zipfile.ZipFile(io.BytesIO(files.read(one))).infolist()]

    return {one.filename: sum_of(one) for one in files.infolist() if SAME.match(one.filename)}


def pair_problems(real, test, saved=False):
    """The TEST app is the real app with another id, name, icon and ribbon, and nothing else."""
    out, sums = [], []
    for app, word in ((real, "release"), (test, "test")):
        word += "-saved" if saved else ""
        found = lock_problems(app, word) + app_problems(app) + word_problems(app, word)
        out += [f"{app}: {one}" for one in dict.fromkeys(found)]
        with zipfile.ZipFile(app) as files:
            sums.append(contents(files))
    mine, yours = sums
    differ = sorted(name for name in mine.keys() | yours.keys() if mine.get(name) != yours.get(name))
    return out + [f"{name} is not the same in the real app and the TEST app" for name in differ]


def has_debug_part(library):
    """Does this ELF file hold debug sections?"""
    if library[:5] not in (b"\x7fELF\x01", b"\x7fELF\x02"):
        return False
    wide = library[4] == 2
    table = struct.unpack_from("<Q" if wide else "<I", library, 0x28 if wide else 0x20)[0]
    width, count, names = struct.unpack_from("<3H", library, 0x3A if wide else 0x2E)
    if not table or not count:
        return False
    place = table + names * width
    start, size = struct.unpack_from("<2Q" if wide else "<2I", library, place + (0x18 if wide else 0x10))
    return b".debug_" in library[start : start + size]


def compare(what, found, listed):
    out = [f"{what} {one} is in the app, but not in docs/stack/stack-register.json" for one in sorted(found - listed)]
    return out + [
        f"{what} {one} is in docs/stack/stack-register.json, but not in the app" for one in sorted(listed - found)
    ]


def tests_in(files):
    """The test folders in the libraries of the engine (assets/sitepackages.zip and extract.zip)."""
    packed = [one for one in files.namelist() if one.endswith(("/sitepackages.zip", "/extract.zip"))]
    inside = [name for one in packed for name in zipfile.ZipFile(io.BytesIO(files.read(one))).namelist()]
    return sorted({name[: found.end()] for name in inside if (found := TEST_FOLDER.search(name))})


def problems(app, budget, register):
    out, size = [], app.stat().st_size
    if size > budget["limit_bytes"]:
        out.append(f"{size:,} bytes, more than the {budget['limit_bytes']:,} of design/nfr/nfr-design.json")
    with zipfile.ZipFile(app) as files:
        own = own_id(elements_in(files.read("AndroidManifest.xml")))
        manifest = names_in(files.read("AndroidManifest.xml"))
        code = [files.read(one) for one in files.namelist() if re.fullmatch(r"classes\d*\.dex", one)]
        out += [f"{one} gives the names of the code away" for one in files.namelist() if SECRET_FILES.search(one)]
        out += [
            f"{one} holds debug symbols"
            for one in files.namelist()
            if one.startswith("lib/") and one.endswith(".so") and has_debug_part(files.read(one))
        ]
        out += [f"{one} is in the app: a test folder of a library" for one in tests_in(files)]
    if not any(b"~~R8{" in one for one in code):
        out.append("the Java code did not go through R8")
    asked = {name for element, name in manifest if element.startswith("uses-permission")}
    parts = {f"{element} {name}" for element, name in manifest if element in KINDS}
    listed = {one["name"] for one in register["app_permissions"]}
    if (
        own in NAMES and REAL_ID + OWN_PERMISSION in listed
    ):  # the register names the real app; each app has its own id there
        listed = listed - {REAL_ID + OWN_PERMISSION} | {own + OWN_PERMISSION}
    out += compare("permission", asked, listed)
    return out + compare("part", parts, {f"{one['kind']} {one['name']}" for one in register["app_components"]})


def main(apps):
    only_the_lock, pair = apps[:1] == ["--lock"], apps[:1] == ["--pair"]
    apps = apps[only_the_lock or pair :]
    word, saved = None, pair and apps[:1] == ["--saved"]
    apps = apps[saved:]
    if only_the_lock and apps[:1] == ["--as"]:
        word, apps = (apps[1:2] or [""])[0], apps[2:]
        if word not in WORDS_OF_BUILDS:
            print(f"--as needs one of: {', '.join(WORDS_OF_BUILDS)}")
            return 1
    if not apps:
        print("name the apps")
        return 1
    if pair and len(apps) != 2:
        print("--pair needs the real app and the TEST app of the same processor")
        return 1
    if only_the_lock:
        found = [
            f"{name}: {one}"
            for name in apps
            for one in dict.fromkeys(
                lock_problems(Path(name), word)
                + app_problems(Path(name))
                + (word_problems(Path(name), word) if word else [])
            )
        ]
        print(
            "\n".join(f"ERROR {one}" for one in found)
            or f"lock, id, name and icon are as they must be in {len(apps)} file(s)"
        )
        return 1 if found else 0
    budget = json.loads((ROOT / "design/nfr/nfr-design.json").read_text(encoding="utf-8"))["app_size_budget"]
    register = json.loads((ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8"))
    bad = 0
    for name in apps:
        found = problems(Path(name), budget, register) + ([] if pair else real_id_problems(Path(name)))
        for one in found:
            print(f"ERROR {name}: {one}")
        share = 100 * Path(name).stat().st_size / budget["limit_bytes"]
        print(f"{name}: {Path(name).stat().st_size:,} bytes, {share:.0f} % of the limit, {len(found)} problem(s)")
        bad += len(found)
    if pair:
        found = pair_problems(Path(apps[0]), Path(apps[1]), saved)
        print(
            "\n".join(f"ERROR {one}" for one in found)
            or "the TEST app is the real app with its own id, name, icon and ribbon"
        )
        bad += len(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
