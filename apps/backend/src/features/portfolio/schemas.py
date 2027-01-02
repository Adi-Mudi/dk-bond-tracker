"""The answers of the Portfolio in the shapes of the contract."""

from collections.abc import Sequence
from typing import Any

from backend.src.features.goals.service import Short
from backend.src.features.portfolio import rules
from backend.src.features.portfolio.bond_schemas import bond_body, day, instant, money, percent
from backend.src.features.portfolio.ledger import Held, Shown
from backend.src.features.portfolio.money import Payout
from backend.src.features.portfolio.rules import Bought, Fallen, Line, Payment
from backend.src.features.portfolio.service import Detail, Matrix, PaymentPage, PlannedPayouts

MOST_LINES = 1_200  # of the contract; a bond with an end after a hundred years has more months
CELLS = {"due": "due", "scheduled": "sched", "paid": "paid", "notForMe": "notForMe"}
NO_PAYOUT = dict.fromkeys(
    ("date", "amount", "cycleNumber", "scheduledGross", "expectedNet", "paymentId", "tds", "scheduledPrincipal")
)


def detail_body(found: Detail) -> dict[str, Any]:
    shown, held = found.shown, found.shown.held
    bought, paid = held.bought, [one for one in reversed(held.bought.lines) if one.state == "paid"]
    coming = bought.coming
    return {
        "bond": bond_body(shown),
        "facts": facts_body(shown),
        "returnsOverview": returns_body(shown),
        "ratingAudit": audit_body(shown),
        "nextPayout": coming and {"date": day(coming.on), "amount": money(coming.amount_minor)},
        "recentReceipts": [{"month": one.month, "amount": money(one.amount_minor)} for one in paid[:3]],
        "paymentsMiniLedger": mini_ledger(held),
        "payouts": [line_body(one, held.payments.get(one.month)) for one in bought.lines[:MOST_LINES]],
        "payoutCounts": counts_body(bought),
        **to_come(shown),
        "goal": goal_body(found.goal),
        "ratingSincePurchase": fall_body(bought.fall),
        "otherAgencies": [
            {"agency": one.agency, "agencyName": one.name, "rating": one.rating}
            for one in shown.facts.answer.story.ratings
            if (one.agency, one.name) != (shown.rating.agency, shown.rating.name)
        ],
    }


def facts_body(shown: Shown) -> dict[str, Any] | None:
    """What the websites say, without the own values; empty when none was ever asked with success."""
    at, answer = shown.facts.fetched_at, shown.facts.answer
    if at is None:
        return None
    facts, rating = answer.facts, answer.rating
    return {
        "isin": shown.held.one.isin,
        "company": facts.company[:120] if facts.company else None,
        "couponPercent": None if facts.coupon_percent is None else float(facts.coupon_percent),
        "payoutCycle": facts.payout_cycle,
        "faceValue": money(facts.face_value_minor),
        "rating": rating.grade if rating else None,
        "ratingAgency": rating.agency if rating else None,
        "issuerType": facts.issuer_type,
        "secured": facts.secured,
        "listingStatus": facts.listing_status,
        "maturityDate": day(facts.maturity_on),
        "source": next(iter(answer.given_by.values()), "unknown"),
        "fetchedAt": instant(int(at.timestamp() * 1000)),
    }


def returns_body(shown: Shown) -> dict[str, Any]:
    holding, bought = shown.held.one, shown.held.bought
    got = rules.received(bought.lines)
    at = (holding.purchase_on, holding.invested, bought.lines, shown.today)
    yearly = rules.yearly_return(*at, is_repaid=bought.is_repaid)
    return {
        "invested": money(holding.invested),
        "received": money(got),
        "percentReturned": percent(rules.returned(bought.lines, holding.invested) or 0),
        "remaining": money(max(0, holding.invested - got)),
        "xirrPercent": None if yearly is None else round(yearly, 2),
    }


def audit_body(shown: Shown) -> dict[str, Any]:
    """Whether the agencies say the same about this bond."""
    answer = shown.facts.answer
    grade = answer.rating.grade if answer.rating else None
    other = next((one.rating for one in answer.story.ratings if one.rating != grade), None)
    state = "none" if grade is None else "mismatch" if answer.story.differ else "match"
    return {"state": state, "bondRating": grade, "agencyRating": other or grade, "note": None}


def mini_ledger(held: Held) -> list[dict[str, Any]]:
    """Every saved payment, the newest first."""
    found = [(held.payments[one.month], one) for one in reversed(held.bought.lines) if one.saved]
    return [
        {
            "paymentId": payment.row,
            "month": one.month,
            "amount": money(one.amount_minor),
            "status": "paid" if number else "current",
        }
        for number, (payment, one) in enumerate(found)
    ]


def line_body(one: Line, payment: Payment | None) -> dict[str, Any]:
    planned = one.planned
    return {
        "cycleNumber": planned and planned.number,
        "month": one.month,
        "date": day(one.paid_on),
        "state": one.state,
        "amount": money(one.amount_minor),
        "tds": money(tds_of(one)),
        "scheduledGross": money(planned.gross_minor if planned else None),
        "scheduledPrincipal": money(planned.principal_minor if planned else None),
        "expectedNet": money(planned.total_minor if planned else None),
        "paymentId": payment and payment.row,
    }


def tds_of(one: Line) -> int:
    if one.saved:
        return one.saved.tds_minor
    return one.planned.tds_minor if one.planned else 0


