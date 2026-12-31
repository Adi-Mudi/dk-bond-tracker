"""The door for the first start: the entries of the old app are written by the feature that owns the table."""

from collections.abc import Mapping

from backend.src.features.watchlist import repository
from backend.src.shared.brokers import broker_key
from backend.src.shared.db import Connection
from backend.src.shared.ids import new_id


def add_entry(conn: Connection, values: Mapping[str, object], now_ms: int) -> str:
    row = new_id(now_ms)
    repository.add_old_entry(conn, {**values, "id": row})
    return row


def is_watched_at(conn: Connection, isin: str, broker: str) -> bool:
    """Zerodha, Kite and Zerodha-Kite are one broker (FEAT-237 XC-13)."""
    return any(broker_key(name) == broker_key(broker) for name in repository.brokers_of(conn, isin))
