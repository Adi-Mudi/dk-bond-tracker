"""The measuring tool of tools/scroll-look (#748, #749, #600), without a phone and without a build.

A wrong file is refused, B is our base with only the faster start taken back, and the script on the phone brings the TEST app
5212 and the same saved files back, whatever goes wrong. scroll_phone.py plays the phone. What only a real Android can show,
that no file opens the saved bonds, is proved by tools/scroll-look/prove_untouched.sh on the emulators of GitHub."""

import importlib.util
import io
import os
import re
import sqlite3
import struct
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/scroll-look"
TEST_ID, REAL_ID = "com.dkbondtracker.app.test", "com.dkbondtracker.app"
NAME, DEBUGGABLE, HAS_CODE, VERSION_CODE = 0x01010003, 0x0101000F, 0x0101000C, 0x0101021B
FASTER_START = ("bbc6fe8e9", "77ff19de6", "1b2ac0782", "2d8f3660d", "ee0ee3bda", "90ac4bb52", "c435576e4")
START = "import journey_engine\n\njourney_engine.start()\n"


def program(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), TOOL / f"{name}.py")
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


# ---- files as Android builds them, with one thing wrong ----


def chunk(kind, head, body):
    return struct.pack("<HHI", kind, 8 + len(head), 8 + len(head) + len(body)) + head + body


def manifest(elements):
    """A binary AndroidManifest.xml: (element, {number or name of the attribute: text or number})."""
    ids = [NAME, DEBUGGABLE, HAS_CODE, VERSION_CODE]
    words = [f"attribute{one}" for one in ids]

    def place(word):
        if word not in words:
            words.append(word)
        return words.index(word)

    none, body = 0xFFFFFFFF, b""
    for element, given in elements:
        rows = b""
        for key, value in given.items():
            at = ids.index(key) if key in ids else place(key)
            text = isinstance(value, str)
            number = place(value) if text else value
            rows += struct.pack("<3IHBBI", none, at, number if text else none, 8, 0, 3 if text else 16, number)
        start = struct.pack("<2I6H", none, place(element), 20, 20, len(given), 0, 0, 0)
        body += chunk(0x102, struct.pack("<2I", 1, none), start + rows)
    places, data = [], b""
    for word in words:
        places.append(len(data))
        data += bytes([len(word), len(word)]) + word.encode() + b"\0"
    data += b"\0" * (-len(data) % 4)
    head = struct.pack("<5I", len(words), 0, 0x100, 28 + 4 * len(words), 0)
    pool = chunk(1, head, struct.pack(f"<{len(words)}I", *places) + data)
    whole = pool + chunk(0x180, b"", struct.pack(f"<{len(ids)}I", *ids)) + body
    return struct.pack("<HHI", 3, 8, 8 + len(whole)) + whole


def measuring_file(path, kind, number=5212, own=TEST_ID, main=START, **wrong):
    """A.apk or B.apk, as small as the checks allow."""
    faster = kind == "A"
    dart = b"0" * 32 + b"product /journeys /data/local/tmp/bond-measure " + (b"/run/no_identity" if faster else b"")
    engine = {
        "main.py": main,
        "journey_engine.pyc": "SavedWebsites",
        "web_double.pyc": "",
        "saved_bond.json": "{}",
        "backend/src/app.pyc": "wait_for_identity" if faster else "",
        "backend/src/shared/http/identity.pyc": "wait_for_identity" if faster else "",
        "backend/src/features/sync/rating_story.pyc": "may_have_fallen" if faster else "",
    }
    parts = {
        "lib/arm64-v8a/libapp.so": dart,
        "lib/x86_64/libapp.so": dart,
        "classes.dex": b"dex run/identity.new" if faster else b"dex",
    }
    for name, content in wrong.items():
        name = {"arm": "lib/arm64-v8a/libapp.so", "java": "classes.dex"}.get(name, name)
        if name in parts:
            parts[name] = content
        else:
            engine[{"story": "backend/src/features/sync/rating_story.pyc", "engine": "journey_engine.pyc"}[name]] = content
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as files:
        for name, content in engine.items():
            if content is not None:
                files.writestr(name, content)
    with zipfile.ZipFile(path, "w") as files:
        head = [("manifest", {"package": own, VERSION_CODE: number}), ("application", {DEBUGGABLE: 0})]
        files.writestr("AndroidManifest.xml", manifest(head))
        files.writestr("assets/app.zip", packed.getvalue())
        for name, content in parts.items():
            files.writestr(name, content)
    return path


