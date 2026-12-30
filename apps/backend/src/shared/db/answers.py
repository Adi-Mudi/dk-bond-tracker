"""The answers of the last writes, so that a repeat of a request changes nothing a second time (FEAT-118, CR-047).

Each answer is stored in the transaction of its write: there is never a write without its answer, also when the engine
stops in between."""

import sqlite3
import time
from dataclasses import dataclass

KEPT_MS = 24 * 60 * 60 * 1000
KEPT = 500


@dataclass(frozen=True)
class SavedAnswer:
    request_digest: str
    answer_status: int
    answer_body: str | None
    version_tag: str | None = None
    location: str | None = None


def time_ms() -> int:
    return time.time_ns() // 1_000_000


def clean(conn: sqlite3.Connection, now_ms: int) -> int:
    """Takes away what is older than a day, also after a change of the clock, and all but the newest answers."""
    old = conn.execute("DELETE FROM saved_answer WHERE abs(? - answered_at) > ?", (now_ms, KEPT_MS)).rowcount
    many = conn.execute(
        "DELETE FROM saved_answer WHERE idempotency_key IN"
        " (SELECT idempotency_key FROM saved_answer ORDER BY answered_at DESC, rowid DESC LIMIT -1 OFFSET ?)",
        (KEPT,),
    ).rowcount
    return old + many


def find(conn: sqlite3.Connection, key: str) -> SavedAnswer | None:
    row = conn.execute(
        "SELECT request_digest, answer_status, answer_body, version_tag, location FROM saved_answer"
        " WHERE idempotency_key = ?",
        (key,),
    ).fetchone()
    return SavedAnswer(*row) if row else None


def keep(conn: sqlite3.Connection, key: str, one: SavedAnswer, now_ms: int) -> None:
    conn.execute(
        "INSERT INTO saved_answer (idempotency_key, request_digest, answer_status, answer_body, version_tag, location,"
        " answered_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (key, one.request_digest, one.answer_status, one.answer_body, one.version_tag, one.location, now_ms),
    )


def forget(conn: sqlite3.Connection, bond: str) -> int:
    """Remove leaves no trace: no kept answer names the entry any more (DBC-32)."""
    return conn.execute("DELETE FROM saved_answer WHERE instr(answer_body, ?) > 0", (bond,)).rowcount
