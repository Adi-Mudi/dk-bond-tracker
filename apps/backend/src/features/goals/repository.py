"""The only statements that write the goals. Each function runs inside the caller's transaction.

The money of a goal is read here from the tables of the Portfolio; nothing of them is written. Money is whole paise."""

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

Status = Literal["active", "achieved", "archived"]
GOAL = (
    "SELECT id, goal_name, monthly_amount_minor, start_on, end_on, note, goal_status, created_at, updated_at, row_version"
    " FROM goal"
)
GOALS = GOAL + " ORDER BY start_on, id"
GOAL_OF = GOAL + " WHERE id = ?"
ADD = (
    "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, note, goal_status,"
    " created_at, updated_at)"
    " VALUES (:id, :goal_name, :monthly_amount_minor, :start_on, :end_on, :note, :goal_status, :now, :now)"
)
CHANGE = (
    "UPDATE goal SET goal_name = :goal_name, monthly_amount_minor = :monthly_amount_minor, start_on = :start_on,"
    " end_on = :end_on, note = :note, updated_at = :now WHERE id = :row AND row_version = :version"
)
SET_STATUS = "UPDATE goal SET goal_status = ?, updated_at = ? WHERE id = ? AND row_version = ?"
BOUGHT = (
    "SELECT p.goal_id, h.bond_position_id, b.isin, f.company_name, f.coupon_percent, h.purchase_on, h.invested_minor"
    " FROM json_each(?) a CROSS JOIN bond_position p ON p.goal_id = a.value"
    " JOIN holding h ON h.bond_position_id = p.id JOIN bond_instrument b ON b.id = p.bond_instrument_id"
    " JOIN v_bond_fact f ON f.bond_position_id = p.id ORDER BY a.key, h.purchase_on, h.bond_position_id"
)
PAID = (
    "SELECT p.goal_id, m.holding_id, m.payout_month, m.payment_type, m.received_minor, m.tds_minor, m.principal_minor,"
    " m.credit_on, m.exit_on, m.liquidation_proceeds_minor, m.is_not_for_me"
    " FROM json_each(?) a CROSS JOIN bond_position p ON p.goal_id = a.value"
    " CROSS JOIN v_payment m ON m.holding_id = p.id WHERE m.is_paid ORDER BY a.key, m.payout_month, m.holding_id"
)


@dataclass(frozen=True)
class Goal:
    row: str
    name: str
    monthly: int
    start_on: dt.date
    end_on: dt.date
    note: str | None
    status: Status
    created_at: int
    updated_at: int
    version: int


@dataclass(frozen=True)
class Bought:
    holding: str
    isin: str
    company_name: str | None
    coupon_percent: int | None
    purchase_on: dt.date
    invested: int


@dataclass(frozen=True)
class Paid:
    """A saved payment of a linked bond. An early exit has only `proceeds`.

    A maturity with the principal 0 is one of the old app, which did not keep the principal (D-07), or all of it came before.
    `not_for_me`: the seller of the bond got this first payout; the month is done and all amounts are 0."""

    holding: str
    month: str
    kind: str
    received: int | None
    tds: int | None
    principal: int | None
    credit_on: dt.date | None
    exit_on: dt.date | None
    proceeds: int | None
    not_for_me: bool


@dataclass(frozen=True)
class Money:
    bought: list[Bought] = field(default_factory=list)
    paid: list[Paid] = field(default_factory=list)


def as_goal(row: Sequence[Any]) -> Goal:
    """The columns of GOAL stand in the order of the fields."""
    values = list(row)
    values[3], values[4] = day(row[3]), day(row[4])
    return Goal(*values)


def day(text: str | None) -> dt.date | None:
    return dt.date.fromisoformat(text) if text else None


def goals(conn: sqlite3.Connection) -> list[Goal]:
    return [as_goal(row) for row in conn.execute(GOALS)]


def goal(conn: sqlite3.Connection, row: str) -> Goal | None:
    found = conn.execute(GOAL_OF, (row,)).fetchone()
    return as_goal(found) if found else None


def money_of_goals(conn: sqlite3.Connection, rows: Sequence[str]) -> dict[str, Money]:
    """What was bought and what was paid for each of these goals, in two reads."""
    found = {row: Money() for row in rows}
    asked = (json.dumps(list(found)),)
    for of, holding, isin, name, coupon, bought_on, invested in conn.execute(BOUGHT, asked):
        found[of].bought.append(Bought(holding, isin, name, coupon, dt.date.fromisoformat(bought_on), invested))
    for of, *values in conn.execute(PAID, asked):
        values[6], values[7], values[-1] = day(values[6]), day(values[7]), bool(values[-1])
        found[of].paid.append(Paid(*values))
    return found


def add(conn: sqlite3.Connection, values: Mapping[str, object], now_ms: int) -> None:
    conn.execute(ADD, {**values, "now": now_ms})


def change(conn: sqlite3.Connection, one: Goal, values: Mapping[str, object], now_ms: int) -> bool:
    """False when the goal was changed since it was read: nothing is stored then."""
    told = {**values, "now": now_ms, "row": one.row, "version": one.version}
    return conn.execute(CHANGE, told).rowcount == 1


def set_status(conn: sqlite3.Connection, one: Goal, status: Status, now_ms: int) -> bool:
    """False when the goal was changed since it was read: nothing is stored then."""
    return conn.execute(SET_STATUS, (status, now_ms, one.row, one.version)).rowcount == 1
