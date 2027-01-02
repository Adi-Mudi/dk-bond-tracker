"""config/scripts/two_apps.sh: what it reads from the phone, and that it never passes without a proof (FEAT-118 XC-9 TC-50).

Here no phone runs: the lists and pages are written as Android writes them, and two_apps_phone.py plays the whole phone."""

import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from test_journeys_script import INSTALL, STANDING

SCRIPT = (Path(__file__).resolve().parents[2] / "config/scripts/two_apps.sh").read_text(encoding="utf-8")
STEPS = SCRIPT.partition("# The real id may stand on the phone of a person")[0]  # everything but the run itself
TEST, REAL = "com.dkbondtracker.app.test", "com.dkbondtracker.app"
TCP = """  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 0100007F:9C41 00000000:0000 0A 00000000:00000000 00:00000000 00000000 10085        0 1 1 0 100 0 0 10 0
   1: 00000000:9C42 00000000:0000 0A 00000000:00000000 00:00000000 00000000 10085        0 1 1 0 100 0 0 10 0
   2: 0100007F:9C43 0100007F:9C41 01 00000000:00000000 00:00000000 00000000 10085        0 1 1 0 100 0 0 10 0
   3: 0100007F:9C44 00000000:0000 0A 00000000:00000000 00:00000000 00000000 10086        0 1 1 0 100 0 0 10 0
"""
PAGE = (
    "UI hierchary dumped\n<?xml version='1.0'?><hierarchy rotation=\"0\">"
    f'<node package="{TEST}" class="android.widget.EditText" text="INE000X07011" content-desc="" focused="false" bounds="[0,100][100,200]"/>'
    f'<node package="{TEST}" class="android.widget.EditText" text="" content-desc="" focused="true" bounds="[0,300][100,400]"/>'
    f'<node package="{TEST}" class="android.widget.EditText" text="" content-desc="" focused="false" bounds="[0,500][100,600]"/>'
    f'<node package="{TEST}" class="android.view.View" text="" content-desc="Watchlist" focused="false" bounds="[0,900][100,1000]"/>'
    f'<node package="{TEST}" class="android.view.View" text="" content-desc="EXAMPLE FINANCE LIMITED&#10;Watching" focused="false" bounds="[0,700][100,800]"/>'
    f'<node package="{REAL}" class="android.view.View" text="Unlock" content-desc="" focused="false" bounds="[0,0][10,10]"/>'
    "</hierarchy>"
)


def run(folder, code):
    """The steps of the script with other ways to the phone."""
    around = {"PATH": "/usr/local/bin:/usr/bin:/bin", "DKBT_DEVICE": "emulator-5554", "TMPDIR": str(folder)}
    (folder / "phone_install.sh").write_text(INSTALL, encoding="utf-8")
    (folder / "s.sh").write_text(f"{STEPS}\nsleep() {{ :; }}\n{code}\n", encoding="utf-8")
    return subprocess.run(
        ["bash", str(folder / "s.sh"), "test.apk", "real.apk"], env=around, capture_output=True, text=True, timeout=60
    )


def test_FEAT118_XC9_TC50_only_the_open_ports_of_this_app_count(tmp_path):
    (tmp_path / "tcp").write_text(TCP, encoding="utf-8")
    phone = f"""phone() {{ if [ "$1" = cat ]; then cat {tmp_path}/tcp; else
      printf 'package:{TEST} uid:10086\\npackage:{REAL} uid:10085\\n'; fi; }}"""
    assert run(tmp_path, f'{phone}\nports_of "$REAL"; echo; ports_of "$TEST"').stdout.split() == ["40001", "40004"]


@pytest.mark.parametrize(("open_ports", "code"), [("40001 40002", 0), ("40001", 1), ("40002 40004", 1), ("", 1)])
def test_FEAT118_XC9_TC50_exactly_one_port_is_the_engine(tmp_path, open_ports, code):
    """40002 and 40004 speak TLS; the tools of a debug build open 40001 without it."""
    ways = f'ports_of() {{ echo {open_ports}; }}\nis_engine() {{ [ "$1" != 40001 ]; }}'
    ran = run(tmp_path, f'{ways}\nengine_port "$REAL"')
    assert (ran.returncode, ran.stdout.strip()) == (code, "" if code else "40002")


