import concurrent.futures as cf
import contextvars
import time
from collections.abc import Callable, Mapping

from backend.src.features.sync import rules
from backend.src.features.sync.gateways.client import Caller, Deadline
from backend.src.features.sync.gateways.engine import Engine
from backend.src.features.sync.rules import BondFacts, SourceFacts, SourceFailed, Subject
from backend.src.shared.errors import RateLimited, UpstreamFailed

REGISTER = "nsdl"
NAMING = ("indiabondinfo", REGISTER)
PATIENCE_S = 20.0

Outcome = SourceFacts | SourceFailed | None


class SyncService:
    def __init__(self, engines: Mapping[str, Engine], caller: Caller) -> None:
        self._engines = engines
        self._caller = caller

    def ask(self, name: str, subject: Subject, deadline: Deadline | None = None) -> SourceFacts | None:
        if name not in self._engines:
            raise SourceFailed("config_error", name)
        return self._engines[name].look_up(subject, self._caller, deadline)

    def look_up(self, isin: str) -> BondFacts | None:
        outcomes = Round(self._engines, self._ask_safely, isin).run()
        answers = [found for name in self._engines if isinstance(found := outcomes.get(name), SourceFacts)]
        if any(one.isin == isin for one in answers):
            return rules.merge(isin, answers)
        if self._nobody_knows(outcomes):
            return None
        register = outcomes.get(REGISTER)
        if isinstance(register, SourceFailed) and register.kind == "rate_limited":
            raise RateLimited(register.retry_after)
        raise UpstreamFailed

    def _nobody_knows(self, outcomes: Mapping[str, Outcome]) -> bool:
        if REGISTER in outcomes:
            return outcomes[REGISTER] is None
        asked = by_role(self._engines, "facts")
        return bool(asked) and REGISTER not in asked and all(outcomes.get(n, "late") is None for n in asked)

    def _ask_safely(self, name: str, subject: Subject, deadline: Deadline) -> Outcome:
        try:
            return self.ask(name, subject, deadline)
        except SourceFailed as failure:
            return failure


def by_role(engines: Mapping[str, Engine], role: str) -> list[str]:
    return [name for name, engine in engines.items() if engine.config.role == role]


class Round:
    def __init__(
        self, engines: Mapping[str, Engine], ask: Callable[[str, Subject, Deadline], Outcome], isin: str
    ) -> None:
        self._engines = engines
        self._ask = ask
        self._isin = isin
        self._deadline = Deadline()
        self._patient_until = time.monotonic() + PATIENCE_S
        self._outcomes: dict[str, Outcome] = {}
        self._waiting: dict[cf.Future[Outcome], str] = {}
        self._pool = cf.ThreadPoolExecutor(max_workers=max(1, len(engines)), thread_name_prefix="lookup")

    def run(self) -> dict[str, Outcome]:
        try:
            self._send(by_role(self._engines, "facts"), Subject(self._isin))
            raters = by_role(self._engines, "ratings")
            while self._waiting and self._time_left() > 0:
                self._collect()
                company = self._company() if raters else None
                if company:
                    self._send(raters, Subject(self._isin, company))
                    raters = []
            return self._outcomes
        finally:
            self._pool.shutdown(wait=False, cancel_futures=True)

    def _send(self, names: list[str], subject: Subject) -> None:
        for name in names:
            context = contextvars.copy_context()
            self._waiting[self._pool.submit(context.run, self._ask, name, subject, self._deadline)] = name

    def _collect(self) -> None:
        done, _ = cf.wait(self._waiting, timeout=self._time_left(), return_when=cf.FIRST_COMPLETED)
        for future in done:
            self._outcomes[self._waiting.pop(future)] = future.result()

    def _time_left(self) -> float:
        found = any(isinstance(one, SourceFacts) for one in self._outcomes.values())
        left = self._deadline.left()
        return min(left, self._patient_until - time.monotonic()) if found else left

    def _company(self) -> str | None:
        waiting = set(self._waiting.values()) & set(by_role(self._engines, "facts"))
        for name in self._engines:
            found = self._outcomes.get(name)
            if isinstance(found, SourceFacts) and found.company and (name in NAMING or not waiting):
                return found.company
        return None
