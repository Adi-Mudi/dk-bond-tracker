"""A Sync: every watched bond, one after the other, while the app reads how far it is (FEAT-047, DBC-12)."""

import datetime as dt
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Literal

from backend.src.features.sync import repository, storing
from backend.src.features.sync.market import TradingDays
from backend.src.shared import logging as log
from backend.src.shared.errors import AppError, NoInternet, RateLimited
from backend.src.shared.jobs import Fault, Job, LeaseLost, Turn

if TYPE_CHECKING:
    from backend.src.features.sync.market import Market
    from backend.src.features.sync.rules import BondFacts
    from backend.src.shared.db import Database

WAIT_S = 60
JOB = "sync"
LEASE_S = 120.0  # one bond needs at most the 24 s of its websites and the storing
CODES = {"noInternet": "noInternet", "websites": "websites", "internal": "internalError"}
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
    trading: TradingDays = field(default_factory=TradingDays)


class SyncRound:
    def __init__(
        self,
        database: "Database",
        look_up: "Callable[[str, str, Callable[[], None]], BondFacts | None]",
        market: "Market",
    ) -> None:
        self._database = database
        self._look_up = look_up
        self._market = market
        self._guard = threading.Lock()
        self._state: SyncState | None = None
        self._ended = 0.0
        self._job = Job(database, JOB, "sync", LEASE_S, lambda: time.monotonic())

    def state(self) -> SyncState:
        with self._guard:
            return self._told(self._now())

    def _told(self, state: SyncState) -> SyncState:
        """What cannot be read about NSE never makes a Sync fail."""
        try:
            return replace(state, trading=self._market.trading_days())
        except Exception as fault:  # noqa: BLE001 - see above
            storing.failed(fault)
            return state

    def start(self, key: str) -> SyncState:
        """Starts a Sync, or answers with the one that runs. Too early after the last one it says how long to wait.

        `key` is the number of the tap: the kept answer of FEAT-118 stops a second Sync for one tap. The Sync begins
        when that answer is stored; when it cannot be stored, there is no Sync."""
        with self._guard:
            now = self._now()
            if now.state == "syncing":
                return self._told(now)
            if now.wait_seconds:
                raise RateLimited(now.wait_seconds)
            with self._database.read() as conn:
                bonds = repository.watched_isins(conn)
            before = self._state
            began = SyncState("syncing", now.last_fetched, total=len(bonds))
            if self._job.start(key, lambda turn: self._run(turn, bonds), lambda: self._go_back(before)):
                self._state = began
            return self._told(self._state or began)

    def _go_back(self, before: SyncState | None) -> None:
        with self._guard:
            self._state = before

    def _now(self) -> SyncState:
        if self._state is None:
            self._state = self._after_a_start()
        if self._state.state == "syncing" and not self._job.running():  # it hung, or its thread broke off
            self._state = replace(self._state, state="failure", failure="internal")
        left = self._ended + WAIT_S - time.monotonic() if self._ended else 0.0
        return replace(self._state, wait_seconds=max(0, min(WAIT_S, int(left) + (left > 0))))

    def _after_a_start(self) -> SyncState:
        with self._database.read() as conn:
            good, failed = repository.last_sync(conn)
            bonds = len(repository.watched_isins(conn))
        at = dt.datetime.fromtimestamp(good / 1000, dt.UTC) if good else None
        return SyncState("failure", at, failure="websites") if failed and failed >= bonds else SyncState("synced", at)

    def _run(self, turn: Turn, bonds: list[str]) -> Fault | None:
        began, faults, fault = time.monotonic(), 0, None
        for isin in bonds:
            found = self._ask(isin, turn)
            self._job.step(turn)
            faults += found is not None
            fault = found or fault
            with self._guard:
                self._state = replace(self._state or SyncState("syncing"), failed=faults)
                self._state = replace(self._state, done=self._state.done + 1)
            if found == "noInternet":
                break
        bad = fault == "noInternet" or (bool(bonds) and faults >= len(bonds))
        if fault != "noInternet":
            self._market.start()  # before the Sync ends, so who sees its end also sees this reading
        self._end(bonds, faults, fault if bad else None, began)
        return Fault(CODES[fault]) if bad and fault else None

    def _end(self, bonds: list[str], faults: int, fault: Failure | None, began: float) -> None:
        with self._guard:
            old = self._state or SyncState("syncing")
            at = old.last_fetched if fault else storing.now()
            self._state = replace(old, state="failure" if fault else "success", failure=fault, last_fetched=at)
            self._ended = time.monotonic()
        log.event(
            "job_finished",
            jobType=JOB,
            durationMs=int((time.monotonic() - began) * 1000),
            counts={"bonds": len(bonds), "failed": faults},
        )

    def _ask(self, isin: str, turn: Turn) -> Failure | None:
        try:
            self._look_up(isin, storing.SYNC, lambda: self._job.step(turn))
        except LeaseLost:
            raise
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
