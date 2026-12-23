import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

from backend.src.features.sync.gateways import client
from backend.src.shared import logging as log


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
