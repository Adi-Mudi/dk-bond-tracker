"""What a payment of the owner may be, and what the engine stores of it (FEAT-098). Nothing here reads a clock.

Three kinds of body: a normal payment, an early exit, and a first payout that the seller of the bond got."""

import datetime as dt
import re
from collections.abc import Iterable, Mapping
from typing import Any, NoReturn

from backend.src.features.portfolio import money
from backend.src.features.portfolio.money import Kind, Parts, Payout
from backend.src.features.portfolio.plan import MONTHS_AHEAD, Terms, first_to_ask, month_count
from backend.src.features.portfolio.rules import Bought, Line, Saved, last_month, left_of, month_of
from backend.src.shared.errors import Conflict, RuleViolated, ValidationFailed
from backend.src.shared.texts import typed

MOST_MINOR = 100_000_000_000  # paise: 1,00,00,00,000 rupees, the highest amount of one payment (FEAT-098)
FIRST_DAY, MOST_PAYOUTS = dt.date(1990, 1, 1), 500  # of a purchase, and of the list before the Move
MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")
PARTS = {"interest": "interest_minor", "principal": "principal_minor", "tds": "tds_minor"}
OF_A_PAYMENT = ("amount", "remarksChip")
OF_AN_EXIT = ("exitDate", "liquidationProceeds", "exitReasonChip", "exitRemark")
BESIDE_NO_PAYMENT = (*OF_A_PAYMENT, *PARTS, "creditDate", "note")
WORDS = {
    "notPositive": "is above 0",
    "noPrincipal": "fits only when more than the interest came",
    "belowTheInterest": "is less than the interest of this payout",
    "belowThePrincipal": "is less than the principal of this bond",
    "aboveThePrincipal": "is more than the principal of this bond",
    "onlyMaturity": "is a maturity redemption: the full principal came with the last payout",
    "inTheFuture": "is not after today",
    "beforeThePurchase": "is not before the day of the purchase",
}
FINISHED = "This bond is finished already."
OF_THE_TYPE = ("noPrincipal", "onlyMaturity")
Body = Mapping[str, Any]
Wrong = list[tuple[str, str]]  # the field by its name in the contract, and what it should be


def new_payment(body: Body, one: Bought, today: dt.date) -> dict[str, object]:
    """The columns of the new payment, or the error the owner sees. Nothing that is saved is ever changed."""
    month = body["month"]
    if not MONTH.fullmatch(month):
        raise ValidationFailed(errors=[("/month", "is no month")])
    sent = {name: value for name, value in body.items() if value is not None}
    days = {name: day_of(sent[name], name) for name in ("creditDate", "exitDate") if name in sent}
    if sent.get("paid") is False:
        refuse_one("paid", "is true: only a payout that came is saved")
    if sent.get("notForMe"):
        return of_the_seller(sent, one)
    if sent.get("paymentType") == "earlyExit":
        return early_exit(sent, days.get("exitDate"), one, today)
    return normal(sent, days.get("creditDate"), one, today)


def purchase_day(text: str) -> dt.date:
    return day_of(text, "purchaseDate", "query:")


def to_ask(terms: Terms, today: dt.date) -> tuple[Payout, ...]:
    """The payouts from the purchase until yesterday."""
    if problem := wrong_purchase_day(terms, today):
        raise RuleViolated(errors=[("query:/purchaseDate", problem)])
    return first_to_ask(terms, today)


def wrong_purchase_day(terms: Terms, today: dt.date) -> str | None:
    """A purchase stands between 1990 and today, before the end of the bond."""
    on, end = terms.purchase_on, terms.maturity_on
    if on > today:
        return WORDS["inTheFuture"]
    if end and on >= end:
        return "is before the end of the bond"
    if on < FIRST_DAY or len(first_to_ask(terms, today)) > MOST_PAYOUTS:
        return "is too long ago"
    return None


def day_of(text: str, name: str, place: str = "") -> dt.date:
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        raise ValidationFailed(errors=[(f"{place}/{name}", "is no day")]) from None


