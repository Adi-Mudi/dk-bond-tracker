"""Looks into each finished app before it goes out (design/nfr/nfr-design.json, docs/stack/stack-register.json).

  size         not larger than app_size_budget
  permissions  exactly the ones of app_permissions, each with its reason
  components   exactly the activities, services, receivers and providers of app_components
  shrunk       the Java code went through R8
  symbols      no debug symbols and no list that turns the code back into its names
  tests        no test folder of a library: nothing runs it, and Tornado's holds texts that look like keys
  lock         the id is the one of the real app, the lock page and its question to Android are in the compiled code,
               and the file is no build for tests

Usage: python3 -B config/scripts/check_built_app.py APP.apk ...     exit 1: the app must not be published
       python3 -B config/scripts/check_built_app.py --lock APP.apk ...     only the lock, also for a TEST app, before it
       goes on a phone: a TEST app with a lock is refused, and so is a build for tests with the real id. build_android.sh
       and sign_app.sh call it, so each release build shows that a TEST app of the same code has no lock.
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
DEBUGGABLE = 0x0101000F
REAL_ID, TEST_ID = "com.dkbondtracker.app", "com.dkbondtracker.app.test"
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


def lock_problems(app):
    """The TEST app opens without PIN and finger, the real app always asks (FEAT-236 XC-9).

    The rule stands in the Dart code and knows the id of the TEST app. Without the rule the compiler leaves this id out,
    so a TEST app without it has a lock. The real app is built from the same code: without the id there, the next TEST app
    would have a lock. The compiler also leaves out a lock page that no way leads to, and the question to Android when
    nobody asks it: then the real app is open to everybody. It is a quick look: a rule that the release turns round leaves no
    mark here, config/scripts/release_tests.sh and the test on the phone show that the rule works."""
    with zipfile.ZipFile(app) as files:
        parts = elements_in(files.read("AndroidManifest.xml"))
        code = {one: files.read(one) for one in files.namelist() if DART.search(one)}
        engine = files.read("assets/app.zip") if "assets/app.zip" in files.namelist() else None
    own = next((given.get("package") for element, given in parts if element == "manifest"), None)
    if own not in (REAL_ID, TEST_ID):
        return [f"the id is {own}, neither the real app nor the TEST app"]
    what = "this TEST app has a lock" if own == TEST_ID else "a TEST app of this code would have a lock"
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
    if own == TEST_ID:
        return out
    if any(given.get(DEBUGGABLE) for element, given in parts if element == "application"):
        out.append("the real id in a debug file: it is only for the lock test on an emulator")
    if engine and any("journey_engine" in one for one in zipfile.ZipFile(io.BytesIO(engine)).namelist()):
        out.append("the real id with the saved answers of the tests")
    return out


def real_id_problems(app):
    with zipfile.ZipFile(app) as files:
        parts = elements_in(files.read("AndroidManifest.xml"))
    own = next((given.get("package") for element, given in parts if element == "manifest"), None)
    return lock_problems(app) if own == REAL_ID else [f"the id is {own}, not the one of the real app"]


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
    out += compare("permission", asked, {one["name"] for one in register["app_permissions"]})
    return out + compare("part", parts, {f"{one['kind']} {one['name']}" for one in register["app_components"]})


def main(apps):
    only_the_lock = apps[:1] == ["--lock"]
    apps = apps[only_the_lock:]
    if not apps:
        print("name the apps")
        return 1
    if only_the_lock:
        found = [f"{name}: {one}" for name in apps for one in lock_problems(Path(name))]
        print("\n".join(f"ERROR {one}" for one in found) or f"the lock is as it must be in {len(apps)} file(s)")
        return 1 if found else 0
    budget = json.loads((ROOT / "design/nfr/nfr-design.json").read_text(encoding="utf-8"))["app_size_budget"]
    register = json.loads((ROOT / "docs/stack/stack-register.json").read_text(encoding="utf-8"))
    bad = 0
    for name in apps:
        found = problems(Path(name), budget, register) + real_id_problems(Path(name))
        for one in found:
            print(f"ERROR {name}: {one}")
        share = 100 * Path(name).stat().st_size / budget["limit_bytes"]
        print(f"{name}: {Path(name).stat().st_size:,} bytes, {share:.0f} % of the limit, {len(found)} problem(s)")
        bad += len(found)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
