"""A bought bond: its planned and saved payments in one list, its state, and the numbers of its page."""

import datetime as dt
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Literal

from backend.src.features.goals.rules import hides_principal
from backend.src.features.portfolio.money import Kind, Payout, half_up, xirr
from backend.src.features.portfolio.plan import Terms, month_count, payouts
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.moves import read_moves
from backend.src.features.sync.payouts import SOON_DAYS
from backend.src.features.sync.rating_story import fall_of, newest_low, rows_by_agency
from backend.src.features.sync.rules import day_in_month

LineState = Literal["paid", "notForMe", "due", "scheduled"]
StateName = Literal["Danger", "Maturing", "On-going", "Matured"]
Reason = Literal["missedPayout", "ratingLowered"]
STATES: tuple[StateName, ...] = ("Danger", "Maturing", "On-going", "Matured")  # the order of the list
FIRST_YEAR, LAST_YEAR, MOST_YEARS = 2024, 2030, 200  # of the list of years
PERCENT_PARTS = 10_000  # a percent with four decimals as a whole number


@dataclass(frozen=True)
class Holding:
    """A bought bond. `facts` holds what counts for it: the own value of the owner, else the one of the websites.

    `own` holds only the own values, by the names of the columns."""

    row: str
    bond: str
    isin: str
    company: str
    company_name: str | None
    goal: str | None
    purchase_on: dt.date
    quantity: int
    invested: int
    credit_day: int | None
    broker: str | None
    broker_ref: str | None
    version: int
    start_on: dt.date | None
    facts: Mapping[str, Any]
    shown: Mapping[str, Any]
    own: Mapping[str, Any]


@dataclass(frozen=True)
class Payment:
    """A saved payment. An early exit has no amounts but `proceeds`; every other one has all three amounts.

    `not_for_me`: the seller of the bond got this first payout; the month is done and all amounts are 0."""

    row: str
    month: str
    cycle: int
    kind: str
    received: int | None
    tds: int | None
    principal: int | None
    credit_on: dt.date | None
    remarks_chip: str | None
    note: str | None
    exit_on: dt.date | None
    proceeds: int | None
    exit_reason: str | None
    exit_remark: str | None
    recorded_at: int
    version: int
    not_for_me: bool


@dataclass(frozen=True)
class Saved:
    """A payment the owner saved for a month. An early exit has its proceeds as the amount and its exit day as the day."""

    month: str
    kind: Kind
    received_minor: int
    principal_minor: int
    tds_minor: int
    paid_on: dt.date | None = None
    not_for_me: bool = False

    @property
    def finishes(self) -> bool:
        return self.kind in ("maturityRedemption", "earlyExit") and not self.not_for_me


@dataclass(frozen=True)
class Line:
    """One month of the payment list: `on` is the planned day, without a plan the day of the payment."""

    month: str
    on: dt.date
    state: LineState
    planned: Payout | None = None
    saved: Saved | None = None

    @property
    def amount_minor(self) -> int:
        """What came, or what is expected after TDS."""
        if self.saved:
            return self.saved.received_minor
        return self.planned.total_minor if self.planned else 0

    @property
    def paid_on(self) -> dt.date:
        """A payment of the old app has no day of its own."""
        return self.saved.paid_on if self.saved and self.saved.paid_on else self.on


@dataclass(frozen=True)
class State:
    name: StateName
    reason: Reason | None = None


@dataclass(frozen=True)
class Fallen:
    agency: str
    name: str | None
    before: str | None
    to: str
    on: dt.date | None


@dataclass(frozen=True)
class Bought:
    """A bought bond with all that is worked out of it for one day. `is_repaid`: all its principal came."""

    terms: Terms
    planned: tuple[Payout, ...]
    lines: tuple[Line, ...]
    state: State
    fall: Fallen | None = None
    is_repaid: bool = False

    @property
    def finish(self) -> Saved | None:
        """The payment that ended the bond."""
        ending = finish_of(self.lines, is_repaid=self.is_repaid)
        return ending.saved if ending else None

    @property
    def coming(self) -> Line | None:
        return next((one for one in self.lines if one.state == "scheduled"), None)


