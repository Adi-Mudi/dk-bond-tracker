"""Starts the reading of the trading days of NSE after a tap on Fetch or Sync and never without one (FEAT-248).

Every file is stored at once, so a reading that was cut off goes on where it stopped at the next tap. A failure here
stays here: it never changes another fact and never makes a Sync fail."""

import threading
import time
from collections.abc import Callable, Collection
from typing import TYPE_CHECKING

from backend.src.features.sync import market_store, storing
from backend.src.features.sync.liquidity import Liquidity, days_that_count

if TYPE_CHECKING:
    import httpx

    from backend.src.features.sync.market_reading import MarketReading
    from backend.src.shared.db import Connection, Database


class Market:
    def __init__(
        self,
        database: "Database",
        transport: "httpx.BaseTransport | None" = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._database = database
        self._made_of = (database, transport, sleep, clock)
        self._guard = threading.Lock()
        self._reader: MarketReading | None = None
        self._reading = False
        self.worker: threading.Thread | None = None

    @property
    def reading(self) -> bool:
        return self._reading

    def reader(self) -> "MarketReading":
        """One for the life of the app, so the pause after a file also counts for the next tap."""
        from backend.src.features.sync.market_reading import MarketReading

        self._reader = self._reader or MarketReading(*self._made_of)
        return self._reader

    def start(self) -> None:
        """Starts the reading, or joins the one that runs. Without a missing day nothing is asked."""
        with self._guard:
            if self._reading or storing.attempt(lambda: int(self.reader().has_work())) == 0:
                return
            self._reading = True
            self.worker = threading.Thread(target=self._run, name="market", daemon=True)
            self.worker.start()

    def _run(self) -> None:
        try:
            self.reader().run()
        finally:
            self._reading = False

    def of_bond(self, conn: "Connection", isin: str) -> Liquidity:
        """From the stored days, for any ISIN: watched, bought or only typed."""
        return self.of_bonds(conn, [isin])[isin]

    def of_bonds(self, conn: "Connection", isins: Collection[str]) -> dict[str, Liquidity]:
        known = market_store.known_days(conn)
        days = days_that_count({on: outcome for on, (outcome, _) in known.items()})
        trades, reading = market_store.trades_of(conn, isins, days), self._reading
        return {isin: Liquidity(days, trades.get(isin, ()), reading) for isin in isins}
