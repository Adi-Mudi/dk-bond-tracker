"""What the owner may say at the Move, and what the engine stores of it (FEAT-033). Nothing here reads a clock.

A purchase with its old payouts: each one came, belongs to the seller of the bond, or is not in the list and stays due."""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.portfolio import limits
from backend.src.features.portfolio.money import Payout
from backend.src.features.portfolio.plan import Terms, terms_of
from backend.src.features.portfolio.rules import Bought, worked_out
from backend.src.features.sync.rules import SourceFacts
from backend.src.shared.errors import CompanyLimitExceeded, RuleViolated

OF_AN_AMOUNT = ("amount", "paymentType", "tdsApplied")
NOTE = "Entered at the move"
Form = Mapping[str, Any]


@dataclass(frozen=True)
class Purchase:
    """`old` are the payouts that were due before today, `listed` is what the owner said about them."""

    row: str
    most_minor: int
    invested_minor: int
    credit_day: int | None
    broker_ref: str | None
    bought: Bought
    old: tuple[Payout, ...]
    listed: Sequence[Form]


def purchase_of(row: str, most_minor: int, facts: SourceFacts, form: Form, today: dt.date) -> Purchase:
    """The values of the form, every wrong one at once. The maximum and the list come later: see `payments_of`."""
    on, credit_day = limits.day_of(form["executionDate"], "executionDate"), form.get("creditDay")
    terms = terms_of(facts, on, form["quantity"], credit_day)
    invested = int(form["amount"]["amountMinor"])
    wrong: list[tuple[str, str]] = []
    old: tuple[Payout, ...] = ()
    if form.get("limitOverride") is not None:
        wrong.append(("limitOverride", "is not offered: the limit is the same for every company"))
    if invested <= 0:
        wrong.append(("amount", limits.WORDS["notPositive"]))
    try:
        old = limits.to_ask(terms, today, "/executionDate")
    except RuleViolated as error:
        wrong += [(one["field"][1:], one["message"]) for one in error.errors]
    limits.refuse(wrong)
    broker = form.get("brokerRef", "").strip() or None
    bought = worked_out(terms, (), (), today)
    return Purchase(row, most_minor, invested, credit_day, broker, bought, old, form.get("payouts", ()))


def holding_of(one: Purchase) -> dict[str, object]:
    """The columns of the holding. The database holds the maximum too; this answer says which rule it was."""
    if one.invested_minor > one.most_minor:
        raise CompanyLimitExceeded
    terms: Terms = one.bought.terms
    return {
        "bond_position_id": one.row,
        "purchase_on": terms.purchase_on.isoformat(),
        "quantity": terms.quantity,
        "invested_minor": one.invested_minor,
        "credit_day": one.credit_day,
        "broker_ref": one.broker_ref,
    }


def payments_of(one: Purchase) -> list[dict[str, object]]:
    """The columns of each payment, or every wrong line with its place in the list."""
    old = {each.month: each for each in one.old}
    found, wrong, seen = [], [], set()
    for number, line in enumerate(one.listed):
        month = line["month"]
        try:
            if month in seen or month not in old:
                limits.refuse_one("month", "stands in the list twice" if month in seen else "is no old payout")
            found.append(payment_of(line, old[month], one.bought))
        except RuleViolated as error:
            wrong += [(f"/payouts/{number}{each['field']}", each["message"]) for each in error.errors]
        seen.add(month)
    if wrong:
        raise RuleViolated(errors=wrong)
    return found


def payment_of(line: Form, planned: Payout, bought: Bought) -> dict[str, object]:
    if line.get("notForMe"):
        limits.refuse_beside(line, OF_AN_AMOUNT)
        return limits.of_the_seller(line, bought)
    limits.refuse([(name, "is missing") for name in OF_AN_AMOUNT if name not in line])
    if line["paymentType"] == "earlyExit":
        limits.refuse_one("paymentType", "is no old payout")
    amount = int(line["amount"]["amountMinor"])
    if amount > limits.MOST_MINOR:
        limits.refuse_one("amount", "is too high")
    kind, parts = limits.parts_of(line, amount, planned, bought)
    return {
        "payout_month": planned.month,
        "cycle_number": planned.number,
        "payment_type": kind,
        "received_minor": amount,
        "tds_minor": parts.tds_minor,
        "principal_minor": parts.principal_minor,
        "credit_on": planned.on.isoformat(),
        "remarks_chip": "other",
        "note": NOTE,
    }
