"""The only place with the statements of the market days. They hold every bond of a day file and never what the owner
looked for or watches (DBC-32). Each function runs inside the caller's transaction."""

import datetime as dt
import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from backend.src.features.sync.liquidity import Outcome, Trade

SOURCE = "nse"


def known_days(conn: sqlite3.Connection) -> dict[dt.date, tuple[Outcome, int]]:
    rows = conn.execute("SELECT trade_on, day_outcome, read_at FROM market_day")
    return {dt.date.fromisoformat(on): (outcome, at) for on, outcome, at in rows}


def keep_day(conn: sqlite3.Connection, on: dt.date, trades: Mapping[str, Trade], now_ms: int) -> None:
    conn.execute("DELETE FROM market_day WHERE trade_on = ?", (on.isoformat(),))
    conn.execute(
        "INSERT INTO market_day (trade_on, day_outcome, read_at) VALUES (?, 'read', ?)", (on.isoformat(), now_ms)
    )
    conn.executemany(
        "INSERT INTO market_trade (trade_on, isin, bonds_traded, value_minor, trades, last_price_minor)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            (on.isoformat(), isin, one.bonds, one.value_minor, one.count, one.price_minor)
            for isin, one in trades.items()
        ],
    )


def keep_without_file(conn: sqlite3.Connection, days: Iterable[dt.date], now_ms: int) -> None:
    conn.executemany(
        "INSERT INTO market_day (trade_on, day_outcome, read_at) VALUES (?, 'noFile', ?)"
        " ON CONFLICT (trade_on) DO UPDATE SET read_at = excluded.read_at WHERE day_outcome = 'noFile'",
        [(on.isoformat(), now_ms) for on in days],
    )


def drop_before(conn: sqlite3.Connection, on: dt.date) -> int:
    """The trades of a day go with the day."""
    return conn.execute("DELETE FROM market_day WHERE trade_on < ?", (on.isoformat(),)).rowcount


def trades_of(conn: sqlite3.Connection, isins: Iterable[str], days: Sequence[dt.date]) -> dict[str, tuple[Trade, ...]]:
    """The trades of these bonds on these days, by ISIN, the newest first; a bond without a trade is left out.

    CROSS JOIN keeps the order: each trade is found by its key, never by reading every trade of the days."""
    if not days:
        return {}
    rows = conn.execute(
        "SELECT t.isin, t.trade_on, t.bonds_traded, t.value_minor, t.trades, t.last_price_minor FROM market_day d"
        " CROSS JOIN json_each(?) a CROSS JOIN market_trade t ON t.trade_on = d.trade_on AND t.isin = a.value"
        " WHERE d.trade_on BETWEEN ? AND ? ORDER BY d.trade_on DESC",
        (json.dumps(list(isins)), days[-1].isoformat(), days[0].isoformat()),
    )
    found: dict[str, list[Trade]] = {}
    for isin, on, *values in rows:
        found.setdefault(isin, []).append(Trade(dt.date.fromisoformat(on), *values))
    return {isin: tuple(trades) for isin, trades in found.items()}


@dataclass(frozen=True)
class Pause:
    """NSE is not asked before `until`: a refusal, or only the rest after the last file."""

    since: int
    until: int
    refused: bool


def pause(conn: sqlite3.Connection, now_ms: int, until_ms: int, *, refused: bool) -> None:
    """The row counts its version here, so that its trigger keeps the time of this pause."""
    conn.execute(
        "UPDATE data_source SET next_retry_at = ?, last_error_code = ?, updated_at = ?, row_version = row_version + 1"
        " WHERE source_code = ?",
        (until_ms, "error" if refused else None, now_ms, SOURCE),
    )


def pause_of(conn: sqlite3.Connection) -> Pause:
    row = conn.execute(
        "SELECT updated_at, next_retry_at, last_error_code FROM data_source WHERE source_code = ?", (SOURCE,)
    ).fetchone()
    return Pause(row[0], row[1], row[2] is not None) if row and row[1] else Pause(0, 0, refused=False)