def reader_file(path, more=(), debuggable=0xFFFFFFFF, number=5212, parts=()):
    with zipfile.ZipFile(path, "w") as files:
        head = ("manifest", {"package": TEST_ID, VERSION_CODE: number})
        body = [("application", {DEBUGGABLE: debuggable, HAS_CODE: 0}), ("activity", {NAME: "android.app.Activity"})]
        files.writestr("AndroidManifest.xml", manifest([head, *body, *more]))
        for name in parts:
            files.writestr(name, "x")
    return path


def refused(kind, path):
    said = subprocess.run([sys.executable, "-I", "-B", TOOL / "check_file.py", kind, path], capture_output=True, text=True, check=False)
    assert "Traceback" not in said.stderr, said.stderr
    return said.returncode, said.stdout


def test_the_three_right_files_are_taken(tmp_path):
    for kind in "AB":
        code, said = refused(kind, measuring_file(tmp_path / f"{kind}.apk", kind))
        assert (code, said.startswith("good: ")) == (0, True), said
    code, said = refused("reader", reader_file(tmp_path / "reader.apk"))
    assert (code, said.startswith("good: ")) == (0, True), said


OLD = b"0" * 32 + b"product "
WRONG = {
    "without its own folder": ("A", {"arm": OLD + b"/data/local/tmp/bond-measure /run/no_identity"}, "no folder of its own"),
    "without its own folder, B": ("B", {"arm": OLD + b"/data/local/tmp/bond-measure"}, "no folder of its own"),
    "the number below": ("A", {"number": 5211}, "the number is 5211, not 5212"),
    "the number above": ("B", {"number": 5213}, "the number is 5213, not 5212"),
    "the real app": ("A", {"own": REAL_ID}, f"the id is {REAL_ID}"),
    "the engine of a finished app": ("A", {"main": "from backend.src import app\n"}, "can reach a website"),
    "no saved answers": ("B", {"engine": None}, "can reach a website"),
    "a slow build": ("A", {"arm": b"release /journeys /data/local/tmp/bond-measure /run/no_identity"}, "no release"),
    "B with one part of the faster start": ("B", {"story": "may_have_fallen"}, "the faster start is still in"),
    "A without one part of it": ("A", {"java": b"dex"}, "the faster start is missing in classes.dex"),
}


@pytest.mark.parametrize("name", WRONG)
def test_a_wrong_file_is_refused(tmp_path, name):
    kind, wrong, words = WRONG[name]
    code, said = refused(kind, measuring_file(tmp_path / "one.apk", kind, **wrong))
    assert code == 1
    assert words in said
    assert said.count("REFUSED") == 1, "only what is wrong is named"


def test_a_file_under_the_name_of_the_other_is_refused(tmp_path):
    fast, slow = (measuring_file(tmp_path / f"{kind}.apk", kind) for kind in "AB")
    assert "the faster start is still in" in refused("B", fast)[1]
    assert "the faster start is missing in" in refused("A", slow)[1]
    assert refused("control", fast)[0] == 1, "the file that uses the saved bonds goes on no phone"


@pytest.mark.parametrize(
    "wrong, words",
    [
        ({"parts": ["classes.dex"]}, "classes.dex could run"),
        ({"parts": ["lib/arm64-v8a/libapp.so"]}, "could run"),
        ({"more": [("uses-permission", {NAME: "android.permission.INTERNET"})]}, "asks for a permission"),
        ({"more": [("provider", {NAME: "Files"})]}, "opens more than an empty page"),
        ({"debuggable": 0}, "not debuggable"),
        ({"number": 5213}, "the number is 5213"),
    ],
)
def test_a_reader_that_could_do_something_is_refused(tmp_path, wrong, words):
    code, said = refused("reader", reader_file(tmp_path / "reader.apk", **wrong))
    assert code == 1
    assert words in said


def test_the_signature_changes_no_content_sum(tmp_path):
    one = measuring_file(tmp_path / "one.apk", "A")
    before = program("content_sum").content(one)
    with zipfile.ZipFile(one, "a") as files:
        files.writestr("META-INF/KEY.RSA", "signed")
    assert program("content_sum").content(one) == before
    assert program("content_sum").content(measuring_file(tmp_path / "two.apk", "B")) != before