def of_the_seller(sent: Body, one: Bought) -> dict[str, object]:
    """Only the first payout, and only when it is due; the month is done and every amount is 0."""
    refuse_beside(sent, (*BESIDE_NO_PAYMENT, "paymentType", *OF_AN_EXIT))
    refuse(wrong_of_the_seller(free_line(sent["month"], one)))
    nothing = dict.fromkeys(("received_minor", "tds_minor", "principal_minor"), 0)
    return {
        "payout_month": sent["month"],
        "cycle_number": 1,
        "payment_type": "interestAfterTds",
        "remarks_chip": "other",  # the table wants one; the answer shows none
        "is_not_for_me": 1,
        **nothing,
    }


def wrong_of_the_seller(line: Line | None) -> Wrong:
    if line is None or line.planned is None or line.planned.number != 1 or line.state != "due":
        return [("notForMe", "fits only the first payout, when it is due")]
    if line.planned.ends:
        return [("notForMe", "does not fit a payout with the principal: the bond would never end")]
    return []


def early_exit(sent: Body, on: dt.date | None, one: Bought, today: dt.date) -> dict[str, object]:
    """Stands in the month of the tapped cell, or in the next free one; its own day tells when the bond was sold.

    The month of a payout until that day is not free: the payout is due and can still be saved."""
    refuse_beside(sent, BESIDE_NO_PAYMENT)
    proceeds = amount_of(sent, "liquidationProceeds")
    wrong = [(name, "is missing") for name in OF_AN_EXIT if name not in sent]
    if "exitRemark" in sent and not typed(sent["exitRemark"]):
        wrong.append(("exitRemark", "is missing"))
    sold_on = on or today  # without a day it is refused below
    told = money.check_exit(sold_on, 1 if proceeds is None else proceeds, one.terms.purchase_on, today)
    wrong += [(name, WORDS[problem]) for name, problem in told]
    if on and "exitDate" not in dict(told) and not one.finish and on.isoformat()[:7] < last_saved_month(one):
        wrong.append(("exitDate", "is before a payment that is saved already"))
    if (proceeds or 0) > MOST_MINOR:
        wrong.append(("liquidationProceeds", "is too high"))
    refuse(wrong)
    if one.finish:
        raise Conflict(FINISHED)
    month = sent["month"]
    refuse_month_outside(month, one, today)
    taken = {line.month for line in one.lines if line.saved or line.on <= sold_on}
    while month in taken:
        month = month_of(month_number(month) + 1)
    return {
        "payout_month": month,
        "cycle_number": cycle_of(month, one),
        "payment_type": "earlyExit",
        "exit_on": sold_on.isoformat(),
        "liquidation_proceeds_minor": proceeds,
        "exit_reason_chip": sent["exitReasonChip"],
        "exit_remark": typed(sent["exitRemark"]),
    }


def normal(sent: Body, on: dt.date | None, one: Bought, today: dt.date) -> dict[str, object]:
    refuse_beside(sent, OF_AN_EXIT)
    refuse([(name, "is missing") for name in OF_A_PAYMENT if name not in sent])
    amount = amount_of(sent, "amount") or 0
    if amount > MOST_MINOR:
        refuse_one("amount", "is too high")
    line, month = free_line(sent["month"], one), sent["month"]
    if one.finish and (line is None or line.state != "due"):  # the lines end at the day of an exit, not at its month
        raise Conflict("This bond is finished. Only an older payout that is still due can be saved.")
    refuse_month_outside(month, one, today)
    planned = line.planned if line else None
    if planned is None and month > today.isoformat()[:7]:
        refuse_one("month", "has no planned payout")
    if one.finish and sent.get("paymentType") == "maturityRedemption":
        raise Conflict(FINISHED)
    kind, parts = parts_of(sent, amount, planned, one)
    if on is None:
        on = planned.on if planned and planned.on < today else today
    if problem := money.check_day(on, one.terms.purchase_on, today):
        refuse_one("creditDate", WORDS[problem])
    return {
        "payout_month": month,
        "cycle_number": cycle_of(month, one),
        "payment_type": kind,
        "received_minor": amount,
        "tds_minor": parts.tds_minor,
        "principal_minor": parts.principal_minor,
        "credit_on": on.isoformat(),
        "remarks_chip": sent["remarksChip"],
        "note": typed(sent.get("note", "")) or None,
    }