def worked_out(terms: Terms, saved: Sequence[Saved], ratings: Sequence[Sentence], today: dt.date) -> Bought:
    planned = without_what_came(payouts(terms, today), saved)
    found, fall = lines(planned, saved, today), fall_since(terms.purchase_on, ratings)
    is_repaid = terms.principal_minor > 0 and left_of(terms.principal_minor, saved) == 0
    state = state_of(found, fall, terms.maturity_on, today, is_repaid=is_repaid)
    return Bought(terms, planned, found, state, fall, is_repaid)


def without_what_came(planned: Sequence[Payout], saved: Sequence[Saved]) -> tuple[Payout, ...]:
    """The last payout brings only the principal that no other payment brought; one that brings nothing is not waited for."""
    months = {one.month for one in saved}
    found = [last_of(one, saved) if one.ends else one for one in planned]
    return tuple(one for one in found if one.gross_minor or one.principal_minor or one.month in months)


def last_of(planned: Payout, saved: Sequence[Saved]) -> Payout:
    """After an early exit the last payout is interest like every other one: the sale brought the principal."""
    if any(one.kind == "earlyExit" and one.month != planned.month for one in saved):
        return replace(planned, principal_minor=0)
    return replace(planned, principal_minor=left_of(planned.principal_minor, saved, planned.month), is_last=True)


def left_of(principal_minor: int, saved: Iterable[Saved], but_month: str = "") -> int:
    """What a bond still has of its principal after the payments of all other months."""
    others = [one for one in saved if one.month != but_month]
    if any(hides_principal(one.kind, one.principal_minor, one.paid_on) for one in others):
        return 0
    return max(0, principal_minor - sum(one.principal_minor for one in others))


def lines(planned: Iterable[Payout], saved: Iterable[Saved], today: dt.date) -> tuple[Line, ...]:
    """A saved payment stands in the place of the planned one of its month; a finished bond plans nothing more.

    In the order of the planned days; the sale or the maturity that ended the bond stands last."""
    by_month = {one.month: one for one in saved}
    finish = next((one for one in by_month.values() if one.finishes), None)
    kept = [one for one in planned if one.month in by_month or not is_over(one, finish)]
    found = [line_of(one, by_month.get(one.month), today) for one in kept]
    for month in by_month.keys() - {one.month for one in kept}:
        one = by_month[month]
        found.append(Line(month, one.paid_on or dt.date.fromisoformat(f"{month}-01"), state_of_saved(one), None, one))
    return tuple(sorted(found, key=lambda line: (bool(line.saved and line.saved.finishes), line.on, line.month)))


def is_over(planned: Payout, finish: Saved | None) -> bool:
    """After a maturity its month is the border, after an early exit its day (D-12)."""
    if finish is None:
        return False
    if finish.kind == "earlyExit" and finish.paid_on:
        return planned.on > finish.paid_on
    return planned.month > finish.month


def line_of(planned: Payout, saved: Saved | None, today: dt.date) -> Line:
    state: LineState = "due" if planned.on < today else "scheduled"
    return Line(planned.month, planned.on, state_of_saved(saved) if saved else state, planned, saved)


def state_of_saved(saved: Saved) -> LineState:
    return "notForMe" if saved.not_for_me else "paid"


def finish_of(found: Sequence[Line], *, is_repaid: bool = False) -> Line | None:
    """The maturity or the early exit. Without one the bond ends with its last payment when all principal came and nothing
    is open."""
    final = next((one for one in found if one.saved and one.saved.finishes), None)
    if final or not is_repaid or any(one.state in ("due", "scheduled") for one in found):
        return final
    return max((one for one in found if one.state == "paid"), key=lambda one: (one.paid_on, one.month), default=None)


def state_of(
    found: Sequence[Line], fall: Fallen | None, end: dt.date | None, today: dt.date, *, is_repaid: bool = False
) -> State:
    """The first that fits: Matured, Danger, Maturing, On-going."""
    if finish_of(found, is_repaid=is_repaid):
        return State("Matured")
    if any(one.state == "due" for one in found):
        return State("Danger", "missedPayout")
    if fall:
        return State("Danger", "ratingLowered")
    return State("Maturing" if end and (end - today).days <= SOON_DAYS else "On-going")