# ---- the source of the two files ----


def git(*words):
    return subprocess.run(["git", *words], cwd=ROOT, capture_output=True, check=True).stdout


@pytest.fixture(scope="module")
def sources(tmp_path_factory):
    """Our base, and what prepare_scroll.py makes of it for each file."""
    base = subprocess.run([sys.executable, "-B", TOOL / "prepare_scroll.py", "base"], capture_output=True, text=True, check=True).stdout.strip()
    packed = git("archive", base, "apps", "config")
    made, around = {}, tmp_path_factory.mktemp("sources")
    subprocess.run(["git", "init", "-q", around], check=True)  # inside another repository git skips a patch without a word
    for kind in ("base", "A", "B", "control"):
        made[kind] = around / kind
        made[kind].mkdir()
        subprocess.run(["tar", "-x", "-C", made[kind]], input=packed, check=True)
        if kind != "base":
            subprocess.run([sys.executable, "-B", TOOL / "prepare_scroll.py", made[kind], kind], check=True)
    return made


def other(one, two):
    files = {file.relative_to(top) for top in (one, two) for file in top.rglob("*") if file.is_file()}
    return {str(file) for file in files if not ((one / file).is_file() and (two / file).is_file() and (one / file).read_bytes() == (two / file).read_bytes())}


NEVER_IN_THE_APP = {
    "apps/backend/tests/journey_engine.py",
    "apps/frontend/integration_test/scroll_look.dart",
    "apps/frontend/pubspec.yaml",
    "config/scripts/build_android.sh",
}


def test_a_is_our_base_and_only_the_start_of_the_test_is_new(sources):
    assert other(sources["base"], sources["A"]) == NEVER_IN_THE_APP
    assert "+5212\n" in (sources["A"] / "apps/frontend/pubspec.yaml").read_text()


def test_b_takes_back_exactly_the_product_files_of_the_faster_start(sources):
    named = set()
    for commit in FASTER_START:
        named |= set(git("show", "--name-only", "--format=", commit).decode().split())
    product = {one for one in named if not re.search(r"/(tests?|integration_test)/", one)}
    changed = other(sources["A"], sources["B"])
    assert changed - {"apps/frontend/integration_test/scroll_look.dart"} == product


def test_b_holds_no_word_of_the_faster_start_and_a_holds_all(sources):
    words = {
        "apps/backend/src/app.py": "wait_for_identity",
        "apps/backend/src/shared/http/identity.py": "wait_for_identity",
        "apps/backend/src/features/sync/rating_story.py": "may_have_fallen",
        "apps/frontend/lib/core/network/engine.dart": "/run/no_identity",
        "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/EngineIdentity.kt": "run/identity.new",
        "apps/frontend/lib/features/watchlist/presentation/state/ledger.dart": "final open = _store.alerts()",
    }
    for file, word in words.items():
        assert word in (sources["A"] / file).read_text(), file
        assert word not in (sources["B"] / file).read_text(), file


def test_both_keep_their_bonds_in_a_folder_of_their_own(sources):
    for kind, place in (("A", "${support.path}$ownFolder"), ("B", "${support.path}$ownFolder"), ("control", "${support.path}")):
        text = (sources[kind] / "apps/frontend/integration_test/scroll_look.dart").read_text()
        assert text.count(f"data = Directory('{place}');") == 1, kind
        assert text.index("if (folder != 'journeys') throw") < text.index("data = Directory("), kind


# ---- the way on the phone ----

WAYS = {  # fault: at which start, the code, what stands on the phone at the end, the words that are said
    "none": (0, 0, "app-5212", "#600: DOES THE APP START FASTER?"),
    "install": (0, 1, "app-5212", "file B could not be installed"),
    "lock": (6, 1, "app-5212", "the phone is locked during"),
    "real": (9, 1, "app-5212", "the real app is open during"),
    "crash": (7, 1, "app-5212", "the app closed at once"),
    "idle": (5, 1, "app-5212", "the app says passed and did nothing"),
    "cable": (4, 1, "A", "NOT the TEST app 5212 is on the phone. Plug the cable in"),
    "cable-back": (9, 1, "app-5212", "PROVED: the saved files of the TEST app are the same"),
    "copy": (0, 1, "app-5212", "the copy of files/bonds.db is not the same: nothing is measured"),
    "bonds": (0, 1, "app-5212", "CHANGED, the copy from before is in"),
    "secrets": (0, 1, "app-5212", "CHANGED, the copy from before is in"),
    "clock": (0, 1, "app-5212", "THE RUN IS NOT WHOLE, no number is shown"),
    "warm": (15, 0, "app-5212", "STOPPED: the phone is warm before"),
    "slow": (15, 3, "app-5212", "STOPPED: the phone slowed itself down before"),
}


