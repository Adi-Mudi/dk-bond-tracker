# traces: FEAT-236, SEC-02
"""config/scripts/build_android.sh runs here whole, with small stand-ins for Flutter, Java and the packer.

The real build needs the Android SDK and 20 minutes; what the script does before and after it needs neither."""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "config/scripts"
OUT = "apps/frontend/build/app/outputs/flutter-apk"
# gradle.lockfile names the parts of both processors, so Gradle refuses a release for one of them (GitHub run 53244433621).
# It names its files as Flutter 3.47.9 does: app-<processor>-<flavour>-<kind>.apk, and it needs a flavour when Gradle has some.
FLUTTER = """case "$*" in
  *--version*) echo '"frameworkVersion": "1.2.3"';;
  "build apk"*)
    echo "$*" >> calls; out=build/app/outputs/flutter-apk; mkdir -p "$out"
    flavour=""; if [[ "$*" =~ --flavor\\ ([a-z]+) ]]; then flavour="${BASH_REMATCH[1]}-"; fi
    if grep -q productFlavors android/app/build.gradle.kts; then [ -n "$flavour" ] || exit 1; else [ -z "$flavour" ] || exit 1; fi
    if [[ "$*" == *--release* ]] && [[ "$*" != *"--target-platform android-arm64,android-x64 "* ]]; then
      echo "Did not resolve 'io.flutter:arm64_v8a_release' which is part of the dependency lock state"; exit 1; fi
    kind=debug; [[ "$*" != *--release* ]] || kind=release; [[ "$*" != *--profile* ]] || kind=profile
    if [[ "$*" == *--split-per-abi* ]]; then
      all=(); [[ "$*" != *android-arm64* ]] || all+=(arm64-v8a); [[ "$*" != *android-x64* ]] || all+=(x86_64)
    for one in "${all[@]}"; do echo "$flavour$kind" > "$out/app-$one-$flavour$kind.apk"; done
    else echo "$flavour$kind" > "$out/app-$flavour$kind.apk"; fi;;
esac"""


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/bash\n{text}\n", encoding="utf-8")
    path.chmod(0o755)


@pytest.fixture
def source(tmp_path):
    """An older source: it has today's build script and no check_built_app.py."""
    root = tmp_path / "source"
    scripts, app = root / "config/scripts", root / "apps/frontend"
    scripts.mkdir(parents=True)
    shutil.copy(SCRIPTS / "build_android.sh", scripts)
    (scripts / "compile_engine.py").write_text("", encoding="utf-8")
    (scripts / "pack_engine.py").write_text(
        "import pathlib, sys\nif sys.argv[1] == 'pack':\n"
        "    made = pathlib.Path(sys.argv[2]); made.mkdir(parents=True, exist_ok=True); (made / 'main.py').touch()\n"
        "print('PACKER', *[pathlib.Path(one).name for one in sys.argv[1:]])\n",
        encoding="utf-8",
    )
    program(tmp_path / "bin/flutter", FLUTTER)
    program(tmp_path / "bin/dart", "exit 0")
    program(tmp_path / "java/bin/java", "echo 'openjdk version \"21.0.1\"' >&2")
    program(app / "build/build_python_3.13.1/python/bin/python3", "exit 0")
    plugins = (
        app
        / "android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java"
    )
    plugins.parent.mkdir(parents=True)
    plugins.touch()
    (app / "android/app/build.gradle.kts").write_text(
        "productFlavors {}\n", encoding="utf-8"
    )
    (app / "lib").mkdir()
    (app / "lib/main.dart").write_text("// the app\n", encoding="utf-8")
    (app / ".flutter-version").write_text("1.2.3", encoding="utf-8")
    (app / "pubspec.yaml").write_text("version: 1.0.0+1\n", encoding="utf-8")
    (app / "pubspec.lock").touch()
    (root / "apps/backend").mkdir()
    (root / "apps/backend/requirements-android.lock").touch()
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "python").write_text("x", encoding="utf-8")
    (root / "apps/backend/python-android.sha256").write_text(
        f"{hashlib.sha256(b'x').hexdigest()}  python\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    who = [
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.invalid",
        "-c",
        "core.hooksPath=/dev/null",
    ]
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(root), *who, "commit", "-q", "-m", "x"], check=True
    )
    return root


