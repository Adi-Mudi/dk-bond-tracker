import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

from backend.src.features.sync.gateways import client
from backend.src.shared import logging as log

LOCAL = ("127.0.0.1", "localhost", "::1", "", None)


def no_real_website(event, args):
    if event == "socket.getaddrinfo":
        host = args[0]
    elif event == "socket.connect" and isinstance(args[1], tuple):
        host = args[1][0]
    else:
        return
    if (host.decode() if isinstance(host, bytes) else host) not in LOCAL:
        raise RuntimeError("a test may not call a real website")


if os.environ.get("DKBT_LIVE") != "1":
    sys.addaudithook(no_real_website)


@pytest.fixture(autouse=True)
def quick_waits(monkeypatch):
    waits = []
    monkeypatch.setattr(client, "time", SimpleNamespace(monotonic=time.monotonic, sleep=waits.append))
    return waits


@pytest.fixture
def log_lines(tmp_path):
    log.start(tmp_path, "INFO")
    yield lambda: (tmp_path / "logs/engine.jsonl").read_text(encoding="utf-8")
    log.stop()
