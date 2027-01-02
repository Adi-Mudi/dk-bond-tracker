"""Two apps run together: the engine opens a free port and tells only its own app which one (FEAT-118 XC-9, ADR-0073)."""

import contextlib
import errno
import http.client
import json
import os
import re
import socket
import ssl
import stat
import subprocess
import sys
import time
from pathlib import Path

import identity_help
import pytest
from backend.src.app import build, main
from backend.src.shared import logging as log
from backend.src.shared import web_server
from backend.src.shared.config import ConfigError, Settings
from backend.src.shared.http import nonce
from stored import CHANGELOG

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "apps/frontend/lib/core/network/engine.dart"
FIXED = 5000  # the port that every engine opened until version 3.5.1


def given_by_the_app(folder):
    """Exactly the names that Engine.start of the app sends. A new name there, such as a port, fails here."""
    sent = re.findall(r"^\s*'(DKBT_[A-Z_]+)': ", APP.read_text(encoding="utf-8"), re.M)
    known = {"DKBT_DATA_DIR": str(folder), "DKBT_BUILD": "release"}
    assert sorted(sent) == sorted(known), "the app gives its engine other names than this test knows"
    return known


class Started:
    """An engine in its own process, started and asked as the app does it."""

    def __init__(self, folder, build_type="release"):
        folder.mkdir(exist_ok=True)
        self.trust = identity_help.give(folder)
        around = {name: value for name, value in os.environ.items() if not name.startswith("DKBT_")}
        self.process = subprocess.Popen(  # noqa: S603 - our own start file
            [sys.executable, "-B", str(ROOT / "apps/backend/run_dev.py")],
            env=around | given_by_the_app(folder) | {"DKBT_BUILD": build_type},
        )
        until = time.monotonic() + 30
        while not (folder / "run/port").exists():
            ended = self.process.poll()
            assert ended is None, f"the engine ended with {ended}: {(folder / 'logs/engine.jsonl').read_text('utf-8')}"
            assert time.monotonic() < until, "the engine told no port"
            time.sleep(0.02)
        self.port = int((folder / "run/port").read_text(encoding="ascii"))
        self.key = (folder / "run/nonce").read_text(encoding="ascii")

    def health(self, *, trust=None, key=None):
        line = http.client.HTTPSConnection("127.0.0.1", self.port, timeout=20, context=trust or self.trust)
        with contextlib.closing(line):
            line.request("GET", "/health", headers={"X-DKBT-Nonce": key or self.key})
            return line.getresponse().status

    def stop(self):
        self.process.kill()
        self.process.wait(10)


@pytest.fixture
def start():
    running = []

    def one(folder, build_type="release"):
        running.append(Started(folder, build_type))
        return running[-1]

    yield one
    for engine in running:
        engine.stop()


@pytest.fixture
def not_served(tmp_path, monkeypatch):
    """The start as on the phone, up to the moment when the engine would answer; its port is closed at the end."""
    monkeypatch.setenv("DKBT_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("DKBT_PORT", raising=False)
    monkeypatch.setattr(web_server.Server, "run", web_server.Server.give_up)
    identity_help.give(tmp_path)
    yield tmp_path
    log.stop()


def is_open(port):
    with socket.socket() as one:
        one.settimeout(5)
        return one.connect_ex(("127.0.0.1", port)) == 0


def is_free_beside(port):
    """A port that is open on every address of the phone leaves no place on any other one."""
    with socket.socket() as one:
        try:
            one.bind(("127.0.0.2", port))
        except OSError:
            return False
        return True


def test_FEAT118_XC9_TC41_two_engines_run_at_once_and_answer_only_their_own_app(tmp_path, start):
    real, test = start(tmp_path / "real"), start(tmp_path / "test")
    assert real.port != test.port
    assert (real.health(), test.health()) == (200, 200)
    assert real.health(key=test.key) == 401
    for one, other in ((real, test), (test, real)):
        with pytest.raises(ssl.SSLCertVerificationError):
            one.health(trust=other.trust)
    real.stop()
    assert test.health() == 200, "one is closed and the other goes on"


def test_FEAT118_XC9_TC42_the_engine_starts_although_port_5000_is_taken(tmp_path, start):
    with socket.socket() as stranger:
        stranger.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # an old line there may still be closing
        with contextlib.suppress(OSError):  # somebody on this computer has it already: just as good
            stranger.bind(("127.0.0.1", FIXED))
            stranger.listen()
        assert is_open(FIXED)
        engine = start(tmp_path)
        assert (engine.port != FIXED, engine.health()) == (True, 200)


def test_FEAT118_XC9_TC43_the_port_is_told_last_and_only_to_the_own_app(not_served, monkeypatch):
    seen, tell = [], nonce.write_port

    def watched(folder, port):
        ways = (is_open(port), is_free_beside(port))
        seen.append((*ways, (folder / "run/nonce").exists(), (folder / "run/port").exists()))
        tell(folder, port)
        seen.append(port)

    monkeypatch.setattr(nonce, "write_port", watched)
    assert main(CHANGELOG) == 0
    told = not_served / "run/port"
    assert seen == [(True, True, True, False), int(told.read_text(encoding="ascii"))]
    assert stat.S_IMODE(told.stat().st_mode) == 0o600
    assert not (not_served / "run/port.new").exists()


def test_FEAT118_XC9_TC44_a_new_start_forgets_the_old_port_before_it_makes_a_new_key(tmp_path):
    (tmp_path / "run").mkdir()
    for name in ("port", "nonce"):
        (tmp_path / "run" / name).write_text("41000", encoding="ascii")
    build(Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}), CHANGELOG)
    assert (tmp_path / "run/nonce").read_text(encoding="ascii") != "41000"
    assert not (tmp_path / "run/port").exists()


