"""Months left, interest payments left and the next interest of a bond: the one count of the app (ILF-10, FEAT-247)."""

import calendar
import datetime as dt
from dataclasses import dataclass

from backend.src.features.sync.rules import MONTHS, NextInterest, SourceFacts, day_in_month

SOON_DAYS = 90


@dataclass(frozen=True)
class PayoutPlan:
    maturity_on: dt.date | None = None
    no_end_date: bool = False
    ended: bool = False
    months_left: int | None = None
    days_left: int | None = None
    payments_left: int | None = None
    coming: NextInterest | None = None

    @property
    def ends_soon(self) -> bool:
        return self.days_left is not None and self.days_left <= SOON_DAYS


def plan_of(facts: SourceFacts, coming: NextInterest | None, today: dt.date) -> PayoutPlan:
    """`coming` is the next interest that rules.next_interest found for the same facts."""
    end = facts.maturity_on
    if end is None:
        return PayoutPlan(no_end_date=bool(facts.no_end_date), coming=coming)
    if end < today:
        return PayoutPlan(end, ended=True, payments_left=0)
    if facts.payout_cycle == "atMaturity" and facts.coupon_percent != 0:
        coming = NextInterest(end, estimated=False)
    months, days = time_left(end, today)
    return PayoutPlan(
        end,
        months_left=months,
        days_left=days,
        payments_left=payments_left(facts, coming, end),
        coming=coming,
    )


def time_left(end: dt.date, today: dt.date) -> tuple[int, int]:
    """Whole months and days until a day that has not passed."""
    return months_left(today, end), (end - today).days


def months_left(today: dt.date, end: dt.date) -> int:
    """Whole months. From the last day of a month, or a later day than the last month has, to its last day is whole too."""
    last = calendar.monthrange(end.year, end.month)[1]
    whole = end.day >= min(today.day, last)
    return (end.year - today.year) * 12 + end.month - today.month - (not whole)


def payments_left(facts: SourceFacts, coming: NextInterest | None, end: dt.date) -> int | None:
    """The payment dates from the next one on; the payment in the month of the end is the last one, on the end."""
    pays = facts.payout_cycle
    if facts.coupon_percent == 0:
        return 0
    if pays == "atMaturity":
        return 1
    if pays is None or coming is None:
        return None
    first, last = (on.year * 12 + on.month - 1 for on in (coming.on, end))
    steps = range(first, last, MONTHS[pays])
    return sum(1 for month in steps if day_in_month(month, facts.credit_day or coming.on.day) < end) + 1