@pytest.mark.parametrize(
    ("app", "way", "want", "place"),
    [
        (TEST, "says", "Watchlist", "50 950"),
        (TEST, "holds", "EXAMPLE FINANCE LIMITED", "50 750"),
        (TEST, "box", "0", "50 150"),
        (TEST, "box", "focus", "50 350"),
        (TEST, "box", "2", "50 550"),
        (TEST, "says", "EXAMPLE FINANCE", ""),
        (TEST, "box", "3", ""),
        (TEST, "says", "Unlock", ""),  # another app is not read
        (REAL, "says", "Unlock", "5 5"),
        (REAL, "holds", "EXAMPLE FINANCE LIMITED", ""),
    ],
)
def test_FEAT118_XC9_TC50_a_part_of_the_page_is_found(tmp_path, app, way, want, place):
    (tmp_path / "page").write_text(PAGE, encoding="utf-8")
    ran = run(tmp_path, f'part_of {app} "$(cat {tmp_path}/page)" {way} "{want}"')
    assert (ran.returncode, ran.stdout.strip()) == (0 if place else 1, place)


@pytest.fixture
def whole(tmp_path):
    """The whole script, unchanged but for its waiting, with the phone of two_apps_phone.py behind adb."""
    tools = tmp_path / "sdk/build-tools/36"
    tools.mkdir(parents=True)
    python = f'#!/bin/bash\nexec {sys.executable} -I -S'
    for file, text in {
        tmp_path / "adb": f'{python} {Path(__file__).with_name("two_apps_phone.py")} "$@"',
        tmp_path / "openssl": "#!/bin/bash\necho BEGIN CERTIFICATE",
        tmp_path / "sleep": "#!/bin/bash",
        tools / "aapt2": '#!/bin/bash\nbasename "$3" .apk',
    }.items():
        file.write_text(f"{text}\n", encoding="utf-8")
        file.chmod(0o755)
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as engine:
        engine.writestr("journey_engine.pyc", "")
    for name in (TEST, REAL):
        with zipfile.ZipFile(tmp_path / f"{name}.apk", "w") as apk:
            apk.writestr("assets/app.zip", inner.getvalue())

    (tmp_path / "phone_install.sh").write_text(INSTALL, encoding="utf-8")

    def one(fault="", script=SCRIPT, more=None):
        (tmp_path / "s.sh").write_text(script.replace("${4:-90}", "${4:-2}"), encoding="utf-8")
        around = {
            "PATH": f"{tmp_path}:/usr/local/bin:/usr/bin:/bin",
            "ANDROID_HOME": str(tmp_path / "sdk"),
            "DKBT_DEVICE": "emulator-5554",
            "TMPDIR": str(tmp_path),
            "PHONE_STATE": str(tmp_path / "state.json"),
            "FAULT": fault,
            **(more or {}),
        }
        files = [str(tmp_path / f"{name}.apk") for name in (TEST, REAL)]
        return subprocess.run(["bash", str(tmp_path / "s.sh"), *files], env=around, capture_output=True, text=True, timeout=120)

    return one


@pytest.mark.parametrize(
    ("fault", "code", "turns", "words"),
    [
        ("", 0, 1, "passed in round 1"),
        ("android 9 asks", 0, 1, "passed in round 1"),
        ("another window asks", 1, 1, "never showed: Watchlist"),
        ("our own box asks", 1, 1, "never showed: Watchlist"),
        ("one port", 1, 1, "both apps name the same port"),
        ("foreign bond", 1, 1, "shows the bond of the other app"),
        ("foreign bond, empty page", 1, 1, "shows the bond of the other app"),
        ("empty pages", 1, 1, "gave no page with its own bond"),
        ("bond unseen", 1, 1, "never showed: EXAMPLE"),
        ("not saved", 1, 1, "never showed: All, 1 bond"),
        ("fault page", 1, 1, "never showed: Watchlist"),
        ("lone app is dead", 1, 1, "never showed: Found"),
        ("never together", 1, 1, "did not end it"),
        ("never again together", 1, 1, "did not end it"),
        ("no process", 1, 1, "no process"),
        ("another process", 1, 1, "not the process of its start"),
        ("another port", 1, 1, "another port than at its start"),
        ("another port when alone", 1, 1, "lost its port"),
        # only an end that Android itself tells may be tried again
        ("crash", 1, 1, "did not end it"),
        ("crash told", 1, 1, "did not end it"),
        ("crash, then tidied", 1, 1, "did not end it"),
        ("hangs", 1, 1, "did not end it"),
        ("another is ended", 1, 1, "did not end it"),
        ("too much used", 1, 1, "did not end it"),
        ("android once", 0, 2, "passed in round 2"),
        ("little memory once", 0, 2, "passed in round 2"),
        ("foreign bond, then ended", 1, 1, "shows the bond of the other app"),
        ("crash after an end", 1, 1, "did not end it"),
        ("android always", 1, 3, "nothing is proved"),
    ],
)
def test_FEAT118_XC9_TC50_only_a_whole_round_passes(whole, fault, code, turns, words):
    ran = whole(fault)
    assert (ran.returncode, ran.stdout.count("=== round")) == (code, turns), ran.stdout + ran.stderr
    assert words in ran.stdout + ran.stderr
    assert ("passed" in ran.stdout) == (code == 0)