def test_FEAT118_XC9_TC44_an_engine_whose_port_was_taken_meanwhile_gets_another_one(tmp_path, start):
    first = start(tmp_path)
    first.stop()
    with socket.socket() as stranger:
        stranger.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # the line of `first` may still be closing
        stranger.bind(("127.0.0.1", first.port))
        stranger.listen()
        (tmp_path / "run/port").unlink()  # as the app does before each start
        again = start(tmp_path)
        assert (again.port != first.port, again.key != first.key, again.health()) == (True, True, 200)


def test_FEAT118_XC9_TC42_nobody_is_in_the_way_and_still_no_port_is_a_fixed_one(tmp_path, start):
    """Three starts of one app, one after the other, while no port is taken: a port that is tried first would come back."""
    ports = []
    for _ in range(3):
        engine = start(tmp_path)
        ports.append(engine.port)
        engine.stop()
        (tmp_path / "run/port").unlink()  # as the app does before each start
    assert len(set(ports)) > 1, ports


@pytest.mark.parametrize("build_type", ["release", "debug"])
def test_FEAT118_XC9_TC42_the_told_port_is_the_one_that_the_system_gave_out(not_served, monkeypatch, build_type):
    """The engine asks for port 0 and nothing else, in both kinds of build, whatever other names with a port say."""
    asked, known = [], ("DKBT_PORT", "DKBT_SECRETS_PORT")
    bind, look = socket.socket.bind, type(os.environ).__getitem__

    def watched(self, address):
        bind(self, address)
        if self.family == socket.AF_INET:
            asked.append((address[1], self.getsockname()[1]))

    def lying(self, name):
        return "41234" if "PORT" in name and name not in known else look(self, name)

    monkeypatch.setenv("DKBT_BUILD", build_type)
    monkeypatch.setattr(socket.socket, "bind", watched)
    monkeypatch.setattr(type(os.environ), "__getitem__", lying)
    assert main(CHANGELOG) == 0
    assert asked == [(0, int((not_served / "run/port").read_text(encoding="ascii")))]


@pytest.mark.parametrize("build_type", ["release", "debug"])
def test_FEAT118_XC9_TC42_both_kinds_of_build_answer_on_the_told_port(tmp_path, start, build_type):
    assert start(tmp_path, build_type).health() == 200


@pytest.mark.parametrize("number", [errno.ENOSPC, errno.EDQUOT, errno.EACCES])
@pytest.mark.parametrize(("name", "code"), [("port", 4), ("nonce", 3)])
def test_FEAT118_XC9_TC48_a_file_of_the_start_that_cannot_be_written_ends_it(
    not_served, monkeypatch, name, code, number
):
    """The app then looks itself whether the phone is full (feat236_full_phone_test.dart)."""
    running = identity_help.app_starts(not_served)
    move = os.replace

    def full(old, new):
        if Path(new).name == name:
            raise OSError(number, os.strerror(number))
        move(old, new)

    monkeypatch.setattr(os, "replace", full)
    assert main(CHANGELOG) == code
    assert not running.exists() and not (not_served / "run/storage_full").exists()


def test_FEAT118_XC9_TC48_a_port_that_cannot_be_told_is_closed_again(not_served, monkeypatch):
    opened, move = [], os.replace
    make = web_server.Server.__init__

    def noted(self, *given):
        make(self, *given)
        opened.append(self)  # kept, so that only the engine itself closes the port, not Python when it cleans up

    def full(old, new):
        if Path(new).name == "port":
            raise PermissionError(errno.EACCES, "Permission denied")
        move(old, new)

    monkeypatch.setattr(web_server.Server, "__init__", noted)
    monkeypatch.setattr(os, "replace", full)
    running = identity_help.app_starts(not_served)
    assert main(CHANGELOG) == 4
    last = json.loads((not_served / "logs/engine.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert (last["event"], last["level"], last["key"]) == ("startup_failed", "CRITICAL", "run/port")
    assert not running.exists() and not (not_served / "run/port").exists()
    assert len(opened) == 1 and not is_open(opened[0].effective_port)


def test_FEAT118_XC9_TC48_a_half_file_of_an_older_start_does_no_harm(not_served):
    (not_served / "run/port.new").write_text("4", encoding="ascii")
    assert main(CHANGELOG) == 0
    assert int((not_served / "run/port").read_text(encoding="ascii")) >= 1024


@pytest.mark.parametrize("port", ["0", "1024", "65535"])
def test_FEAT118_XC9_TC42_a_computer_may_ask_for_one_port(tmp_path, port):
    assert Settings.from_env({"DKBT_DATA_DIR": str(tmp_path), "DKBT_PORT": port}).port == int(port)
    assert Settings.from_env({"DKBT_DATA_DIR": str(tmp_path)}).port == 0


@pytest.mark.parametrize("port", ["", "-1", "1", "1023", "65536"])
def test_FEAT118_XC9_TC42_every_other_port_is_refused(tmp_path, port):
    with pytest.raises(ConfigError):
        Settings.from_env({"DKBT_DATA_DIR": str(tmp_path), "DKBT_PORT": port})
