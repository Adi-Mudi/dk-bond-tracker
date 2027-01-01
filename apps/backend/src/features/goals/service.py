"""The goals for the features above them. Each function runs inside the caller's transaction and gets today from it."""

import datetime as dt
from dataclasses import dataclass

from backend.src.features.goals import repository, rules
from backend.src.shared.db import Connection
from backend.src.shared.errors import NotFound, RuleViolated

INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))  # the one of sync/evidence.py; this feature may not import sync


@dataclass(frozen=True)
class Short:
    """A goal on the page of a bond. `health` is empty for an archived goal."""

    row: str
    name: str
    saved_minor: int
    status: repository.Status
    health: rules.Health | None


def open_goal(conn: Connection, row: str, today: dt.date) -> repository.Goal:
    """The goal when it may get a bond; an archived or a completed one may not."""
    one = known(conn, row)
    if one.status != "active" or progress(conn, one, today).health == "achieved":
        raise RuleViolated("This goal is not open any more.", errors=[("/goalId", "must be an open goal")])
    return one


def short(conn: Connection, row: str, today: dt.date) -> Short:
    one = known(conn, row)
    found = progress(conn, one, today)
    return Short(one.row, one.name, found.saved_minor, one.status, found.health)


def known(conn: Connection, row: str) -> repository.Goal:
    found = repository.goal(conn, row)
    if found is None:
        raise NotFound("No goal with this id exists.")
    return found


def progress(conn: Connection, one: repository.Goal, today: dt.date) -> rules.Progress:
    return rules.progress_of(for_rules(one), linked(repository.money_of_goals(conn, [one.row])[one.row]), today)


def for_rules(one: repository.Goal) -> rules.Goal:
    made_on = dt.datetime.fromtimestamp(one.created_at / 1000, INDIA).date()
    return rules.Goal(one.name, one.start_on, one.end_on, one.monthly, made_on, one.status == "archived")


def linked(money: repository.Money) -> list[rules.Linked]:
    """Each bond with its own payments. An early exit has no amounts, only its proceeds."""
    return [
        rules.Linked(
            bond.purchase_on,
            bond.invested,
            tuple(
                rules.Paid(one.month, one.kind, one.received or one.proceeds or 0, one.principal or 0)
                for one in money.paid
                if one.holding == bond.holding
            ),
        )
        for bond in money.bought
    ]
