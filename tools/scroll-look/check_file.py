"""check_file.py <A|B|control|reader> <apk> ...: may this file go on the phone of the Developer? Code 1 and the reasons, when not.

A       our base with the faster start
B       the same without it
reader  only to copy the saved files of the TEST app; it holds nothing that could run
control is no file for a phone: it uses the saved bonds on purpose, so it must always be refused

A and B are the TEST app, number 5212, a release, with the saved answers in place of the websites and their own folder
files/journeys. What a compiled file cannot show: the seventh part of the faster start (bonds and alerts asked at once,
2d8f3660d) leaves no word in it; tests/integration/test_scroll_look.py proves it in the source of B."""

import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))
import check_built_app as look
import pack_engine

COMMIT = re.compile(rb"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")
NUMBER = 5212  # the TEST app on the phone; Android refuses it over a higher one
VERSION_CODE, VERSION_NAME, HAS_CODE = 0x0101021B, 0x0101021C, 0x0101000C
PROCESSORS = {"arm64-v8a", "x86_64"}
OWN_FOLDER = (b"/journeys", b"/data/local/tmp/bond-measure")  # the compiler leaves both out when the folder is not its own
FASTER = {  # where: the word that only the faster start has
    "backend/src/shared/http/identity.pyc": b"wait_for_identity",
    "backend/src/app.pyc": b"wait_for_identity",
    "backend/src/features/sync/rating_story.pyc": b"may_have_fallen",
    "libapp.so": b"/run/no_identity",
    "classes.dex": b"run/identity.new",
}


def parts_of(apk):
    """{name: content} of the parts that the checks read, and the manifest."""
    with zipfile.ZipFile(apk) as files:
        names = files.namelist()
        manifest = look.elements_in(files.read("AndroidManifest.xml"))
        code = {one: files.read(one) for one in names if one.endswith("/libapp.so") or look.DEX.fullmatch(one)}
        engine = {}
        if "assets/app.zip" in names:
            inside = zipfile.ZipFile(io.BytesIO(files.read("assets/app.zip")))
            engine = {one: inside.read(one) for one in inside.namelist()}
        slow = look.profile_problems(files)
    return names, manifest, code, engine, slow


def same_for_all(manifest):
    own = look.own_id(manifest)
    number = next((given.get(VERSION_CODE) for element, given in manifest if element == "manifest"), None)
    out = [] if own == look.TEST_ID else [f"the id is {own}, not {look.TEST_ID}"]
    return out + ([] if number == NUMBER else [f"the number is {number}, not {NUMBER}"])


def website_problems(engine):
    """The engine starts only with the saved answers; without them it would ask the websites."""
    missing = [one for one in ("journey_engine.pyc", "web_double.pyc", "saved_bond.json") if one not in engine]
    if missing or engine.get("main.py", b"").decode("utf-8", "replace") != pack_engine.START:
        return ["it can reach a website: its engine does not start with the saved answers"]
    return []


def start_problems(kind, code, engine):
    dart = [one for one in code if one.endswith("/libapp.so")]
    java = b"".join(code[one] for one in code if one not in dart)
    out = []
    for where, word in FASTER.items():
        if where == "libapp.so":
            held = [word in code[one] for one in dart]
        else:
            held = [word in (java if where == "classes.dex" else engine.get(where, b""))]
        if kind == "A" and not all(held):
            out.append(f"the faster start is missing in {where}")
        if kind == "B" and any(held):
            out.append(f"the faster start is still in {where}")
    return out


def app_problems(kind, names, manifest, code, engine, slow):
    out = same_for_all(manifest) + website_problems(engine) + slow
    if look.is_debug(manifest):
        out.append("it is a debug file")
    dart = {one: code[one] for one in code if one.endswith("/libapp.so")}
    if {one.split("/")[1] for one in dart} != PROCESSORS:
        out.append(f"it is not for the processors {' and '.join(sorted(PROCESSORS))}")
    for one, words in dart.items():
        if not all(word in words for word in OWN_FOLDER):
            out.append(f"{one} has no folder of its own: it would open the saved bonds of the TEST app")
    return out + start_problems(kind, code, engine)


def reader_problems(names, manifest, *_):
    out = same_for_all(manifest)
    if not look.is_debug(manifest):
        out.append("Android lets nobody read with it: it is not debuggable")
    if [given.get(HAS_CODE) for element, given in manifest if element == "application"] != [0]:
        out.append("it does not say that it has no code")
    runs = [one for one in names if look.DEX.fullmatch(one) or one.startswith(("lib/", "assets/"))]
    out += [f"{one} could run or be read: the reader holds nothing" for one in runs]
    named = [(element, given[look.NAME]) for element, given in manifest if look.NAME in given]
    out += [f"it asks for a permission: {name}" for element, name in named if element.startswith("uses-perm")]
    opens = [name for element, name in named if element in ("activity", "service", "receiver", "provider")]
    return out + ([] if opens == ["android.app.Activity"] else [f"it opens more than an empty page: {', '.join(opens)}"])


def built_by(apk):
    """The commit that stands in the file: in the engine of A and B, in the version name of the reader."""
    _, manifest, _, engine, _ = parts_of(apk)
    version = next((str(given.get(VERSION_NAME, "")) for element, given in manifest if element == "manifest"), "")
    found = COMMIT.search(engine.get("journey_engine.pyc", b"")) or COMMIT.search(version.encode())
    return found[0].decode() if found else "no commit named"


def problems(kind, apk):
    parts = parts_of(apk)
    if kind == "reader":
        return reader_problems(*parts)
    if kind not in ("A", "B"):
        return [f"{kind} is no file for a phone"]
    return app_problems(kind, *parts)


def main(kind, apks):
    bad = 0
    for apk in apks:
        found = problems(kind, Path(apk))
        print(*[f"REFUSED {apk}: {one}" for one in found] or [f"good: {apk} is file {kind}, number {NUMBER}, built by {built_by(apk)}"], sep="\n")
        bad += len(found)
    return 1 if bad or not apks else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
