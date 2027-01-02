"""The engine loads its parts while Android makes the certificate (FEAT-236 XC-12, AF-09). It opens no port before its own
certificate is there, and it ends when there is none (ADR-0068)."""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import identity_help
import pytest
from backend.src.app import main
from backend.src.shared import logging as log
from backend.src.shared.http import identity
from stored import CHANGELOG, ROOT

READY = "engine_started"


@pytest.fixture
def waiting(tmp_path):
    """An engine in its own process that has loaded everything and has no certificate yet."""
    identity_help.app_starts(tmp_path)
    around = {"DKBT_DATA_DIR": str(tmp_path), "DKBT_BUILD": "release", "PATH": "/usr/bin:/bin"}
    engine = subprocess.Popen([sys.executable, "-B", str(ROOT / "apps/backend/run_dev.py")], env=around)  # noqa: S603 - our own start file
    until_there(lambda: READY in told(tmp_path), engine)
    yield engine
    engine.kill()
    engine.wait(10)


def told(folder):
    file = folder / "logs/engine.jsonl"
    return file.read_text(encoding="utf-8") if file.exists() else ""


def until_there(there, engine):
    until = time.monotonic() + 30
    while not there():
        assert engine.poll() is None, "the engine ended"
        assert time.monotonic() < until, "the engine stands still"
        time.sleep(0.01)


def open_ports(engine):
    """Every TCP port that this process listens on, by the list of the system."""
    links = [one.readlink() for one in Path(f"/proc/{engine.pid}/fd").iterdir() if one.is_symlink()]
    own = {str(link).removeprefix("socket:[").removesuffix("]") for link in links if str(link).startswith("socket:[")}
    rows = [line.split() for line in Path(f"/proc/{engine.pid}/net/tcp").read_text("ascii").splitlines()[1:]]
    return [int(row[1].split(":")[1], 16) for row in rows if row[3] == "0A" and row[9] in own]


def test_FEAT236_XC12_TC80_no_port_opens_before_the_certificate_is_there(tmp_path, waiting):
    time.sleep(0.3)
    assert waiting.poll() is None
    assert (open_ports(waiting), (tmp_path / "run/port").exists()) == ([], False)
    trust = identity_help.give(tmp_path)
    until_there((tmp_path / "run/port").exists, waiting)
    port = int((tmp_path / "run/port").read_text("ascii"))
    assert open_ports(waiting) == [port]
    with identity_help.line(trust, port) as line:
        assert line.version() == "TLSv1.3"
    assert not (tmp_path / "run/identity").exists()


def test_FEAT236_XC12_TC81_without_a_certificate_the_engine_ends_at_once(tmp_path, waiting):
    (tmp_path / "run/no_identity").touch()
    assert waiting.wait(5) == 4
    last = json.loads(told(tmp_path).splitlines()[-1])
    assert (last["event"], last["key"]) == ("startup_failed", "run/identity")
    assert ((tmp_path / "run/running").exists(), (tmp_path / "run/port").exists()) == (False, False)


def test_FEAT236_XC12_TC81_the_engine_does_not_wait_for_ever(tmp_path, monkeypatch):
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(identity, "LONGEST_WAIT", 0.1)
    identity_help.app_starts(tmp_path)
    try:
        assert main(CHANGELOG) == 4
    finally:
        log.stop()
    assert ((tmp_path / "run/running").exists(), (tmp_path / "run/port").exists()) == (False, False)


def test_FEAT236_XC12_TC88_the_engine_ends_before_the_app_stops_waiting():
    settings = (ROOT / "apps/frontend/lib/core/constants/app_settings.dart").read_text(encoding="utf-8")
    app_waits = int(re.search(r"startLimit = Duration\(seconds: (\d+)\)", settings)[1])
    assert 5 <= identity.LONGEST_WAIT <= app_waits - 3, (
        "a slow phone gets its time, and the app still hears why there is no engine"
    )


def test_FEAT236_XC12_TC89_the_engine_loads_its_parts_before_it_waits_for_the_certificate(tmp_path, monkeypatch):
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    loaded = []
    monkeypatch.setattr(identity, "wait_for_identity", lambda folder: loaded.append((folder, READY in told(tmp_path))))
    try:
        assert main(CHANGELOG) == 4
    finally:
        log.stop()
    assert loaded == [(tmp_path, True)]


def test_FEAT236_XC12_TC82_android_puts_the_whole_file_there_in_one_step():
    """The engine may look at any moment, so a half written file must never have the name it waits for."""
    kotlin = "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/EngineIdentity.kt"
    code = (ROOT / kotlin).read_text(encoding="utf-8").split("fun write", 1)[1].split("private fun", 1)[0]
    steps = ("generateKeyPair()", "Os.open(beside.path", ".write(", "Os.rename(beside.path, file.path)", "return")
    places = [code.find(step) for step in steps]
    assert -1 not in places and places == sorted(places)
    assert "Os.open(file" not in code and "FileOutputStream(file" not in code


def test_FEAT236_XC12_TC82_a_fault_while_the_file_is_written_leaves_no_half_file():
    """The key stands in this file, so it is deleted whatever happens after it was opened."""
    kotlin = "apps/frontend/android/app/src/main/kotlin/com/dkbondtracker/app/EngineIdentity.kt"
    code = (ROOT / kotlin).read_text(encoding="utf-8").split("fun write", 1)[1].split("private fun", 1)[0]
    assert re.search(r"Os\.open\(beside\.path.*\)\n\s*try \{\n(?:.*\n)+?\s*\} finally \{\n\s*beside\.delete\(\)", code)


def test_FEAT236_XC12_TC91_a_certificate_that_comes_after_the_last_look_leaves_no_key(tmp_path, monkeypatch):
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    file = tmp_path / "run/identity"
    identity_help.app_starts(tmp_path)

    def last_look(folder):
        file.write_text("the key of the app", encoding="ascii")
        raise FileNotFoundError

    monkeypatch.setattr(identity, "wait_for_identity", lambda folder: None)
    monkeypatch.setattr(identity, "read_identity", last_look)
    try:
        assert main(CHANGELOG) == 4
    finally:
        log.stop()
    assert ((tmp_path / "run/running").exists(), file.exists()) == (False, False)