def walk(work, fault, at):
    phone = work / f"phone-{fault}"
    env = os.environ | {"INVENTED": str(phone), "FAULT": fault, "FAULT_AT": str(at), "PATH": f"{work}/bin:{os.environ['PATH']}"}
    words = ["bash", TOOL / "scroll-look.sh", "invented", work / "files", work / f"run-{fault}"]
    return subprocess.run(words, env=env, capture_output=True, text=True, timeout=900, check=False)


@pytest.fixture(scope="module")
def ways(tmp_path_factory):
    """Every way at the same time, each with a phone of its own."""
    work = tmp_path_factory.mktemp("ways")
    files = work / "files"
    files.mkdir()
    for kind in "AB":
        measuring_file(files / f"{kind}.apk", kind)
    reader_file(files / "reader.apk")
    (files / "app-5212.apk").write_text("the TEST app of today")
    for size in (12, 100):
        with sqlite3.connect(files / f"bonds-{size}.db") as conn:
            conn.execute("CREATE TABLE bond_position (id)")
            conn.executemany("INSERT INTO bond_position VALUES (?)", [(n,) for n in range(size)])
        conn.close()
    (work / "bin").mkdir()
    adb = work / "bin/adb"
    adb.write_text(f'#!/bin/sh\nexec "{sys.executable}" -S -E -B "{Path(__file__).with_name("scroll_phone.py")}" "$@"\n')
    adb.chmod(0o755)
    for fault in WAYS:
        saved = work / f"phone-{fault}/files"
        saved.mkdir(parents=True)
        (saved.parent / "installed.apk").write_bytes((files / "app-5212.apk").read_bytes())
        for name in ("bonds.db", "bonds.db-wal", "bonds.before-v8.db"):  # no -shm: a stopped app can leave none
            (saved / name).write_text(f"database 8: {name}")
    with ThreadPoolExecutor(len(WAYS)) as all_ways:
        said = {fault: all_ways.submit(walk, work, fault, at) for fault, (at, *_) in WAYS.items()}
    return work, {fault: one.result() for fault, one in said.items()}


@pytest.mark.parametrize("fault", WAYS)
def test_the_test_app_comes_back_and_numbers_stand_only_in_a_whole_run(ways, fault):
    work, results = ways
    _, code, on_the_phone, words = WAYS[fault]
    ran = results[fault]
    said = ran.stdout + ran.stderr
    assert words in said, said[-3000:]
    assert ran.returncode == code, said[-3000:]
    installed = (work / f"phone-{fault}/installed.apk").read_bytes()
    assert installed == (work / f"files/{on_the_phone}.apk").read_bytes()
    assert ("milliseconds (lowest to highest" in said) == (fault in ("none", "warm", "bonds", "secrets"))


def test_the_saved_files_are_copied_before_a_measuring_file_is_installed(ways):
    work, _ = ways
    copies = list((work / "run-none").glob("copy-*"))
    assert len(copies) == 1
    for name in ("bonds.db", "bonds.db-wal", "bonds.before-v8.db"):
        assert (copies[0] / name).read_text() == f"database 8: {name}"
    asked = (work / "phone-none/asked.txt").read_text().splitlines()
    put = [one.rsplit("/", 1)[1] for one in asked if one.startswith("install")]
    assert put == ["reader.apk", "A.apk", "B.apk", "B.apk", "A.apk", "reader.apk", "app-5212.apk"]
    last_read = max(n for n, one in enumerate(asked) if one.startswith("exec-out"))
    assert last_read < next(n for n, one in enumerate(asked) if one.endswith("/A.apk"))


def test_nothing_is_uninstalled_or_cleared_and_the_real_app_is_only_looked_at(ways):
    work, _ = ways
    logs = list(work.glob("phone-*/asked.txt"))
    assert len(logs) == len(WAYS), "every invented phone wrote down what it was asked"
    for asked in logs:
        for line in asked.read_text().splitlines():
            assert not re.search(r"uninstall|pm clear|input |reboot|locksettings", line), line
            if re.search(r"com\.dkbondtracker\.app(?![.\w/])", line.replace(f"{TEST_ID}/{REAL_ID}", "")):
                assert line.startswith((f"shell dumpsys package {REAL_ID}", f"shell pidof {REAL_ID}")), line