def counts_body(bought: Bought) -> dict[str, Any]:
    states = [one.state for one in bought.lines]
    first_due = next((one.on for one in bought.lines if one.state == "due"), None)
    ends = bought.planned and bought.terms.maturity_on and not bought.finish
    return {
        **{name: states.count(name) for name in ("paid", "notForMe", "due", "scheduled")},
        "total": len(states) - states.count("notForMe") if ends else None,
        "firstDueDate": day(first_due),
    }


def to_come(shown: Shown) -> dict[str, Any]:
    """One payout and the next 12 months; nothing of a finished bond or of one without a plan."""
    bought = shown.held.bought
    if bought.finish or not bought.planned:
        return {"eachPayout": None, "next12Months": None}
    one, coming = bought.planned[0], rules.next_12_months(bought.lines, shown.today)
    return {
        "eachPayout": {"interest": money(one.gross_minor), "tds": money(one.tds_minor), "net": money(one.net_minor)},
        "next12Months": {"payouts": len(coming), "netInterest": money(sum(each.net_minor for each in coming))},
    }


def goal_body(goal: Short | None) -> dict[str, Any] | None:
    if goal is None:
        return None
    return {
        "id": goal.row,
        "name": goal.name,
        "savedAmount": money(goal.saved_minor),
        "status": goal.status,
        "health": goal.health,
    }


def fall_body(fall: Fallen | None) -> dict[str, Any] | None:
    """An agency whose earlier rating nobody knows cannot be said to have lowered it from one."""
    if fall is None:
        return None
    return {
        "agency": fall.agency,
        "agencyName": fall.name,
        "from": fall.before or "",
        "to": fall.to,
        "changedOn": day(fall.on),
    }


def matrix_body(found: Matrix) -> dict[str, Any]:
    rows = [(one, rating, {line.month: line for line in one.bought.lines}) for one, rating in found.rows]
    return {
        "cy": str(found.year),
        "months": found.months,
        "rows": [
            {
                "issuer": one.company[:120],
                "isin": one.one.isin,
                "bondId": one.one.row,
                "cells": [cell_body(month, by_month.get(month), one.payments.get(month)) for month in found.months],
                "status": one.status,
                "rating": rating.grade,
                "ratingLowered": one.bought.fall is not None,
                "purchaseDate": day(one.one.purchase_on),
                "lastMonth": rules.last_month(one.bought),
            }
            for one, rating, by_month in rows
        ],
        "totalInflow": [
            total_body(month, [by_month[month] for _, _, by_month in rows if month in by_month])
            for month in found.months
        ],
        "years": [str(year) for year in found.years],
    }


def cell_body(month: str, one: Line | None, payment: Payment | None) -> dict[str, Any]:
    if one is None:
        return {"month": month, "kind": "none", **NO_PAYOUT}
    body = line_body(one, payment)
    state = body.pop("state")
    return {**body, "kind": "matured" if one.saved and one.saved.finishes else CELLS[state]}


def total_body(month: str, lines: Sequence[Line]) -> dict[str, Any]:
    """What came and what is still to come; a payout that is due stands apart."""
    inflow = [one for one in lines if one.state != "due"]
    return {
        "month": month,
        "amount": money(sum(one.amount_minor for one in inflow)),
        "tds": money(sum(tds_of(one) for one in inflow)),
        "due": money(sum(one.amount_minor for one in lines if one.state == "due")),
    }


def payments_body(bond: str, page: PaymentPage) -> dict[str, Any]:
    rows = [payment_body(bond, one, page.planned.get(one.month)) for one in page.rows]
    return {"items": rows, "nextCursor": page.cursor}


def payment_body(bond: str, one: Payment, planned: Payout | None) -> dict[str, Any]:
    """An early exit has only its proceeds; a payout of the seller has no type and no remark."""
    received, tds, principal = one.received, one.tds, one.principal
    whole = received is not None and tds is not None and principal is not None
    return {
        "id": one.row,
        "bondId": bond,
        "month": one.month,
        "amount": money(one.proceeds if received is None else received),
        "paid": True,
        "tdsApplied": bool(tds),
        "paymentType": None if one.not_for_me else one.kind,
        "cycleNumber": planned and planned.number,
        "scheduledGross": money(planned.gross_minor if planned else None),
        "expectedNet": money(planned.total_minor if planned else None),
        "interest": money((received or 0) + (tds or 0) - (principal or 0) if whole else None),
        "principal": money(principal),
        "tds": money(tds),
        "creditDate": day(one.credit_on),
        "remarksChip": None if one.not_for_me else one.remarks_chip,
        "note": one.note,
        "exitDate": day(one.exit_on),
        "liquidationProceeds": money(one.proceeds),
        "exitReasonChip": one.exit_reason,
        "exitRemark": one.exit_remark,
        "updatedAt": instant(one.recorded_at),
        "notForMe": one.not_for_me,
    }


def planned_body(found: PlannedPayouts) -> dict[str, Any]:
    return {
        "payouts": [
            {
                "cycleNumber": one.number,
                "month": one.month,
                "date": day(one.on),
                "interest": money(one.gross_minor),
                "tds": money(one.tds_minor),
                "principal": money(one.principal_minor),
                "net": money(one.total_minor),
            }
            for one in found.rows
        ],
        "maximumAmount": money(found.most_minor),
    }