def parts_of(sent: Body, amount: int, planned: Payout | None, one: Bought) -> tuple[Kind, Parts]:
    came = [line.saved for line in one.lines if line.saved]
    is_sold = one.finish is not None and planned is not None and planned.on == one.terms.maturity_on
    found = worked_parts(sent, amount, planned, 0 if is_sold else one.terms.principal_minor, came)
    if isinstance(found, list):
        raise refusal(found)
    return found


def worked_parts(
    sent: Body, amount: int, planned: Payout | None, principal: int, came: Iterable[Saved]
) -> tuple[Kind, Parts] | Wrong:
    """The engine works out type and parts itself; parts of the app that differ are wrong.

    `principal` is that of the whole bond, `came` are the other payments: together they never bring more."""
    left = left_of(principal, came)
    kind, tds_on = sent.get("paymentType"), sent.get("tdsApplied", True)
    if amount <= 0:
        return [("amount", WORDS["notPositive"])]
    if kind is None:
        found = money.kind_of(amount, planned, left) if planned else None
        if found is None:
            return [("paymentType", "is needed: no type fits this amount")]
        kind, tds_on = found[0], sent.get("tdsApplied", found[1])
    if kind == "maturityRedemption" and not principal:
        return [("paymentType", "needs the face value of the bond")]
    parts = money.parts(kind, amount, tds_on, planned, left)
    if not isinstance(parts, Parts):
        return [("paymentType" if parts in OF_THE_TYPE else "amount", WORDS[parts])]
    differ = [name for name, part in PARTS.items() if name in sent and amount_of(sent, name) != getattr(parts, part)]
    return [(name, "is not what the engine works out") for name in differ] or (kind, parts)


def amount_of(sent: Body, name: str) -> int | None:
    return int(sent[name]["amountMinor"]) if name in sent else None


def last_saved_month(one: Bought) -> str:
    """The newest month in which money came. A payout that came early counts in the month of its credit day."""
    return max((min(line.month, line.paid_on.isoformat()[:7]) for line in one.lines if line.saved), default="")


def free_line(month: str, one: Bought) -> Line | None:
    """The line of this month; a saved one is never changed."""
    line = next((line for line in one.lines if line.month == month), None)
    if line and line.saved:
        raise Conflict("A payment for this month is saved already.")
    return line


def refuse_month_outside(month: str, one: Bought, today: dt.date) -> None:
    """From the month of the purchase to that of the end date; without an end as far as payouts are planned."""
    last = last_month(one) or month_of(month_count(today) + MONTHS_AHEAD)
    if month < one.terms.purchase_on.isoformat()[:7]:
        refuse_one("month", WORDS["beforeThePurchase"])
    if month > last:
        refuse_one("month", "is after the end of the bond")


def cycle_of(month: str, one: Bought) -> int:
    """The number of the payout; in a month without one that of the payout before."""
    return max(1, sum(each.month <= month for each in one.planned))


def month_number(month: str) -> int:
    return int(month[:4]) * 12 + int(month[5:]) - 1


def refuse_beside(sent: Body, others: tuple[str, ...]) -> None:
    refuse(wrong_beside(sent, others))


def wrong_beside(sent: Body, others: tuple[str, ...]) -> Wrong:
    return [(name, "does not stand beside the others") for name in others if name in sent]


def refuse_one(name: str, words: str) -> NoReturn:
    raise refusal([(name, words)])


def refuse(wrong: Wrong) -> None:
    if wrong:
        raise refusal(wrong)


def refusal(wrong: Wrong) -> RuleViolated:
    """Every wrong field at once, by its name in the contract."""
    return RuleViolated(errors=sorted((f"/{name}", words) for name, words in wrong))