def test_the_start_is_judged_by_the_rule_that_stood_before(ways):
    said = ways[1]["none"].stdout
    assert said.count("ANSWER: yes, A needs -") == 2, "A is faster with 12 and with 100 bonds"
    assert said.count("#749: DOES THE FIRST CARD COME LATER WITH 100 BONDS? File") == 2
    assert "the engine reads the list (+264 ms)" in said
    assert "graphics chip: speed now, MHz: bad" in said, "the one cause that the invented phone has"


def test_a_warm_phone_stops_the_visit_and_the_visit_is_done_again(ways):
    run = ways[0] / "run-warm"
    assert len(list(run.glob("stopped-2-*"))) == 1
    assert not list(run.glob("stopped-2-*/whole.txt"))
    assert [(run / f"visit-{nr}/whole.txt").read_text() for nr in range(1, 5)] == [f"visit {nr}\n" for nr in range(1, 5)]


def test_a_phone_that_stays_slow_keeps_the_whole_visits_for_later(ways):
    work, results = ways
    assert "Missing visits: 2 3 4" in results["slow"].stdout
    first = (work / "run-slow/visit-1/whole.txt").stat().st_mtime_ns
    words = ["bash", TOOL / "scroll-look.sh", "invented", work / "files", work / "run-slow"]
    env = os.environ | {"INVENTED": str(work / "phone-slow"), "PATH": f"{work}/bin:{os.environ['PATH']}"}
    later = subprocess.run(words, env=env, capture_output=True, text=True, timeout=900, check=False)
    assert later.returncode == 0, later.stdout[-3000:]
    assert "visits to do: 2 3 4" in later.stdout
    assert (work / "run-slow/visit-1/whole.txt").stat().st_mtime_ns == first


def test_the_rules_of_the_judge():
    judge = program("judge-scroll")
    assert judge.BAD == 30.0
    assert judge.apart([1, 2], [3, 4])
    assert not judge.apart([1, 3], [3, 4]), "one shared value, and it is no cause"
    yes, no, unread = judge.split([{"phone": {"heat": 40, "gpu": None}}], [{"phone": {"heat": 40, "gpu": 3}}], "phone")
    assert (yes, [one[0] for one in no], unread) == ([], ["heat"], ["gpu"])


# ---- the files and the commit they were built from ----


def test_a_file_names_the_commit_that_built_it(sources, tmp_path):
    here = git("rev-parse", "HEAD").decode().strip()
    for kind in "AB":
        assert f'BUILT_BY = "{here}"' in (sources[kind] / "apps/backend/tests/journey_engine.py").read_text()
    named = measuring_file(tmp_path / "A.apk", "A", engine=f"SavedWebsites built by {here}")
    assert f"built by {here}" in refused("A", named)[1]


LINE = 'if [ "$#" = 1 ]; then bash tools/scroll-look/on_github.sh; fi   # #748 temporary\n'


