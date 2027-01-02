"""A goal: its months, what the linked bonds bring to each of them, and its state. The months count, never the days."""

import datetime as dt
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

Health = Literal["achieved", "behind", "dueSoon", "onTrack"]
MonthState = Literal["met", "missed", "open", "later", "notCounted"]
SOON_MONTHS = 3
FIRST_YEAR, LAST_YEAR = 2000, 2060
MOST_MONTHS = (LAST_YEAR - FIRST_YEAR + 1) * 12  # the contract names it too; a goal of the old app keeps to it as well
MOST_MINOR = 9_007_199_254_740_991  # the largest amount of the contract


@dataclass(frozen=True)
class Goal:
    """`made_on` is the day in India on which the goal was stored."""

    name: str
    start_on: dt.date
    end_on: dt.date
    monthly_minor: int
    made_on: dt.date
    archived: bool = False


@dataclass(frozen=True)
class Paid:
    """A saved payment; an early exit has its proceeds as the amount, "Not for me" has 0.

    `credit_on` is empty for a payment of the old app."""

    month: str
    kind: str
    received_minor: int
    principal_minor: int
    credit_on: dt.date | None = None


@dataclass(frozen=True)
class Linked:
    """A bond that is linked to the goal."""

    purchase_on: dt.date
    invested_minor: int
    paid: tuple[Paid, ...] = ()


@dataclass(frozen=True)
class Side:
    """What was invested and what came back as interest: in a month, or before or after the goal."""

    invested_minor: int
    returns_minor: int

    @property
    def total_minor(self) -> int:
        return self.invested_minor + self.returns_minor


NOTHING = Side(0, 0)


@dataclass(frozen=True)
class MonthRow:
    """Below its amount, `open` is this month, and `notCounted` one that was over before the goal was made."""

    month: str
    invested_minor: int
    returns_minor: int
    running_minor: int
    state: MonthState


@dataclass(frozen=True)
class Progress:
    """`missed` is filled for a completed or archived goal too; the page does not show it there."""

    rows: tuple[MonthRow, ...]
    before: Side
    after: Side
    saved_minor: int
    target_minor: int
    completed: int
    missed: tuple[str, ...]
    health: Health | None


def month_of(on: dt.date) -> str:
    return on.isoformat()[:7]


def month_count(on: dt.date) -> int:
    return on.year * 12 + on.month - 1


def length_of(start_on: dt.date, end_on: dt.date) -> int:
    """How many months a goal has, the first and the last one included."""
    return month_count(end_on) - month_count(start_on) + 1


def months_of(start_on: dt.date, end_on: dt.date) -> tuple[str, ...]:
    """Every month from the first to the last one, both included."""
    counts = range(month_count(start_on), month_count(end_on) + 1)
    return tuple(f"{count // 12:04}-{count % 12 + 1:02}" for count in counts)


def hides_principal(kind: str, principal_minor: int, credit_on: dt.date | None) -> bool:
    """A maturity of the old app: it was saved without its principal and without a day, and brought all that was left (D-07).

    This is the one place of this rule; the Portfolio asks here too."""
    return kind == "maturityRedemption" and principal_minor == 0 and credit_on is None


def interest_of(paid: Paid, invested_minor: int) -> int:
    """The return in a payment: the amount without principal. An early exit brings none.

    For a maturity of the old app the invested amount stands for the principal (D-07)."""
    if paid.kind == "earlyExit":
        return 0
    principal = paid.principal_minor
    if hides_principal(paid.kind, principal, paid.credit_on):
        principal = invested_minor
    return max(0, paid.received_minor - principal)


def by_month(linked: Iterable[Linked]) -> dict[str, Side]:
    """What was invested and what came back as interest, by month."""
    found: dict[str, Side] = defaultdict(lambda: NOTHING)
    for one in linked:
        bought = month_of(one.purchase_on)
        found[bought] = added([found[bought], Side(one.invested_minor, 0)])
        for paid in one.paid:
            found[paid.month] = added([found[paid.month], Side(0, interest_of(paid, one.invested_minor))])
    return dict(found)


def added(sides: Iterable[Side]) -> Side:
    invested = returns = 0
    for one in sides:
        invested, returns = invested + one.invested_minor, returns + one.returns_minor
    return Side(invested, returns)


def month_rows(goal: Goal, money: Mapping[str, Side], today: dt.date) -> tuple[MonthRow, ...]:
    """Each month with the running total, which begins with the money from before the goal."""
    months = months_of(goal.start_on, goal.end_on)
    running, rows = added(one for month, one in money.items() if month < months[0]).total_minor, []
    for month in months:
        one = money.get(month, NOTHING)
        running += one.total_minor
        state = state_of(goal, month, one.total_minor, today)
        rows.append(MonthRow(month, one.invested_minor, one.returns_minor, running, state))
    return tuple(rows)


def state_of(goal: Goal, month: str, reached_minor: int, today: dt.date) -> MonthState:
    """A month before the one in which the goal was made is never missed."""
    now = month_of(today)
    if reached_minor >= goal.monthly_minor:
        return "met"
    if month > now:
        return "later"
    if month == now:
        return "open"
    return "missed" if month >= month_of(goal.made_on) else "notCounted"


def progress_of(goal: Goal, linked: Iterable[Linked], today: dt.date) -> Progress:
    money = by_month(linked)
    rows = month_rows(goal, money, today)
    after = added(one for month, one in money.items() if month > rows[-1].month)
    saved = rows[-1].running_minor + after.total_minor
    missed = tuple(one.month for one in rows if one.state == "missed")
    return Progress(
        rows,
        added(one for month, one in money.items() if month < rows[0].month),
        after,
        saved,
        goal.monthly_minor * len(rows),
        sum(one.state == "met" for one in rows),
        missed,
        health_of(goal, saved, len(missed), today),
    )


def health_of(goal: Goal, saved_minor: int, missed: int, today: dt.date) -> Health | None:
    """The first that fits; an archived goal has none, its status says so."""
    if goal.archived:
        return None
    if saved_minor >= goal.monthly_minor * len(months_of(goal.start_on, goal.end_on)):
        return "achieved"
    if missed:
        return "behind"
    return "dueSoon" if month_count(goal.end_on) - month_count(today) <= SOON_MONTHS else "onTrack"


def same_name(one: Goal, other: Goal) -> bool:
    """The same name, whatever its capital letters, with the same months: the second one is refused."""
    names = {goal.name.strip().casefold() for goal in (one, other)}
    months = {(month_of(goal.start_on), month_of(goal.end_on)) for goal in (one, other)}
    return len(names) == len(months) == 1


def slips(goal: Goal) -> list[tuple[str, str]]:
    """What is wrong in a goal that the owner wants to save: the field and the reason."""
    found = []
    if not any(sign.isalnum() for sign in goal.name):
        found.append(("/name", "needs a letter or a number"))
    for field, on in (("/startDate", goal.start_on), ("/endDate", goal.end_on)):
        if not FIRST_YEAR <= on.year <= LAST_YEAR:
            found.append((field, f"must be from {FIRST_YEAR} to {LAST_YEAR}"))
    months = length_of(goal.start_on, goal.end_on)
    if months < 2:
        found.append(("/endDate", "must be a month after the start date"))
    if goal.monthly_minor < 1:
        found.append(("/monthlyAmount", "must be above 0"))
    elif goal.monthly_minor * months > MOST_MINOR:
        found.append(("/monthlyAmount", "is too large"))
    return found