def build(source, *words, **more):
    here = source.parent
    env = {
        "PATH": f"{here / 'bin'}:{os.environ['PATH']}",
        "HOME": str(here),
        "JAVA_HOME": str(here / "java"),
        "FLET_CACHE_DIR": str(here / "cache"),
        **more,
    }
    script = str(source / "config/scripts/build_android.sh")
    return subprocess.run(
        ["bash", script, *words],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def look(source, answer):
    """check_built_app.py of today's source: it writes down what it was asked and gives this answer."""
    (source / "config/scripts/check_built_app.py").write_text(
        f"import sys\nprint('LOOKED', *sys.argv[1:])\nsys.exit({answer})\n",
        encoding="utf-8",
    )


def journeys(source, code):
    (source / "config/scripts/journeys.sh").write_text(
        f"ls {OUT.removeprefix('apps/frontend/')}\nexit {code}\n", encoding="utf-8"
    )


def test_FEAT236_XC9_TC44_the_older_app_is_built_without_the_look_of_today(source):
    """update_test.sh puts today's script into the older source, which has no check_built_app.py. The test with PIN and finger
    comes after this build, so it never ran."""
    (source / "apps/frontend/android/app/build.gradle.kts").write_text(
        "// no flavour yet\n", encoding="utf-8"
    )
    engine = source / "engine-older"
    engine.mkdir()
    (engine / "main.py").touch()
    done = build(
        source,
        "journeys",
        str(engine),
        DKBT_JOURNEYS_FOR="phone",
        DKBT_JOURNEYS_PROCESSOR="android-x64",
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert (source / OUT / "app-debug.apk").is_file()


@pytest.mark.parametrize("words", [["journeys"], ["release"], ["test"], ["debug"]])
def test_FEAT236_XC9_TC44_our_own_app_is_always_looked_at(source, words):
    look(source, 0)
    done = build(source, *words, DKBT_JOURNEYS_FOR="phone")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "LOOKED --lock" in done.stdout
    look(source, 1)
    assert build(source, *words, DKBT_JOURNEYS_FOR="phone").returncode != 0
    assert not (source / OUT).exists(), "a refused app is not left behind"


def test_FEAT236_XC9_TC45_the_app_with_the_real_id_is_gone_after_a_failure(source):
    look(source, 0)
    journeys(source, 1)
    done = build(source, "journeys", DKBT_DEVICE="emulator-5554")
    assert done.returncode == 1
    assert "real-id.apk" in done.stdout, "it was there for the journeys"
    assert not (source / OUT / "real-id.apk").exists()


def test_FEAT236_XC9_TC45_after_green_journeys_it_waits_for_the_finger_test(source):
    """update_test.sh needs it for the finger test, and deletes it at its own end, also after a failure."""
    look(source, 0)
    journeys(source, 0)
    assert build(source, "journeys", DKBT_DEVICE="emulator-5554").returncode == 0
    real = source / OUT / "real-id.apk"
    assert real.is_file()
    asked = [
        "bash",
        str(SCRIPTS / "update_test.sh"),
        str(ROOT),
        str(source / OUT / "app-debug.apk"),
    ]
    assert (
        subprocess.run(asked, capture_output=True, timeout=60, check=False).returncode
        == 1
    )
    assert not real.exists()


@pytest.mark.parametrize(
    "mode, made",
    [
        ("release", "real-release"),
        ("test", "trial-release"),
        ("debug", "dev-debug"),
        ("journeys", "trial-debug"),
    ],
)
def test_FEAT236_XC10_TC51_each_word_builds_its_app_and_changes_no_code(
    source, mode, made
):
    """The files of the real app keep their names: app-release.yml, sign_app.sh and make_notice.py know them by these."""
    look(source, 0)
    done = build(source, mode, DKBT_JOURNEYS_FOR="phone")
    assert done.returncode == 0, done.stdout + done.stderr
    names = (
        ["app-debug.apk"]
        if mode == "journeys"
        else [f"app-arm64-v8a-{mode}.apk", f"app-x86_64-{mode}.apk"]
    )
    files = {
        one.name: one.read_text(encoding="utf-8").strip()
        for one in (source / OUT).glob("*.apk")
    }
    assert files == dict.fromkeys(names, made)
    calls = (source / "apps/frontend/calls").read_text(encoding="utf-8").splitlines()
    assert len(calls) == 1 and f"--flavor {made.partition('-')[0]} " in calls[0]
    changed = subprocess.run(
        ["git", "-C", str(source), "status", "--porcelain", "--untracked-files=no"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert not [
        line
        for line in changed.stdout.splitlines()
        if "/lib/" in line or "/android/" in line
    ]


def test_FEAT236_XC10_TC51_the_real_app_and_the_test_app_stand_side_by_side(source):
    look(source, 0)
    for mode in ("release", "test"):
        assert build(source, mode).returncode == 0
    assert sorted(one.name for one in (source / OUT).glob("app-arm64-v8a-*.apk")) == [
        "app-arm64-v8a-release.apk",
        "app-arm64-v8a-test.apk",
    ]
    assert len(list((source / OUT).glob("app-*-release.apk"))) == 2, (
        "the release never takes a TEST app with it"
    )


def test_FEAT236_XC9_TC44_on_the_emulator_the_real_id_stands_beside_the_test_app(
    source,
):
    look(source, 0)
    journeys(source, 0)
    assert build(source, "journeys", DKBT_DEVICE="emulator-5554").returncode == 0
    files = {
        one.name: one.read_text(encoding="utf-8").strip()
        for one in (source / OUT).glob("*.apk")
    }
    assert files == {
        "real-id.apk": "real-debug",
        "app-debug.apk": "trial-debug",
        "app-x86_64-release-saved.apk": "real-release",
        "app-x86_64-test-saved.apk": "trial-release",
    }
    assert build(source, "journeys", DKBT_DEVICE="a-phone").returncode == 1, (
        "never for the phone of a person"
    )


@pytest.mark.parametrize("mode", ["release", "test", "debug", "journeys"])
def test_FEAT236_XC10_TC52_each_finished_file_is_asked_for_the_id_of_its_word(
    source, mode
):
    """A release file with the id of the TEST app was taken for a good TEST app: nobody had said which app it must be."""
    look(source, 0)
    done = build(source, mode, DKBT_JOURNEYS_FOR="phone")
    assert f"LOOKED --lock --as {mode} " in done.stdout


def test_FEAT236_XC10_TC52_the_real_id_for_the_emulator_is_looked_at_too(source):
    look(source, 0)
    journeys(source, 0)
    done = build(source, "journeys", DKBT_DEVICE="emulator-5554")
    for word in ("journeys", "real-id", "release-saved", "test-saved"):
        assert f"LOOKED --lock --as {word} " in done.stdout


@pytest.mark.parametrize("mode", ["release", "test"])
def test_FEAT236_XC10_TC53_finished_files_for_the_emulator(source, mode):
    """One processor and the saved answers of the journeys: a finished app that asks no real website. It has a name of its
    own, so no release takes it."""
    look(source, 0)
    more = {"DKBT_PROCESSORS": "android-x64", "DKBT_SAVED_ANSWERS": "1"}
    done = build(source, mode, **more)
    assert done.returncode == 0, done.stdout + done.stderr
    assert [one.name for one in (source / OUT).glob("*.apk")] == [
        f"app-x86_64-{mode}-saved.apk"
    ]
    assert "PACKER pack engine-journeys journeys" in done.stdout
    assert f"PACKER check journeys app-x86_64-{mode}-saved.apk" in done.stdout


def test_FEAT236_XC10_TC53_one_processor_without_saved_answers(source):
    look(source, 0)
    done = build(source, "release", DKBT_PROCESSORS="android-x64")
    assert done.returncode == 0, done.stdout + done.stderr
    names = [one.name for one in (source / OUT).glob("*.apk")]
    assert names == ["app-x86_64-release.apk"]
    assert "PACKER pack engine\n" in done.stdout


@pytest.mark.parametrize(
    "mode, more",
    [
        ("debug", {"DKBT_SAVED_ANSWERS": "1"}),
        ("release", {"DKBT_PROCESSORS": "android-arm"}),
    ],
)
def test_FEAT236_XC10_TC53_a_wrong_choice_builds_nothing(source, mode, more):
    look(source, 0)
    assert build(source, mode, **more).returncode == 1
    assert not (source / OUT).exists()


def test_FEAT236_XC9_TC54_the_finished_files_are_started_on_the_emulator(source):
    """The fault of TEST app 5210, a lock only in the release, leaves no mark in the file: only its start shows it."""
    look(source, 0)
    (source / "config/scripts/journeys.sh").write_text(
        """echo "PHONE $(basename "$1") ${2:-} $(basename "${3:-}")"\n""",
        encoding="utf-8",
    )
    done = build(source, "journeys", DKBT_DEVICE="emulator-5554")
    assert done.returncode == 0, done.stdout + done.stderr
    pair = "LOOKED --pair --saved build/app/outputs/flutter-apk/app-x86_64-release-saved.apk build/app/outputs/flutter-apk/app-x86_64-test-saved.apk"
    assert done.stdout.index(pair) < done.stdout.index(
        "PHONE app-x86_64-test-saved.apk finished"
    ), "first both files are compared, then they are started"
    started = [one for one in done.stdout.splitlines() if one.startswith("PHONE")]
    assert [one.split()[1:] for one in started] == [
        ["app-debug.apk"],
        ["app-x86_64-test-saved.apk", "finished", "app-x86_64-release-saved.apk"],
    ]


def test_the_finished_files_are_the_short_part_of_the_phone_tests(source):
    """journey-tests.yml runs them first (#705). Who runs the journeys alone still gets both; only a run that says so leaves
    them out, and then the other part must have run before."""
    look(source, 0)
    (source / "config/scripts/journeys.sh").write_text(
        'echo "PHONE $(basename "$1") ${2:-}"\n', encoding="utf-8"
    )
    emulator = {"DKBT_DEVICE": "emulator-5554"}
    short = build(source, "finished", **emulator)
    assert short.returncode == 0, short.stdout + short.stderr
    assert "LOOKED --pair --saved " in short.stdout
    assert [one for one in short.stdout.splitlines() if one.startswith("PHONE")] == [
        "PHONE app-x86_64-test-saved.apk finished"
    ]
    long = build(source, "journeys", **emulator, DKBT_FINISHED_APPS="before")
    assert long.returncode == 0, long.stdout + long.stderr
    assert [
        one.strip() for one in long.stdout.splitlines() if one.startswith("PHONE")
    ] == ["PHONE app-debug.apk"]
    assert "the finished apps were started before" in long.stdout


@pytest.mark.parametrize("device", ["", "R5CT10"])
def test_the_finished_files_never_start_on_the_phone_of_a_person(source, device):
    look(source, 0)
    done = build(source, "finished", DKBT_DEVICE=device)
    assert done.returncode == 1 and "only on an emulator" in done.stdout
    assert not (source / OUT).exists()
