"""The one rule for work beside the requests: Sync and the reading of the trading days (ADR-0020).

A job starts only by a tap, after the transaction of that tap is stored. It runs once at a time. Its right to run ends
when no step was done for the time of its lease, so a job that hangs never blocks the next tap; when the app stops, the
right is gone with it. A run that was missed is skipped: nothing is made up for, the next tap starts anew."""

import threading
import time
from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import TYPE_CHECKING

from backend.src.shared import logging as log
from backend.src.shared.db import answers, failed_jobs

if TYPE_CHECKING:
    from backend.src.shared.db import Connection, Database, Wait


class LeaseLost(Exception):
    """This run took too long and was given up. Another one may be running: it does nothing more."""


@dataclass(frozen=True)
class Fault:
    """Why a job was given up, and after how many tries. Without its own key it is the key of the run."""

    code: str
    attempts: int = 1
    key: str | None = None


class Turn:
    """The right of one run. Its thread waits at the gate until the tap is stored, or goes home when it is not."""

    def __init__(self, key: str, alive_at: float) -> None:
        self.key = key
        self.alive_at = alive_at
        self.gate = threading.Event()
        self.stored = False

    def open(self, stored: bool) -> None:
        self.stored = stored
        self.gate.set()


def nothing() -> None:
    return None


class Job:
    def __init__(
        self, database: "Database", name: str, thread: str, lease_s: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._database = database
        self._name = name
        self._thread = thread
        self._lease_s = lease_s
        self._clock = clock
        self._guard = threading.Lock()
        self._turn: Turn | None = None
        self.worker: threading.Thread | None = None

    def running(self) -> bool:
        """Also finds a job that hangs and gives it up."""
        with self._guard:
            turn = self._turn
            if turn is None or self._clock() - turn.alive_at <= self._lease_s:
                return turn is not None
            self._turn = None
        log.event("job_timeout", jobType=self._name)
        self._note(Fault("tookTooLong"), turn.key, "none")  # an owner waits: the log line above is enough
        return False

    def given_up(self, conn: "Connection", codes: Collection[str]) -> str | None:
        """The key of the last run that was given up for one of these reasons; None after a good run."""
        return failed_jobs.last(conn, self._name, codes)

    def start(self, key: str, work: Callable[[Turn], Fault | None], undo: Callable[[], None] = nothing) -> bool:
        """Takes the turn now and begins after the commit. False when the job runs already.

        `undo` is called when the transaction is not stored: then the job never begins. The thread is made inside the
        transaction, so a phone without a free thread stores nothing, and the next tap works."""
        if self.running():
            return False
        with self._guard:
            if self._turn is not None:
                return False
            turn = self._turn = Turn(key, self._clock())
        worker = threading.Thread(target=self._run, args=(turn, work), name=self._thread, daemon=True)
        try:
            worker.start()
        except BaseException:
            self._end(turn)
            raise
        self.worker = worker

        def give_back() -> None:
            self._end(turn)
            turn.open(stored=False)
            undo()

        self._database.after_commit(lambda: turn.open(stored=True), give_back)
        return True

    def step(self, turn: Turn) -> None:
        """Called between two steps and inside each transaction of the work: the lease begins again, or the run ends here.

        Inside a transaction it also keeps the order: no other run can write until this one is stored."""
        with self._guard:
            if self._turn is not turn:
                raise LeaseLost
            turn.alive_at = self._clock()

    def _run(self, turn: Turn, work: Callable[[Turn], Fault | None]) -> None:
        turn.gate.wait()
        if not turn.stored:
            return
        try:
            fault = work(turn)
            self.step(turn)
        except LeaseLost:
            return
        except Exception as error:  # noqa: BLE001 - a fault of a job never ends the engine
            log.event("job_failed", jobType=self._name, code="internalError", **log.error_fields(error))
            fault = Fault("internalError")
        try:
            self._note(fault, turn.key)
        finally:
            self._end(turn)

    def _end(self, turn: Turn) -> None:
        with self._guard:
            if self._turn is turn:
                self._turn = None

    def _note(self, fault: Fault | None, key: str, wait: "Wait | None" = None) -> None:
        """Keeps the fault until the next good run, or forgets the old ones. A full phone changes nothing else."""
        try:
            with self._database.write(wait) as conn:
                if fault is None:
                    failed_jobs.forget(conn, self._name)
                else:
                    one = (fault.key or key, self._name, fault.attempts, fault.code, answers.time_ms())
                    failed_jobs.keep(conn, failed_jobs.FailedJob(*one))
        except Exception as error:  # noqa: BLE001 - the job itself is over, only its note is missing
            log.event("job_failed", jobType=self._name, code="internalError", **log.error_fields(error))


def clean_up(database: "Database") -> None:
    """At the start of the engine: what failed more than 30 days ago goes."""
    try:
        with database.write() as conn:
            failed_jobs.clean(conn, answers.time_ms())
    except Exception as error:  # noqa: BLE001 - the engine starts, whatever happens here
        log.event("job_failed", jobType="cleanUp", code="internalError", **log.error_fields(error))
