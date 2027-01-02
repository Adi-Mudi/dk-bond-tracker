"""The only statements for the holdings and their payments. Each function runs inside the caller's transaction.

Money is whole paise, a percent is percent × 10,000, as in the database."""

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.portfolio.rules import Holding, Payment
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
SHOWN = (
    "bond_name",
    "series",
    "exchange",
    "offered_yield_percent",
    "source_note",
    "goal_name",
    "created_at",
    "updated_at",
)
HOLDING = (
    "SELECT h.bond_position_id, p.bond_instrument_id, b.isin, b.issuer_company_id, f.company_name, p.goal_id,"
    " h.purchase_on, h.quantity, h.invested_minor, h.credit_day, p.broker_name, h.broker_ref, h.row_version, b.start_on,"
    " f.issuer_type, f.listing_status, f.is_secured, f.face_value_minor, f.coupon_percent, f.payout_cycle, f.credit_day,"
    " f.maturity_on, f.has_no_end_date, b.bond_name, b.series, b.exchange, p.offered_yield_percent, p.source_note,"
    " g.goal_name, p.saved_at, max(p.updated_at, h.updated_at), p.own_values"
    " FROM holding h JOIN bond_position p ON p.id = h.bond_position_id"
    " JOIN bond_instrument b ON b.id = p.bond_instrument_id JOIN v_bond_fact f ON f.bond_position_id = p.id"
    " LEFT JOIN goal g ON g.id = p.goal_id"
)
HOLDINGS = HOLDING + " ORDER BY h.purchase_on, h.bond_position_id"
HOLDING_OF = HOLDING + " WHERE h.bond_position_id = ?"
WATCHED = (
    "SELECT p.id, coalesce(p.limit_override_minor, s.company_limit_minor) + s.company_limit_buffer_minor, b.start_on,"
    " f.issuer_type, f.listing_status, f.is_secured, f.face_value_minor, f.coupon_percent, f.payout_cycle, f.credit_day,"
    " f.maturity_on, f.has_no_end_date"
    " FROM watchlist_entry w JOIN bond_position p ON p.id = w.bond_position_id"
    " JOIN bond_instrument b ON b.id = p.bond_instrument_id JOIN v_bond_fact f ON f.bond_position_id = p.id"
    " CROSS JOIN app_settings s WHERE p.id = ? AND NOT EXISTS (SELECT 1 FROM holding h WHERE h.bond_position_id = p.id)"
)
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
class WatchedBond:
    """A bond that can be moved to the Portfolio, with the highest amount for its company."""

    row: str
    most: int
    start_on: dt.date | None
    facts: Mapping[str, Any]


def day(text: str | None) -> dt.date | None:
    return dt.date.fromisoformat(text) if text else None


def as_holding(row: Sequence[Any]) -> Holding:
    """The columns of HOLDING stand in the order of the fields."""
    facts, shown, own = row[14:23], row[23:31], row[31]
    values: list[Any] = [*row[:14], dict(zip(FACTS, facts, strict=True)), dict(zip(SHOWN, shown, strict=True))]
    values[6], values[13] = day(row[6]), day(row[13])
    values.append(json.loads(own) if own else {})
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


def watched_bond(conn: sqlite3.Connection, row: str) -> WatchedBond | None:
    found = conn.execute(WATCHED, (row,)).fetchone()
    return WatchedBond(found[0], found[1], day(found[2]), dict(zip(FACTS, found[3:], strict=True))) if found else None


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
