import concurrent.futures as cf
import contextvars
import threading
import time
from collections.abc import Callable, Mapping
from typing import Protocol

from backend.src.features.sync import storing
from backend.src.features.sync.gateways.client import Caller, Deadline
from backend.src.features.sync.gateways.engine import Engine
from backend.src.features.sync.rules import BondFacts, SourceFacts, SourceFailed, Subject
from backend.src.features.sync.storing import Fetched, Outcome
from backend.src.shared import logging as log
from backend.src.shared.config import WEBSITES
from backend.src.shared.errors import AppError, NoInternet, RateLimited, UpstreamFailed
from backend.src.shared.jobs import LeaseLost, nothing

REGISTER = "nsdl"
NAMING = ("indiabondinfo", "bondcentral", "indiabonds", REGISTER)
PATIENCE_S = 20.0
NAMING_WAIT_S = 5.0
LAST_WEBSITE_S: float = WEBSITES["last_website_s"]  # from the answer of the last other one (FEAT-009 XC-48)


class Store(Protocol):
    def keep(self, fetched: Fetched) -> BondFacts: ...

    def keep_run(self, fetched: Fetched, error_code: str | None = None) -> None: ...


class SyncService:
    def __init__(self, engines: Mapping[str, Engine], caller: Caller, store: Store) -> None:
        self._engines = engines
        self._caller = caller
        self._store = store

    def ask(self, name: str, subject: Subject, deadline: Deadline | None = None) -> SourceFacts | None:
        if name not in self._engines:
            raise SourceFailed("config_error", name)
        return self._engines[name].look_up(subject, self._caller, deadline)

    def look_up(self, isin: str, trigger: str = "isinEntry", turn: Callable[[], None] = nothing) -> BondFacts | None:
        started = storing.now()
        asking = Round(self._engines, self._ask_safely, isin)
        outcomes = asking.run()
        late = SourceFailed("timeout")
        by_code = {self._engines[n].config.code: outcomes.get(n, late) for n in self._engines if n in asking.asked}
        told = {code: one for code, one in by_code.items() if code not in asking.only_from_memory()}
        offline = not asking.answered() and is_offline(told)
        proven = any(not isinstance(one, SourceFailed) for one in told.values())
        order = tuple(engine.config.code for engine in self._engines.values())
        fetched = Fetched(isin, started, by_code if proven and not offline else told, trigger, turn, order)
        if any(isinstance(one, SourceFacts) and one.isin == isin for one in fetched.outcomes.values()):
            return self._store.keep(fetched)
        if self._nobody_knows(outcomes) and not asking.cut_short:
            self._store.keep_run(fetched)
            return None
        error = self._error(outcomes.get(REGISTER))
        if offline and not isinstance(error, RateLimited):
            error = NoInternet()
        self._note(fetched, error.code)
        raise error

    def _error(self, register: Outcome) -> AppError:
        if isinstance(register, SourceFailed) and register.kind == "rate_limited":
            return RateLimited(register.retry_after)
        return UpstreamFailed()

    def _note(self, fetched: Fetched, code: str) -> None:
        try:
            self._store.keep_run(fetched, code)
        except LeaseLost:
            raise
        except Exception as fault:  # noqa: BLE001 - the owner sees that no website answered, not this second fault
            log.event("job_failed", jobType=storing.JOB, code="internalError", **log.error_fields(fault))

    def _nobody_knows(self, outcomes: Mapping[str, Outcome]) -> bool:
        if REGISTER in outcomes:
            return outcomes[REGISTER] is None
        asked = by_role(self._engines, "facts")
        return bool(asked) and REGISTER not in asked and all(outcomes.get(n, "late") is None for n in asked)

    def _ask_safely(self, name: str, subject: Subject, deadline: Deadline) -> Outcome:
        try:
            found = self.ask(name, subject, deadline)
        except SourceFailed as failure:
            return failure
        company_level = self._engines[name].config.role == "ratings" and found is not None and found.isin is None
        if found is None or company_level or found.isin == subject.isin:
            return found
        log.event("source_drift", source=self._engines[name].config.code, selector="another bond")
        return SourceFailed("layout_changed", "another bond")


