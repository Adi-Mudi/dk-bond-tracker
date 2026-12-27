"""The copy the engine makes before an update of the database lives 30 days (FEAT-237 XC-15)."""

import datetime as dt
import os
from pathlib import Path

from backend.src.shared import logging as log
from backend.src.shared.db import Database

KEPT_MS = int(dt.timedelta(days=30).total_seconds() * 1000)
FIRST_MS = int(dt.datetime(2026, 12, 26, tzinfo=dt.UTC).timestamp() * 1000)  # no app wrote a time before this day
SIDES = ("-wal", "-shm", "-journal")


class NotSound(Exception):
    """The present database is not healthy: the copy may still be needed."""


def clear(database: Database, now_ms: int) -> None:
    """A fault keeps the copy, goes to the log and never stops the start."""
    for copy, since in database.safety_copies():
        try:
            if copy.is_file() and is_old(since, now_ms):
                if database.failed_check() is not None:
                    raise NotSound
                copy.unlink()
                for side in SIDES:
                    Path(f"{copy}{side}").unlink(missing_ok=True)
                since.unlink(missing_ok=True)
        except Exception as fault:  # noqa: BLE001 - the copy stays, the engine starts
            log.event("job_failed", jobType="safetyCopy", code="internalError", excType=type(fault).__name__)


def is_old(since: Path, now_ms: int) -> bool:
    """Whether 30 days have passed; without a readable time they begin now."""
    found = since.read_bytes() if since.is_file() else b""
    if len(found) == len(str(FIRST_MS)) and found.isdigit() and int(found) >= FIRST_MS:
        return now_ms - int(found) >= KEPT_MS
    part = Path(f"{since}.part")
    part.write_text(str(now_ms), encoding="ascii")
    os.replace(part, since)
    return False
