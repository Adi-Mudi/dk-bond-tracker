"""What the owner may say at the Move, and what the engine stores of it (FEAT-033). Nothing here reads a clock.

A purchase with its old payouts: each one came, belongs to the seller of the bond, or is not in the list and stays due."""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.portfolio import limits
from backend.src.features.portfolio.money import Payout
from backend.src.features.portfolio.plan import Terms, first_to_ask, terms_of
from backend.src.features.portfolio.rules import Bought, Saved, worked_out
from backend.src.features.sync.rules import SourceFacts
from backend.src.shared.errors import CompanyLimitExceeded, RuleViolated
from backend.src.shared.texts import typed

OF_AN_AMOUNT = ("amount", "paymentType", "tdsApplied")
NOTE, FINAL = "Entered at the move", "maturityRedemption"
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
    on, sent = limits.day_of(form["executionDate"], "executionDate"), form.get("creditDay")
    credit_day = None if sent is None else int(sent)  # a whole number may come as 15.0
    terms = terms_of(facts, on, int(form["quantity"]), credit_day)
    invested = int(form["amount"]["amountMinor"])
    wrong: limits.Wrong = []
    if form.get("limitOverride") is not None:
        wrong.append(("limitOverride", "is not offered: the limit is the same for every company"))
    if invested <= 0:
        wrong.append(("amount", limits.WORDS["notPositive"]))
    if problem := limits.wrong_purchase_day(terms, today):
        wrong.append(("executionDate", problem))
    limits.refuse(wrong)
    broker = typed(form.get("brokerRef", "")) or None
    bought, old = worked_out(terms, (), (), today), first_to_ask(terms, today)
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
    """The columns of each payment, or every wrong line with its place in the list.

    Read by month: the principal of an older payout is not there any more for a later one."""
    old = {each.month: each for each in one.old}
    found: list[dict[str, object]] = []
    wrong: list[tuple[int, str, str]] = []
    came: list[Saved] = []
    seen: set[str] = set()
    final = min((line["month"] for line in one.listed if line.get("paymentType") == FINAL), default=None)
    for number, line in sorted(enumerate(one.listed), key=lambda pair: pair[1]["month"]):
        month = line["month"]
        if month in seen or month not in old:
            words = "stands in the list twice" if month in seen else "is no old payout"
            payment: dict[str, object] | limits.Wrong = [("month", words)]
        elif final and month > final:
            payment = [("paymentType" if line.get("paymentType") == FINAL else "month", "is after the final payment")]
        else:
            payment = payment_of(line, old[month], one.bought, came)
        if isinstance(payment, list):
            wrong += [(number, name, words) for name, words in payment]
        else:
            found.append(payment)
            came.append(saved_of(payment))
        seen.add(month)
    if wrong:
        raise RuleViolated(errors=[(f"/payouts/{number}/{name}", words) for number, name, words in sorted(wrong)])
    return found


def saved_of(payment: Mapping[str, Any]) -> Saved:
    received, principal, tds = (payment[name] for name in ("received_minor", "principal_minor", "tds_minor"))
    on = payment.get("credit_on")
    paid_on = dt.date.fromisoformat(on) if on else None
    return Saved(payment["payout_month"], payment["payment_type"], received, principal, tds, paid_on)


def payment_of(line: Form, planned: Payout, bought: Bought, came: Sequence[Saved]) -> dict[str, object] | limits.Wrong:
    """The columns of one payment, or what is wrong in its line."""
    if line.get("notForMe"):
        free = limits.free_line(planned.month, bought)
        beside = limits.wrong_beside(line, OF_AN_AMOUNT)
        return beside or limits.wrong_of_the_seller(free) or limits.of_the_seller(line, bought)
    if missing := [(name, "is missing") for name in OF_AN_AMOUNT if name not in line]:
        return missing
    if line["paymentType"] == "earlyExit":
        return [("paymentType", "is no old payout")]
    amount = int(line["amount"]["amountMinor"])
    if amount > limits.MOST_MINOR:
        return [("amount", "is too high")]
    worked = limits.worked_parts(line, amount, planned, bought.terms.principal_minor, came)
    if isinstance(worked, list):
        return worked
    kind, parts = worked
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
