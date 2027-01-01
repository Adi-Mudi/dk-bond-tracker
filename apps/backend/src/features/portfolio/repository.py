"""The only statements for the holdings and their payments. Each function runs inside the caller's transaction.

Money is whole paise, a percent is percent × 10,000, as in the database."""

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.shared.ids import new_id

FACTS = (
    "issuer_type",
    "listing_status",
    "is_secured",
    "face_value_minor",
    "coupon_percent",
    "payout_cycle",
    "credit_day",
    "maturity_on",
    "has_no_end_date",
)
HOLDING = (
    "SELECT h.bond_position_id, p.bond_instrument_id, b.isin, b.issuer_company_id, f.company_name, p.goal_id,"
    " h.purchase_on, h.quantity, h.invested_minor, h.credit_day, p.broker_name, h.broker_ref, h.row_version, b.start_on,"
    " f.issuer_type, f.listing_status, f.is_secured, f.face_value_minor, f.coupon_percent, f.payout_cycle, f.credit_day,"
    " f.maturity_on, f.has_no_end_date"
    " FROM holding h JOIN bond_position p ON p.id = h.bond_position_id"
    " JOIN bond_instrument b ON b.id = p.bond_instrument_id JOIN v_bond_fact f ON f.bond_position_id = p.id"
)
HOLDINGS = HOLDING + " ORDER BY h.purchase_on, h.bond_position_id"
HOLDING_OF = HOLDING + " WHERE h.bond_position_id = ?"
PAYMENTS = (
    "SELECT m.holding_id, m.id, m.payout_month, m.cycle_number, m.payment_type, m.received_minor, m.tds_minor,"
    " m.principal_minor, m.credit_on, m.remarks_chip, m.note, m.exit_on, m.liquidation_proceeds_minor,"
    " m.exit_reason_chip, m.exit_remark, m.recorded_at, m.row_version,"
    " m.is_not_for_me"
    " FROM json_each(?) a CROSS JOIN monthly_payment m ON m.holding_id = a.value"
    " WHERE m.recorded_at IS NOT NULL ORDER BY a.key, m.payout_month"
)
NEW_HOLDING: dict[str, object] = dict.fromkeys(
    ("bond_position_id", "purchase_on", "quantity", "invested_minor", "credit_day", "broker_ref")
)
ADD_HOLDING = (
    "INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor, credit_day, broker_ref)"
    " VALUES (:bond_position_id, :purchase_on, :quantity, :invested_minor, :credit_day, :broker_ref)"
)
NEW_PAYMENT: dict[str, object] = {"is_not_for_me": 0} | dict.fromkeys(
    (
        "id",
        "holding_id",
        "payout_month",
        "cycle_number",
        "payment_type",
        "principal_minor",
        "tds_minor",
        "received_minor",
        "credit_on",
        "remarks_chip",
        "note",
        "exit_on",
        "liquidation_proceeds_minor",
        "exit_reason_chip",
        "exit_remark",
        "recorded_at",
    )
)
ADD_PAYMENT = (
    "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor, tds_minor,"
    " received_minor, credit_on, remarks_chip, note, exit_on, liquidation_proceeds_minor, exit_reason_chip, exit_remark,"
    " recorded_at, is_not_for_me) VALUES (:id, :holding_id, :payout_month, :cycle_number, :payment_type, :principal_minor, :tds_minor,"
    " :received_minor, :credit_on, :remarks_chip, :note, :exit_on, :liquidation_proceeds_minor, :exit_reason_chip,"
    " :exit_remark, :recorded_at, :is_not_for_me)"
)


@dataclass(frozen=True)
class Holding:
    """A bought bond. `facts` holds what counts for it: the own value of the owner, else the one of the websites."""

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


def day(text: str | None) -> dt.date | None:
    return dt.date.fromisoformat(text) if text else None


def as_holding(row: Sequence[Any]) -> Holding:
    """The columns of HOLDING stand in the order of the fields."""
    values: list[Any] = [*row[:14], dict(zip(FACTS, row[14:], strict=True))]
    values[6], values[13] = day(row[6]), day(row[13])
    return Holding(*values)


def as_payment(row: Sequence[Any]) -> Payment:
    """The columns of PAYMENTS stand in the order of the fields."""
    values = list(row)
    values[7], values[10], values[-1] = day(row[7]), day(row[10]), bool(row[-1])
    return Payment(*values)


def holdings(conn: sqlite3.Connection) -> list[Holding]:
    return [as_holding(row) for row in conn.execute(HOLDINGS)]


def holding_of(conn: sqlite3.Connection, row: str) -> Holding | None:
    found = conn.execute(HOLDING_OF, (row,)).fetchone()
    return as_holding(found) if found else None


def payments_of(conn: sqlite3.Connection, rows: Sequence[str]) -> dict[str, list[Payment]]:
    """The saved payments of these holdings in the order of their months, in one read."""
    found: dict[str, list[Payment]] = {row: [] for row in rows}
    for holding, *values in conn.execute(PAYMENTS, (json.dumps(list(found)),)):
        found[holding].append(as_payment(values))
    return found


def add_holding(conn: sqlite3.Connection, values: Mapping[str, object]) -> None:
    """The rules of the database hold the limit, the one bought bond of a company and the entries of other brokers."""
    conn.execute(ADD_HOLDING, whole(NEW_HOLDING, values))


def add_payment(conn: sqlite3.Connection, values: Mapping[str, object]) -> None:
    conn.execute(ADD_PAYMENT, whole(NEW_PAYMENT, values))


def add_old_payments(conn: sqlite3.Connection, rows: Sequence[Mapping[str, object]], now_ms: int) -> None:
    """One batch for each bond of the old app: the phone is many times slower than a computer (FEAT-236 XC-5)."""
    conn.executemany(ADD_PAYMENT, [whole(NEW_PAYMENT, {**row, "id": new_id(now_ms)}) for row in rows])


def whole(known: Mapping[str, object], values: Mapping[str, object]) -> dict[str, object]:
    """Every column of the statement; what the caller leaves out is empty, and a name that is no column is a fault."""
    unknown = sorted(values.keys() - known.keys())
    if unknown:
        raise ValueError(f"no such column: {', '.join(unknown)}")
    return {**known, **values}
