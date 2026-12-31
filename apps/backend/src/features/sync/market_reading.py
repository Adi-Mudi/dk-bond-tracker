"""One reading of the trading days of NSE: which day comes next, the pauses between the files and what a fault means
(FEAT-248). It is loaded with the first tap that needs it, so the app starts without it (NFR-01)."""

import contextlib
import datetime as dt
import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from backend.src.features.sync import market_store, storing
from backend.src.features.sync.evidence import INDIA
from backend.src.features.sync.gateways.nse import day_files
from backend.src.features.sync.gateways.nse.day_files import Changed, DayFiles, Refused, TryAgain
from backend.src.features.sync.liquidity import DAYS_NEEDED, Outcome, Trade, before, rows_of
from backend.src.features.sync.market import JOB
from backend.src.shared import logging as log
from backend.src.shared.db import failed_jobs
from backend.src.shared.jobs import Fault, LeaseLost, nothing

if TYPE_CHECKING:
    from backend.src.shared import web_client
    from backend.src.shared.db import Connection, Database, Wait

JITTER = 0.2
Known = Mapping[dt.date, tuple[Outcome, int]]


@dataclass
class OneRun:
    """What belongs to one run alone: its right to go on, the day it asks for and the calls for that day."""

    step: Callable[[], None]
    day: dt.date | None = None
    calls: int = 0
    empty: list[dt.date] = field(default_factory=list)


