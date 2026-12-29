"""A Sync: every watched bond, one after the other, while the app reads how far it is (FEAT-047, DBC-12)."""

import datetime as dt
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Literal

from backend.src.features.sync import repository, storing
from backend.src.shared import logging as log
from backend.src.shared.errors import AppError, NoInternet, RateLimited

if TYPE_CHECKING:
    from backend.src.features.sync.rules import BondFacts
    from backend.src.shared.db import Database

WAIT_S = 60
JOB = "sync"
Failure = Literal["noInternet", "websites", "internal"]
State = Literal["synced", "syncing", "success", "failure"]


@dataclass(frozen=True)
class SyncState:
    state: State
    last_fetched: dt.datetime | None = None
    done: int = 0
    total: int = 0
    failed: int = 0
    failure: Failure | None = None
    wait_seconds: int = 0


class SyncRound:
    def __init__(
        self, database: "Database", look_up: "Callable[[str, str], BondFacts | None]", then: Callable[[], None]
    ) -> None:
        self._database = database
        self._look_up = look_up
        self._then = then
        self._guard = threading.Lock()
        self._state: SyncState | None = None
        self._ended = 0.0
        self.worker: threading.Thread | None = None

    def state(self) -> SyncState:
        with self._guard:
            return self._now()

    def start(self) -> SyncState:
        """Starts a Sync, or answers with the one that runs. Too early after the last one it says how long to wait."""
        with self._guard:
            now = self._now()
            if now.state == "syncing":
                return now
            if now.wait_seconds:
                raise RateLimited(now.wait_seconds)
            with self._database.read() as conn:
                bonds = repository.watched_isins(conn)
            self._state = SyncState("syncing", now.last_fetched, total=len(bonds))
            self.worker = threading.Thread(target=self._run, args=(bonds,), name="sync", daemon=True)
            self.worker.start()
            return self._state

    def _now(self) -> SyncState:
        if self._state is None:
            self._state = self._after_a_start()
        left = self._ended + WAIT_S - time.monotonic() if self._ended else 0.0
        return replace(self._state, wait_seconds=max(0, min(WAIT_S, int(left) + (left > 0))))

    def _after_a_start(self) -> SyncState:
        with self._database.read() as conn:
            good, failed = repository.last_sync(conn)
            bonds = len(repository.watched_isins(conn))
        at = dt.datetime.fromtimestamp(good / 1000, dt.UTC) if good else None
        return SyncState("failure", at, failure="websites") if failed and failed >= bonds else SyncState("synced", at)

    def _run(self, bonds: list[str]) -> None:
        began, faults, fault = time.monotonic(), 0, None
        for isin in bonds:
            found = self._ask(isin)
            faults += found is not None
            fault = found or fault
            with self._guard:
                self._state = replace(self._state or SyncState("syncing"), failed=faults)
                self._state = replace(self._state, done=self._state.done + 1)
            if found == "noInternet":
                break
        self._end(bonds, faults, fault, began)
        if fault != "noInternet":
            self._then()

    def _end(self, bonds: list[str], faults: int, fault: Failure | None, began: float) -> None:
        bad = fault == "noInternet" or (bool(bonds) and faults >= len(bonds))
        with self._guard:
            old = self._state or SyncState("syncing")
            at = old.last_fetched if bad else storing.now()
            self._state = replace(
                old, state="failure" if bad else "success", failure=fault if bad else None, last_fetched=at
            )
            self._ended = time.monotonic()
        log.event(
            "job_finished",
            jobType=JOB,
            durationMs=int((time.monotonic() - began) * 1000),
            counts={"bonds": len(bonds), "failed": faults},
        )

    def _ask(self, isin: str) -> Failure | None:
        try:
            self._look_up(isin, storing.SYNC)
        except NoInternet:
            return "noInternet"
        except storing.NoLongerWatched:
            return None
        except AppError:
            return "websites"
        except Exception as error:  # noqa: BLE001 - one bond never ends the Sync of the others
            log.event("job_failed", jobType=JOB, code="internalError", **log.error_fields(error))
            return "internal"
        return None