@pytest.mark.parametrize("name", [TEST, REAL])
def test_FEAT118_XC9_TC50_an_app_that_is_not_installed_ends_the_run(whole, name):
    """An older app can still stand on the phone: a run that goes on would prove something about that one."""
    ran = whole(f"no {name}")
    assert ran.returncode != 0 and "INSTALL_FAILED" in ran.stdout
    assert "=== round" not in ran.stdout


@pytest.mark.parametrize(
    ("still", "before", "step", "command"),
    [
        (" push ", 0, "step 1 of 2, bringing", "push"),
        (" install ", 0, "step 2 of 2, installing", "shell pm install -r"),
        (" push ", 1, "step 1 of 2, bringing", "push"),
        (" install ", 1, "step 2 of 2, installing", "shell pm install -r"),  # GitHub, 2027-01-02, run 53315483248
    ],
)
def test_FEAT118_XC9_TC50_an_installation_that_stands_still_names_its_step(whole, tmp_path, still, before, step, command):
    """#597: the installer of Android 9 gave no answer, and nothing said where the phone stood. before: apps that went well."""
    stands = f"""here="$(dirname "$0")"; echo "$*" >> "$here/asked"
case "$*" in *"{still}"*) echo x >> "$here/tries"; [ "$(wc -l < "$here/tries")" -le {before} ] || exec {shutil.which("sleep")} 30;; esac
case "$*" in *" install "*) echo Success; exit 0;; esac
"""
    answers = STANDING.partition("\n")[2].replace('  *" install "*) exec sleep 30;;\n', "")
    faster = f'for last; do case "$last" in adb) break;; esac; shift; done; exec {shutil.which("timeout")} -k 1 1 "$@"'
    for name, words in (("adb", stands + answers), ("timeout", faster)):
        (tmp_path / name).write_text(f"#!/bin/bash\n{words}\n", encoding="utf-8")
        (tmp_path / name).chmod(0o755)
    ran = whole()
    assert ran.returncode == 124, ran.stdout + ran.stderr
    assert ran.stderr.startswith(f"the phone gave no answer in 300 seconds: adb {command}")
    assert f"the app is not installed: {step}" in ran.stderr
    for word in (
        *("MemAvailable: 1234 kB", "99% /data", "system_server answers", "the package service answers"),
        *("PackageManager: line 51\n", "PackageManager: line 250\n"),
    ):
        assert word in ran.stderr, word
    assert "PackageManager: line 50\n" not in ran.stderr, "the last 200 lines"
    assert "=== round" not in ran.stdout
    asked = (tmp_path / "asked").read_text(encoding="utf-8")
    assert asked.count(still) == before + 1, "no second try"
    assert asked.index("get-current-user") < asked.index("uninstall"), "the notes come before the script ends"


@pytest.mark.parametrize("fault", ["", "one port"])
def test_FEAT118_XC9_TC50_both_apps_are_taken_off_the_emulator_again(whole, tmp_path, fault):
    """The next step of the workflow installs an older TEST app, which Android refuses over a newer one."""
    whole(fault)
    done = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["installed"]
    assert done == [f"{what} {name}" for what in ("install", "uninstall") for name in (TEST, REAL)]


def test_FEAT118_XC9_TC50_a_phone_of_a_person_is_refused_before_anything_is_done(tmp_path):
    (tmp_path / "s.sh").write_text(SCRIPT, encoding="utf-8")
    (tmp_path / "phone_install.sh").write_text(INSTALL, encoding="utf-8")
    (tmp_path / "adb").write_text(f"#!/bin/bash\necho \"$*\" >> {tmp_path}/said\n", encoding="utf-8")
    (tmp_path / "adb").chmod(0o755)
    around = {"PATH": f"{tmp_path}:/usr/bin:/bin", "TMPDIR": str(tmp_path)}
    for device in ("RMX1801", "emulator-5554"):  # the second one only calls itself so: Android does not say it
        ran = subprocess.run(
            ["bash", str(tmp_path / "s.sh"), "a", "b"], env=around | {"DKBT_DEVICE": device}, capture_output=True, text=True, timeout=60
        )
        assert ran.returncode == 1 and "is no emulator" in ran.stderr
    asked = (tmp_path / "said").read_text(encoding="utf-8").splitlines()
    assert len(asked) == 1 and "getprop" in asked[0]


def test_FEAT118_XC9_TC50_it_works_with_release_files():
    steps = re.sub(r"(?m)#.*$", "", SCRIPT)
    assert "run-as" not in steps and "flutter" not in steps, "a release file allows neither"
    assert steps.count("logcat") == 1, "only the log of Android itself is read"
