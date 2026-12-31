import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

APPS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(APPS), str(APPS.parent / "tools/db-changelog")]

from backend.src.features.sync import round as rounds
from backend.src.features.sync.gateways import client
from backend.src.features.sync.market import Market
from backend.src.shared import logging as log

MEASURED = pytest.StashKey[list[str]]()
LOCAL = ("127.0.0.1", "localhost", "::1", "", None)
WAYS_OUT = {  # each signal of Python, and where it holds the other computer
    "socket.getaddrinfo": 0,
    "socket.gethostbyname": 0,
    "socket.gethostbyaddr": 0,
    "socket.getnameinfo": 0,
    "socket.connect": 1,
    "socket.sendto": 1,
    "socket.sendmsg": 1,
}


def no_real_website(event, args):
    if event not in WAYS_OUT:
        return
    host = args[WAYS_OUT[event]]
    if isinstance(host, tuple):
        host = host[0]
    elif event in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        return  # a socket file of this computer, or no address at all
    if (host.decode() if isinstance(host, bytes) else host) not in LOCAL:
        raise RuntimeError("a test may not call a real website")


if os.environ.get("DKBT_LIVE") != "1":
    sys.addaudithook(no_real_website)


@pytest.fixture(scope="session", autouse=True)
def one_ready_database():
    """Made before a test can replace a part of the engine; every Phone gets its own copy."""
    from stored import ready_file

    ready_file()


@pytest.fixture(autouse=True)
def quick_waits(monkeypatch):
    waits = []
    monkeypatch.setattr(client, "time", SimpleNamespace(monotonic=time.monotonic, sleep=waits.append))
    return waits


@pytest.fixture(autouse=True)
def no_market_days(monkeypatch):
    """Only the tests of the trading days read them; they start the reading by market_help.START."""
    monkeypatch.setattr(Market, "start", lambda *_: None)


@pytest.fixture
def measured(request):
    """Takes a line with a number for the end of the test log, where a passing test is silent."""
    return request.config.stash.setdefault(MEASURED, []).append


def pytest_terminal_summary(terminalreporter, config):
    for line in config.stash.get(MEASURED, []):
        terminalreporter.write_line(f"measured: {line}")


@pytest.fixture
def log_lines(tmp_path):
    log.start(tmp_path, "INFO")
    yield lambda: (tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8")
    log.stop()


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """The running engine for the tests of the Watchlist; a file with its own `engine` uses that one."""
    from watchlist_help import running

    with running(tmp_path, monkeypatch) as one:
        yield one


@pytest.fixture
def clock(monkeypatch):
    """The waiting time of the Sync without waiting."""

    class Clock:
        at = 1000.0

        def monotonic(self):
            return self.at

    one = Clock()
    monkeypatch.setattr(rounds, "time", one)
    return one
