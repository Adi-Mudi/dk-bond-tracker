"""The jobs that were given up (ADR-0020): why, and after how many tries. The next tap tries again.

A row says nothing about a bond: its key is the number of a tap or a trading day (DBC-32)."""

import json
import sqlite3
from collections.abc import Collection
from dataclasses import dataclass

KEPT_MS = 30 * 24 * 60 * 60 * 1000


@dataclass(frozen=True)
class FailedJob:
    key: str
    job: str
    attempts: int
    code: str
    failed_at: int


def keep(conn: sqlite3.Connection, one: FailedJob) -> None:
    """A job that is given up again counts its tries on."""
    conn.execute(
        "INSERT INTO failed_job (job_key, job_type, attempt_number, error_code, failed_at) VALUES (?, ?, ?, ?, ?)"
        " ON CONFLICT (job_key) DO UPDATE SET attempt_number = attempt_number + excluded.attempt_number,"
        " error_code = excluded.error_code, failed_at = excluded.failed_at",
        (one.key, one.job, one.attempts, one.code, one.failed_at),
    )


def last(conn: sqlite3.Connection, job: str, codes: Collection[str]) -> str | None:
    """The last time that the job was given up for one of these reasons: its key; None after a good run.

    What went wrong for another reason since then does not hide it."""
    asked = (
        "SELECT job_key FROM failed_job WHERE job_type = ?"
        " AND error_code IN (SELECT value FROM json_each(?)) ORDER BY failed_at DESC, rowid DESC LIMIT 1"
    )
    row = conn.execute(asked, (job, json.dumps(sorted(codes)))).fetchone()
    return row[0] if row else None


def forget(conn: sqlite3.Connection, job: str) -> int:
    """A good run of the job: what failed before is done."""
    return conn.execute("DELETE FROM failed_job WHERE job_type = ?", (job,)).rowcount


def clean(conn: sqlite3.Connection, now_ms: int) -> int:
    """Takes away what is older than 30 days, also after a change of the clock."""
    return conn.execute("DELETE FROM failed_job WHERE abs(? - failed_at) > ?", (now_ms, KEPT_MS)).rowcount