def fall_since(purchase_on: dt.date, ratings: Sequence[Sentence]) -> Fallen | None:
    """The newest lowering from the day of the purchase on that its own agency did not take back (D-13, D-14).

    `ratings` are the stored sentences of the bond, as for the Danger of the Watchlist. A lowering without a day counts from
    the day it was first seen."""
    since = [
        (own[0].rating, fall.low)
        for own in rows_by_agency(ratings).values()
        if (fall := fall_of(own, read_moves(own))) and fall.low and fall.low.day >= purchase_on
    ]
    if not since:
        return None
    rating, low = max(since, key=lambda pair: newest_low(pair[1]))
    return Fallen(rating.agency, rating.name, low.before.text if low.before else None, low.to.text, low.to.on)


def last_or_next(found: Sequence[Line], *, is_repaid: bool = False) -> Line | None:
    """The payout of the card: the sale or the maturity of a finished bond, else the first missed one, else the next one.

    Only its own day says when it was, never the planned day of a payout beside it (PF-H3)."""
    due = next((one for one in found if one.state == "due"), None)
    coming = next((one for one in found if one.state == "scheduled"), None)
    return finish_of(found, is_repaid=is_repaid) or due or coming


def received(found: Iterable[Line]) -> int:
    return sum(one.saved.received_minor for one in found if one.saved)


def returned(found: Iterable[Line], invested_minor: int) -> int | None:
    """Received of Invested in percent, also above 100, with four decimals as a whole number; None without an amount."""
    return half_up(received(found) * 100 * PERCENT_PARTS, invested_minor) if invested_minor else None


def next_12_months(found: Iterable[Line], today: dt.date) -> tuple[Payout, ...]:
    """The payouts to come until the same day next year."""
    until = day_in_month(month_count(today) + 12, today.day)
    return tuple(one.planned for one in found if one.state == "scheduled" and one.planned and one.on <= until)


def yearly_return(
    purchase_on: dt.date, invested_minor: int, found: Sequence[Line], today: dt.date, *, is_repaid: bool = False
) -> float | None:
    """XIRR in percent; an open bond counts today with its invested amount. None without a saved payment."""
    came = [
        (max(one.paid_on, purchase_on), one.saved.received_minor) for one in found if one.saved and one.state == "paid"
    ]
    if not came:
        return None
    finished = finish_of(found, is_repaid=is_repaid)
    return xirr([(purchase_on, -invested_minor), *came, *([] if finished else [(today, invested_minor)])])


def month_of(count: int) -> str:
    """The month of a number of month_count."""
    return f"{count // 12:04}-{count % 12 + 1:02}"


def columns(year: int, today: dt.date) -> tuple[str, ...]:
    """This year: this month, the next three, then back to January; another year from January to December."""
    first = year * 12
    if year != today.year:
        return tuple(month_of(first + month) for month in range(12))
    now = month_count(today)
    return tuple(month_of(one) for one in (*range(now, now + 4), *range(now - 1, first - 1, -1)))


def years_of(found: Iterable[Bought]) -> tuple[int, ...]:
    """From 2024 or the first purchase to 2030 or the last payout."""
    bought = list(found)
    first = min([FIRST_YEAR, *(one.terms.purchase_on.year for one in bought)])
    last = max([LAST_YEAR, *(int(max(line.month for line in one.lines)[:4]) for one in bought if one.lines)])
    return tuple(range(first, min(last, first + MOST_YEARS - 1) + 1))


def last_month(one: Bought) -> str | None:
    """The last month in which the owner has the bond; an exit can stand in the cell of an earlier month than its day."""
    if one.finish:
        sold_on = one.finish.paid_on if one.finish.kind == "earlyExit" else None
        return max(one.finish.month, sold_on.isoformat()[:7]) if sold_on else one.finish.month
    return one.terms.maturity_on.isoformat()[:7] if one.terms.maturity_on else None
