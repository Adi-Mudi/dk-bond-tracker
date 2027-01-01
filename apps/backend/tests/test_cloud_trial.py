"""The running Python is the one that .python-version names."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_the_running_python_is_the_pinned_one() -> None:
    pinned = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    major, minor = pinned.split(".")[:2]
    assert (int(major), int(minor)) == sys.version_info[:2]
