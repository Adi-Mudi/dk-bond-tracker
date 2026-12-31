"""Starts the reading of the trading days of NSE after a tap on Fetch or Sync and never without one (FEAT-248).

Every file is stored at once, so a reading that was cut off goes on where it stopped at the next tap. A failure here
stays here: it never changes another fact and never makes a Sync fail."""

import datetime as dt
import threading
import time
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from backend.src.features.sync import market_store, storing
from backend.src.features.sync.liquidity import Liquidity, Outcome, Trade, days_that_count
from backend.src.shared.db import failed_jobs
from backend.src.shared.jobs import Fault, Job, Turn

if TYPE_CHECKING:
    from backend.src.features.sync.market_reading import MarketReading
    from backend.src.shared import web_client
    from backend.src.shared.db import Connection, Database

MOST_KEPT = 5_000  # bonds
JOB = "readMarketDays"
LEASE_S = 240.0  # one file needs at most its longest wait, 72 s, and its own time, 60 s


SILENT = {"timeout", "blocked", "changed"}  # NSE gave no file that can be read; a fault of the phone is not its fault


@dataclass(frozen=True)
class TradingDays:
    """What the page says about NSE after a Sync (FEAT-047 AC-9): `latest` is the newest day that is stored."""

    reading: bool = False
    silent: bool = False
    latest: dt.date | None = None


class Market:
    def __init__(
        self,
        database: "Database",
        transport: "web_client.BaseTransport | None" = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._database = database
        self._made_of = (database, transport, sleep, clock)
        self._guard = threading.Lock()
        self._reader: MarketReading | None = None
        self._job = Job(database, JOB, "market", LEASE_S, clock)
        self._kept: tuple[Mapping[dt.date, tuple[Outcome, int]], dict[str, tuple[Trade, ...]]] = ({}, {})

    @property
    def worker(self) -> threading.Thread | None:
        return self._job.worker

    @property
    def reading(self) -> bool:
        return self._job.running()

    def trading_days(self) -> TradingDays:
        """Silent as long as the day at which NSE was given up is missing, also after a new start of the app.

        `reading` is read first: a reading that ends meanwhile is looked at once more, and never missed."""
        reading = self.reading
        with self._database.read() as conn:
            code, day = failed_jobs.last(conn, JOB) or ("", "")
            days = market_store.known_days(conn)
        latest = max((on for on, (outcome, _) in days.items() if outcome == "read"), default=None)
        return TradingDays(reading, code in SILENT and (latest is None or latest.isoformat() < day), latest)

    def reader(self) -> "MarketReading":
        """One for the life of the app, so the pause after a file also counts for the next tap."""
        from backend.src.features.sync.market_reading import MarketReading

        self._reader = self._reader or MarketReading(*self._made_of)
        return self._reader

    def start(self, conn: "Connection | None" = None) -> None:
        """Starts the reading, or joins the one that runs. Without a missing day nothing is asked.

        `conn` is the open read of a Fetch, so its owner waits for the database once. A phone without a free thread
        reads nothing now; the Fetch itself is good."""
        with self._guard:
            if self._job.running() or storing.attempt(lambda: self._has_work(conn)) == 0:
                return
            storing.attempt(lambda: int(self._job.start(storing.now().date().isoformat(), self._run)))

    def _has_work(self, conn: "Connection | None") -> int:
        if conn is not None:
            return int(self.reader().has_work(conn))
        with self._database.read() as own:
            return int(self.reader().has_work(own))

    def _run(self, turn: Turn) -> Fault | None:
        return self.reader().run(lambda: self._job.step(turn))

    def of_bond(self, conn: "Connection", isin: str) -> Liquidity:
        """From the stored days, for any ISIN: watched, bought or only typed."""
        return self.of_bonds(conn, [isin])[isin]

    def of_bonds(self, conn: "Connection", isins: Collection[str]) -> dict[str, Liquidity]:
        """The trades stay in memory as long as the days are the same.

        Every write of trades writes its day with a new time, and both come from the one moment that `conn` sees. So a
        reader never keeps old trades for new days, also when a reading of NSE ends beside it."""
        known = market_store.known_days(conn)
        days = days_that_count({on: outcome for on, (outcome, _) in known.items()})
        days_kept, trades = self._kept
        if days_kept != known or len(trades) > MOST_KEPT:
            trades = {}
            self._kept = (known, trades)
        if new := [isin for isin in isins if isin not in trades]:
            found = market_store.trades_of(conn, new, days)
            trades.update({isin: found.get(isin, ()) for isin in new})
        reading = self.reading
        return {isin: Liquidity(days, trades[isin], reading) for isin in isins}
