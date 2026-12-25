import datetime as dt
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass

from backend.src.features.sync.rules import BondFacts
from backend.src.features.watchlist import repository
from backend.src.shared.db import Database


@dataclass(frozen=True)
class Lookup:
    isin: str
    found: BondFacts | None = None
    duplicate: bool | None = None
    broker: str | None = None
    fetched_at: dt.datetime | None = None


class WatchlistService:
    def __init__(self, database: Database, look_up: Callable[[str], BondFacts | None]) -> None:
        self._database = database
        self._look_up = look_up

    def lookup_isin(self, isin: str) -> Lookup:
        found = self._look_up(isin)
        if found is None:
            return Lookup(isin)
        fetched_at = dt.datetime.now(dt.UTC)
        with closing(self._database.connect(read_only=True)) as conn:
            duplicate, broker = repository.saved_entry(conn, isin)
        return Lookup(isin, found, duplicate, broker, fetched_at)
