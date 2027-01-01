"""The door for the first start: the bought bonds of the old app and their payments, written by the feature that owns them."""

from collections.abc import Mapping, Sequence

from backend.src.features.portfolio import repository
from backend.src.shared.db import Connection


def add_holding(conn: Connection, values: Mapping[str, object]) -> None:
    repository.add_holding(conn, values)


def add_payments(conn: Connection, holding: str, rows: Sequence[Mapping[str, object]], now_ms: int) -> None:
    """All payments of one bond; each row gets its number here."""
    repository.add_old_payments(conn, [{**row, "holding_id": holding} for row in rows], now_ms)
