"""A goal: its months, what the linked bonds bring to each of them, and its state. The months count, never the days."""

import datetime as dt
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

Health = Literal["achieved", "behind", "dueSoon", "onTrack"]
MonthState = Literal["met", "missed", "open", "later"]
SOON_MONTHS = 3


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
    """A saved payment; an early exit has its proceeds as the amount, "Not for me" has 0."""

    month: str
    kind: str
    received_minor: int
    principal_minor: int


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
    """`open` is this month, or a month that was over before the goal was made, below its amount."""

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


def months_of(start_on: dt.date, end_on: dt.date) -> tuple[str, ...]:
    """Every month from the first to the last one, both included."""
    counts = range(month_count(start_on), month_count(end_on) + 1)
    return tuple(f"{count // 12:04}-{count % 12 + 1:02}" for count in counts)


def interest_of(paid: Paid, invested_minor: int) -> int:
    """The return in a payment: the amount without principal. An early exit brings none.

    Only the old app saved a maturity without its principal: there the invested amount stands for it (D-07)."""
    if paid.kind == "earlyExit":
        return 0
    principal = paid.principal_minor
    if paid.kind == "maturityRedemption" and principal == 0:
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
    return "missed" if month_of(goal.made_on) <= month < now else "open"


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
