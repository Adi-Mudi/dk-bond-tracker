"""config/scripts/two_apps.sh: what it reads from the phone, and that it never passes without a proof (FEAT-118 XC-9 TC-50).

Here no phone runs: the lists and pages are written as Android writes them, and the steps on the page are left out."""

import re
import subprocess
from pathlib import Path

import pytest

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
    f'<node package="{TEST}" class="android.view.View" text="" content-desc="Watchlist&#10;Tab 2 of 5" focused="false" bounds="[0,900][100,1000]"/>'
    f'<node package="{TEST}" class="android.view.View" text="" content-desc="EXAMPLE FINANCE LIMITED, 1 bond" focused="false" bounds="[0,700][100,800]"/>'
    f'<node package="{REAL}" class="android.view.View" text="Unlock" content-desc="" focused="false" bounds="[0,0][10,10]"/>'
    "</hierarchy>"
)


def run(folder, code):
    """The steps of the script with other ways to the phone."""
    around = {"PATH": "/usr/local/bin:/usr/bin:/bin", "DKBT_DEVICE": "emulator-5554", "TMPDIR": str(folder)}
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


PHONE = """
phone() {{ :; }}
front() {{ :; }}; tap() {{ :; }}; save() {{ :; }}; fetch() {{ :; }}; only_own() {{ {only_own}; }}
echo 0 > "$TMPDIR/asked"
process_of() {{ local n; n=$(($(cat "$TMPDIR/asked") + 1)); echo "$n" > "$TMPDIR/asked"; {process}; }}
engine_port() {{ {port}; }}
rounds
"""
GOOD = {
    "only_own": ":",
    "process": 'if [ "$1" = "$TEST" ]; then echo 11; else echo 22; fi',
    "port": 'if [ "$1" = "$TEST" ]; then echo 40001; else echo 40002; fi',
}


@pytest.mark.parametrize(
    ("fault", "code", "turns", "words"),
    [
        ({}, 0, 1, "passed in round 1"),
        ({"port": "echo 5000"}, 1, 1, "both apps name the same port"),
        ({"port": 'if [ "$1" = "$TEST" ]; then echo 1; else stop "no engine port"; fi'}, 1, 1, "no engine port"),
        ({"only_own": "false"}, 1, 1, "the two apps do not run together"),
        ({"only_own": 'stop "shows the bond of the other app"'}, 1, 1, "the bond of the other app"),
        ({"process": 'echo "$n"'}, 1, 3, "nothing is proved"),  # each look finds another process
    ],
)
def test_FEAT118_XC9_TC50_only_a_whole_round_passes(tmp_path, fault, code, turns, words):
    ran = run(tmp_path, PHONE.format(**(GOOD | fault)))
    assert (ran.returncode, ran.stdout.count("=== round")) == (code, turns), ran.stderr
    assert words in ran.stdout + ran.stderr
    assert ("passed" in ran.stdout) == (code == 0)


def test_FEAT118_XC9_TC50_a_phone_of_a_person_is_refused_before_anything_is_done(tmp_path):
    (tmp_path / "s.sh").write_text(SCRIPT, encoding="utf-8")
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
    assert "run-as" not in steps and "logcat" not in steps, "a release file allows neither"
