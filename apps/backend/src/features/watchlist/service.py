import datetime as dt
from contextlib import closing
from dataclasses import dataclass

from backend.src.features.sync.rules import BondFacts
from backend.src.features.sync.service import SyncService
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
    def __init__(self, database: Database, sync: SyncService) -> None:
        self._database = database
        self._sync = sync

    def lookup_isin(self, isin: str) -> Lookup:
        found = self._sync.look_up(isin)
        if found is None:
            return Lookup(isin)
        fetched_at = dt.datetime.now(dt.UTC)
        with closing(self._database.connect(read_only=True)) as conn:
            duplicate, broker = repository.saved_entry(conn, isin)
        return Lookup(isin, found, duplicate, broker, fetched_at)