@pytest.mark.parametrize(
    "later, code",
    [
        ({"config/scripts/journeys.sh": "one\ntwo\n"}, 0),
        ({"config/scripts/journeys.sh": "one\n" + LINE + "two\n"}, 1),
        ({"config/scripts/journeys.sh": "one\n"}, 1),
        ({"config/scripts/journeys.sh": "one\ntwo\n", "apps/more.py": "x\n"}, 1),
        ({"config/scripts/journeys.sh": "one\ntwo\n", "tools/scroll-look/check_file.py": "x\n"}, 1),
    ],
)
def test_the_final_tree_differs_from_the_built_one_only_by_the_temporary_line(tmp_path, later, code):
    def own(*words):
        name = ["-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "core.hooksPath=/dev/null"]
        return subprocess.run(["git", *name, *words], cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

    def kept(files):
        for name, text in files.items():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(text)
        own("add", "-A")
        own("commit", "-q", "--allow-empty", "-m", "one")
        return own("rev-parse", "HEAD")

    own("init", "-q")
    built = kept({"config/scripts/journeys.sh": "one\n" + LINE + "two\n"})
    final = kept(later)
    ran = subprocess.run([sys.executable, "-B", TOOL / "same_tree.py", built, final], cwd=tmp_path, capture_output=True, text=True, check=False)
    assert (ran.returncode, "Traceback" in ran.stderr) == (code, False), ran.stdout + ran.stderr


# ---- the reader file and the proof, with invented tools of Android ----


def build_reader(tmp_path, key):
    """build_reader.sh with an aapt2 and an apksigner that write down what they are given."""
    tools = tmp_path / "sdk/build-tools/36.0.0"
    tools.mkdir(parents=True)
    for name, makes in (("aapt2", 'for new; do :; done; echo reader > "$new"'), ("apksigner", ":")):
        (tools / name).write_text(f'#!/bin/sh\necho "{name} $*" >> "{tmp_path}/asked.txt"\n{makes}\n')
        (tools / name).chmod(0o755)
    (tmp_path / "key").mkdir()
    if key:
        (tmp_path / "key/debug.keystore").write_text("a key that is thrown away")
    numbers = tmp_path / "checkout/apps/frontend/android/gradle/libs.versions.toml"
    numbers.parent.mkdir(parents=True)
    numbers.write_text('compileSdk = "36"\ntargetSdk = "35"\nminSdk = "28"\n')
    home = tmp_path / "home/.android"  # a key of somebody else, which must never be taken
    home.mkdir(parents=True)
    (home / "debug.keystore").write_text("the key of a person")
    env = os.environ | {"ANDROID_HOME": str(tmp_path / "sdk"), "HOME": str(tmp_path / "home")}
    words = ["bash", TOOL / "build_reader.sh", tmp_path / "key", tmp_path / "checkout", tmp_path / "reader.apk"]
    ran = subprocess.run(words, env=env, capture_output=True, text=True, check=False)
    asked = tmp_path / "asked.txt"
    return ran, asked.read_text().splitlines() if asked.is_file() else []


def test_the_reader_is_signed_with_the_key_that_gradle_made_for_a_and_b(tmp_path):
    ran, (link, sign) = build_reader(tmp_path, key=True)
    assert ran.returncode == 0, ran.stderr
    assert f"--ks {tmp_path}/key/debug.keystore" in sign
    assert "--min-sdk-version 28 --target-sdk-version 35 --version-code 5212" in link
    assert f"--version-name {git('rev-parse', 'HEAD').decode().strip()}" in link


def test_without_this_key_no_reader_is_made_and_no_other_key_is_taken(tmp_path):
    ran, asked = build_reader(tmp_path, key=False)
    assert (ran.returncode, asked) == (1, [])
    assert "Gradle left no debug key" in ran.stderr


def test_gradle_makes_its_key_in_the_folder_that_the_reader_takes_it_from():
    words = (TOOL / "build_scroll.sh").read_text()
    made = words.index('export ANDROID_USER_HOME="$KEY"')
    assert made < words.index('"$WORK/config/scripts/build_android.sh" journeys') < words.index('build_reader.sh" "$KEY"')


@pytest.mark.parametrize("device, answer", [("1dffcaf1", "1"), ("emulator-5554", "")])
def test_the_proof_runs_on_no_phone_of_a_person(tmp_path, device, answer):
    """Neither by the name of the device nor by what it says about itself."""
    adb = tmp_path / "adb"
    adb.write_text(f'#!/bin/sh\necho "$*" >> "{tmp_path}/asked.txt"\necho "{answer}"\n')
    adb.chmod(0o755)
    env = os.environ | {"DKBT_DEVICE": device, "PATH": f"{tmp_path}:{os.environ['PATH']}"}
    ran = subprocess.run(["bash", TOOL / "prove_untouched.sh", tmp_path, tmp_path], env=env, capture_output=True, text=True, check=False)
    assert ran.returncode == 1
    assert "is no emulator" in ran.stderr
    asked = tmp_path / "asked.txt"
    assert not re.search("install|push|su 0|reboot", asked.read_text() if asked.is_file() else "")


def test_all_programs_use_the_same_folder_for_the_words_and_it_is_not_on_sdcard():
    """Since Android 11 an app may not read on /sdcard what the computer wrote there."""
    names = ("prepare_scroll.py", "check_file.py", "prove_untouched.sh", "scroll-look.sh")
    for name in names:
        words = (TOOL / name).read_text()
        assert "/data/local/tmp/bond-measure" in words, name
        assert "start-times" not in words, name