def is_offline(outcomes: Mapping[str, Outcome]) -> bool:
    """At least one website could not be reached and none answered. A website that is left alone for a while was not
    asked, and one that is too late did not answer: both say nothing about the line."""
    kinds = {one.kind if isinstance(one, SourceFailed) else "answered" for one in outcomes.values()}
    return "unreachable" in kinds and kinds <= {"unreachable", "timeout", "blocked", "rate_limited"}


def by_role(engines: Mapping[str, Engine], role: str) -> list[str]:
    return [name for name, engine in engines.items() if engine.config.role == role]


class Round:
    def __init__(
        self, engines: Mapping[str, Engine], ask: Callable[[str, Subject, Deadline], Outcome], isin: str
    ) -> None:
        self._engines = engines
        self._ask = ask
        self._isin = isin
        self.asked: set[str] = set()
        self._deadline = Deadline()
        self._patient_until = time.monotonic() + PATIENCE_S
        self._outcomes: dict[str, Outcome] = {}
        self._raters = by_role(engines, "ratings")
        self._named_at: float | None = None
        self._last_until: float | None = None
        self.cut_short = False  # the short wait left a website out: it may know the bond, so nobody says "no such bond"
        self._waiting: dict[cf.Future[Outcome], str] = {}

    def run(self) -> dict[str, Outcome]:
        try:
            self._send(by_role(self._engines, "facts"), Subject(self._isin))
            while self._waiting and self._time_left() > 0:
                self._collect()
                company = self._company() if self._raters else None
                if company:
                    self._send(self._raters, Subject(self._isin, company))
                    self._raters = []
                self._watch_the_last()
            self.cut_short = bool(self._waiting and self._last_until and time.monotonic() >= self._last_until)
            for name in self._waiting.values():
                log.event(
                    "source_blocked", source=self._engines[name].config.code, reason="no answer in time, left out"
                )
            return self._outcomes
        finally:
            self._deadline.closed = True

    def answered(self) -> bool:
        return self._deadline.answered()

    def only_from_memory(self) -> set[str]:
        return self._deadline.only_from_memory()

    def _send(self, names: list[str], subject: Subject) -> None:
        self.asked.update(names)
        for name in names:
            asking: cf.Future[Outcome] = cf.Future()
            run, told = contextvars.copy_context().run, (self._answer, asking, name, subject)
            threading.Thread(target=run, args=told, daemon=True, name=f"lookup-{name}").start()
            self._waiting[asking] = name

    def _answer(self, asking: "cf.Future[Outcome]", name: str, subject: Subject) -> None:
        """In a thread of its own that never holds the end of the engine: Python waits for the threads of a pool."""
        try:
            asking.set_result(self._ask(name, subject, self._deadline))
        except BaseException as fault:  # noqa: BLE001 - who waits for the answer gets the fault, as from a pool
            asking.set_exception(fault)

    def _collect(self) -> None:
        left = self._time_left()
        if self._raters and self._named_at is not None:
            left = min(left, max(0.0, self._named_at + NAMING_WAIT_S - time.monotonic()))
        done, _ = cf.wait(self._waiting, timeout=left, return_when=cf.FIRST_COMPLETED)
        for future in done:
            found = self._outcomes[self._waiting.pop(future)] = future.result()
            if self._named_at is None and isinstance(found, SourceFacts) and found.company:
                self._named_at = time.monotonic()

    def _watch_the_last(self) -> None:
        """One website is left: its short wait begins. A failure is no answer, so when all others failed it keeps its time;
        and agencies that will soon be asked are still to come."""
        to_come = self._raters and self._named_at is not None
        answered = any(not isinstance(one, SourceFailed) for one in self._outcomes.values())
        if len(self._waiting) != 1 or to_come or not answered:
            self._last_until = None
        elif self._last_until is None:
            self._last_until = time.monotonic() + LAST_WEBSITE_S

    def _time_left(self) -> float:
        now, ends = time.monotonic(), [self._last_until]
        if any(isinstance(one, SourceFacts) for one in self._outcomes.values()):
            ends.append(self._patient_until)
        return min([self._deadline.left(), *(end - now for end in ends if end is not None)])

    def _company(self) -> str | None:
        waiting = set(self._waiting.values()) & set(by_role(self._engines, "facts"))
        enough = not waiting or (self._named_at is not None and time.monotonic() >= self._named_at + NAMING_WAIT_S)
        for name in self._engines:
            found = self._outcomes.get(name)
            if isinstance(found, SourceFacts) and found.company and (name in NAMING or enough):
                return found.company
        return None