class MarketReading:
    def __init__(
        self,
        database: "Database",
        transport: "web_client.BaseTransport | None",
        sleep: Callable[[float], None],
        clock: Callable[[], float],
    ) -> None:
        self._database = database
        self._transport = transport
        self._sleep = sleep
        self._clock = clock
        self._rules = day_files.load()
        self._asked = 0
        self._last_ask: float | None = None
        self._repeats = storing.repeats_left(database)[storing.DAY_FILES]

    def has_work(self, conn: "Connection") -> bool:
        """A refusal ends the tap; the rest after the last file does not: the reading starts and waits."""
        now_ms = storing.in_ms(storing.now())
        pause, known = market_store.pause_of(conn), market_store.known_days(conn)
        if pause.refused and now_ms < pause.until:
            if now_ms < pause.since:  # the clock was set back: the pause begins again and does not grow with it
                self._pause((pause.until - pause.since) // 1000, "none")
            return False
        return self._next_day(known, frozenset()) is not None

    def _stored_pause(self) -> market_store.Pause:
        with self._database.read() as conn:
            return market_store.pause_of(conn)

    def _known(self) -> Known:
        with self._database.read() as conn:
            return market_store.known_days(conn)

    def _next_day(self, known: Known, asked: frozenset[dt.date]) -> dt.date | None:
        """The newest day that is still missing among the latest 30 trading days."""
        now = storing.now()
        here = now.astimezone(INDIA)
        on = here.date() + dt.timedelta(days=int(here.hour >= self._rules.out_from_hour))
        on = max([before(on), *(day for day, (outcome, _) in known.items() if outcome == "read")])
        oldest, read = on - dt.timedelta(days=self._rules.look_back_days), 0
        while on >= oldest and read < DAYS_NEEDED:
            outcome, at = known.get(on, (None, 0))
            read += outcome == "read"
            if on not in asked and (outcome is None or (outcome == "noFile" and self._can_still_come(on, at))):
                return on
            on = before(on)
        return None

    def _can_still_come(self, on: dt.date, asked_ms: int) -> bool:
        """The file was missing when the day was still new, and that was not just now."""
        age = abs(storing.in_ms(storing.now()) - asked_ms) / 1000
        return self._is_new(on, asked_ms) and age >= self._rules.ask_again_after_s

    def _is_new(self, on: dt.date, at_ms: int) -> bool:
        then = dt.datetime.fromtimestamp(at_ms / 1000, INDIA).date()
        return (then - on).days < self._rules.ask_again_days

    def run(self, step: Callable[[], None] = nothing) -> Fault | None:
        """Reads until no day is missing. `step` is called before each file and before each write, and ends a run that
        lost its right.

        The answer says why the reading was given up and at which day; the next tap begins at that day again."""
        began, read, code, one = self._clock(), 0, None, OneRun(step)
        try:
            with contextlib.closing(DayFiles(self._rules, self._transport)) as files:
                self._leave_alone_what_was_silent()
                read = self._read_all(files, one)
                self._must_have_come(one)
        except Refused as refusal:
            self._pause(refusal.seconds)
            code = "blocked"
        except Changed as change:
            log.event("source_drift", source=market_store.SOURCE, selector=str(change))
            code = "changed"
        except TryAgain as fault:
            log.event("source_blocked", source=market_store.SOURCE, reason=str(fault))
            code = "timeout"
        except LeaseLost:
            raise
        except Exception as error:  # noqa: BLE001 - a full phone or a busy file ends this reading and nothing else
            log.event("job_failed", jobType=JOB, code="internalError", **log.error_fields(error))
            code = "internalError"
        log.event("job_finished", jobType=JOB, durationMs=int((self._clock() - began) * 1000), counts={"days": read})
        # a fault of the phone keeps the key of its run: it never writes over the day at which NSE was silent
        day = one.day.isoformat() if one.day and code != "internalError" else None
        return Fault(code, max(1, one.calls), day) if code else None

    def _leave_alone_what_was_silent(self) -> None:
        """After a reading that got no answer each tap asks once, also after a new start of the app."""
        with self._database.read() as conn:
            if failed_jobs.last(conn, JOB, {"timeout"}):
                self._repeats.use_up()

    def _read_all(self, files: DayFiles, one: OneRun) -> int:
        read, asked, empty = 0, set[dt.date](), one.empty
        while (on := self._next_day(self._known(), frozenset(asked))) and len(empty) < self._rules.most_without_file:
            trades = self._ask(files, on, one)
            asked.add(on)
            now_ms = storing.in_ms(storing.now())
            if trades is None:
                empty.append(on)
                if self._is_new(on, now_ms):  # noted at once: the next taps do not ask for it again and again
                    with self._database.write() as conn:
                        one.step()
                        market_store.keep_without_file(conn, [on], now_ms)
                continue
            with self._database.write() as conn:
                one.step()
                market_store.keep_day(conn, on, trades, now_ms)
                market_store.keep_without_file(conn, empty, now_ms)  # the address works, so these were holidays
                self._drop_old(conn)
            empty.clear()
            read += 1
        return read

    def _must_have_come(self, one: OneRun) -> None:
        """So many trading days in a row without a file are no holidays: NSE has moved its files."""
        known = self._known()
        newest = max((on for on, (outcome, _) in known.items() if outcome == "read"), default=dt.date.min)
        empty = {on for on, (outcome, _) in known.items() if outcome == "noFile" and on > newest}
        empty |= {on for on in one.empty if on > newest}
        if len(empty) >= self._rules.most_without_file:
            one.day = max(empty)
            raise Changed(f"no file for {len(empty)} trading days")

    def _drop_old(self, conn: "Connection") -> None:
        known = {on: outcome for on, (outcome, _) in market_store.known_days(conn).items()}
        if known and len(row := rows_of(known)[0]) == DAYS_NEEDED:
            market_store.drop_before(conn, row[-1])

    def _ask(self, files: DayFiles, on: dt.date, one: OneRun) -> dict[str, Trade] | None:
        one.day, one.calls = on, 0
        self._repeats.earn()
        for attempt in range(self._rules.retries + 1):
            self._wait(self._longer(attempt) if attempt else self._rules.gap_s)
            one.step()
            one.calls += 1
            self._note_ask()
            self._asked += 1
            try:
                return files.read(on)
            except TryAgain:
                if attempt == self._rules.retries or not self._repeats.take():
                    raise
            finally:
                self._last_ask = self._clock()
                storing.attempt(self._note_ask)
        raise AssertionError

    def _longer(self, attempt: int) -> float:
        """Each try waits twice as long as the one before, a fifth more or less."""
        return self._rules.retry_wait_s * 2.0 ** (attempt - 1) * secrets.SystemRandom().uniform(1 - JITTER, 1 + JITTER)

    def _note_ask(self) -> int:
        """Kept over a restart, and written before the file is asked: the app can be closed in the middle. The count
        to ten is not kept, so the first file after a restart waits the whole rest."""
        now_ms = storing.in_ms(storing.now())
        with self._database.write() as conn:
            market_store.pause(conn, now_ms, now_ms + self._rules.rest_s * 1000, refused=False)
        return 0

    def _wait(self, gap: float) -> None:
        """At least the gap since the last answer, and a longer rest after every 10 files."""
        if self._last_ask is None:
            left = (self._stored_pause().until - storing.in_ms(storing.now())) / 1000
            self._rest(min(left, self._rules.rest_s))  # never longer, whatever the clock of the phone says
            return
        if self._asked % self._rules.rest_after_files == 0:
            gap = max(gap, self._rules.rest_s)
        self._rest(self._last_ask + gap - self._clock())

    def _rest(self, left: float) -> None:
        if left > 0:
            self._sleep(left)

    def _pause(self, seconds: int, wait: "Wait | None" = None) -> None:
        log.event("source_blocked", source=market_store.SOURCE, reason="asked to stop")
        now_ms = storing.in_ms(storing.now())

        def store() -> int:
            with self._database.write(wait) as conn:
                market_store.pause(conn, now_ms, now_ms + max(1, seconds) * 1000, refused=True)
            return 0

        storing.attempt(store)
