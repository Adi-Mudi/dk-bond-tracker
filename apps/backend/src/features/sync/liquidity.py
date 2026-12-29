"""How often a bond was traded on NSE on the latest 30 trading days (LIQ-01 to LIQ-04, FEAT-248)."""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

Grade = Literal["liquid", "active", "thin", "noTrades"]
Outcome = Literal["read", "noFile"]
DAYS_NEEDED = 30
LATEST = 5
STEPS: tuple[tuple[int, Grade], ...] = ((15, "liquid"), (5, "active"), (1, "thin"), (0, "noTrades"))
SATURDAY = 5
ONE = dt.timedelta(days=1)


@dataclass(frozen=True)
class Trade:
    on: dt.date
    bonds: int
    value_minor: int
    count: int
    price_minor: int | None


@dataclass(frozen=True)
class Liquidity:
    """`days` are the trading days that were read, the newest first; `trades` those of the bond, the newest first."""

    days: tuple[dt.date, ...] = ()
    trades: tuple[Trade, ...] = ()
    reading: bool = False

    @property
    def grade(self) -> Grade | None:
        return grade_of(len(self.trades), len(self.days))


def grade_of(traded: int, known: int) -> Grade | None:
    """A grade only with all 30 trading days: a missing file is not a day without trades."""
    return next(name for least, name in STEPS if traded >= least) if known >= DAYS_NEEDED else None


def before(on: dt.date) -> dt.date:
    """The weekday before: NSE has no files for Saturday and Sunday."""
    on -= ONE
    while on.weekday() >= SATURDAY:
        on -= ONE
    return on


def days_that_count(known: Mapping[dt.date, Outcome]) -> tuple[dt.date, ...]:
    """The latest 30 trading days without a gap between them.

    While newer days are still being read, the last whole row of 30 days stays the one that counts."""
    rows = rows_of(known)
    whole = [row for row in rows if len(row) == DAYS_NEEDED]
    return (whole or rows or [()])[0]


def rows_of(known: Mapping[dt.date, Outcome]) -> list[tuple[dt.date, ...]]:
    """The days that were read, cut where a weekday was never asked; at most 30 in a row, the newest row first."""
    rows: list[list[dt.date]] = []
    last: dt.date | None = None
    for on in sorted((one for one, outcome in known.items() if outcome == "read"), reverse=True):
        if last is None or not joined(last, on, known):
            rows.append([])
        if len(rows[-1]) < DAYS_NEEDED:
            rows[-1].append(on)
        last = on
    return [tuple(row) for row in rows]


def joined(later: dt.date, earlier: dt.date, known: Mapping[dt.date, Outcome]) -> bool:
    on = before(later)
    while on > earlier:
        if known.get(on) != "noFile":
            return False
        on = before(on)
    return True


def average(trades: Sequence[Trade]) -> int | None:
    """Bonds on a day with trades, rounded half up."""
    if not trades:
        return None
    return max(1, (2 * sum(one.bonds for one in trades) + len(trades)) // (2 * len(trades)))
