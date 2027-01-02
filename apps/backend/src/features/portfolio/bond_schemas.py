"""A bought bond in the shape that every bond has in the contract."""

import datetime as dt
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from backend.src.features.portfolio import rules
from backend.src.features.portfolio.ledger import UNRATED, Counts, HeldPage, Shown
from backend.src.features.portfolio.plan import month_count
from backend.src.features.portfolio.rules import PERCENT_PARTS, Line
from backend.src.features.sync.payouts import PayoutPlan

LABELS = {"due": "missed", "scheduled": "next", "paid": "last"}
FETCHED = {
    "couponPercent": "coupon_percent",
    "faceValue": "face_value_minor",
    "payoutCycle": "payout_cycle",
    "creditDay": "credit_day",
}
NO_END = "noEndDate"


def held_page_body(found: HeldPage, sort: str, watched: Mapping[str, int]) -> dict[str, Any]:
    """`watched` holds the counts of the Watchlist by their names in the contract."""
    return {
        "items": [bond_body(one) for one in found.rows],
        "nextCursor": found.page.cursor,
        "sort": sort,
        "counts": {**watched, "all": found.page.found, **counts_body(found.page.counts)},
    }


def counts_body(counts: Counts) -> dict[str, int]:
    return {
        "holding": counts.holding,
        "heldDanger": counts.danger,
        "heldOnGoing": counts.on_going,
        "activeAccruing": counts.danger + counts.on_going,
        "maturingRedeemed": counts.maturing + counts.matured,
    }


def bond_body(one: Shown) -> dict[str, Any]:
    holding, bought = one.held.one, one.held.bought
    facts, shown, company = holding.facts, holding.shown, one.held.company[:120]
    ending, rating = bought.terms.maturity_on, one.rating
    return {
        "id": holding.row,
        "isin": holding.isin,
        "company": company,
        "name": shown["bond_name"] or company,
        "companyKey": holding.company,
        "series": shown["series"],
        "exchange": shown["exchange"],
        "watchState": "holding",
        "status": bought.state.name,
        "dangerReason": bought.state.reason,
        "daysToMaturity": (ending - one.today).days if ending else None,
        "payoutBlock": payout_block(rules.last_or_next(bought.lines, is_repaid=bought.is_repaid)),
        "payoutPlan": plan_body(one.plan),
        "payoutsDue": sum(line.state == "due" for line in bought.lines),
        "ratingLowered": bought.fall is not None,
        "liquidityGrade": one.liquidity.grade,
        "missing": [],
        "hasNewDetails": False,
        "rating": rating.grade,
        "agency": rating.agency,
        "agencyName": rating.name,
        "unrated": rating.unrated,
        "couponPercent": percent(facts["coupon_percent"]),
        "faceValue": money(facts["face_value_minor"]),
        "payoutCycle": facts["payout_cycle"],
        "issuerType": facts["issuer_type"],
        "secured": None if facts["is_secured"] is None else bool(facts["is_secured"]),
        "listingStatus": facts["listing_status"] or "unknown",
        "creditDay": None if facts["payout_cycle"] == "atMaturity" else holding.credit_day or facts["credit_day"],
        "startDate": day(holding.start_on),
        "endDate": day(ending),
        "maturityDate": day(ending),
        "noEndDate": bool(facts["has_no_end_date"]),
        "tenureMonths": months_between(holding.start_on, ending),
        "amount": money(holding.invested),
        "qty": holding.quantity,
        "purchaseDate": day(holding.purchase_on),
        "expectedYieldPercent": percent(shown["offered_yield_percent"]),
        "broker": holding.broker,
        "brokerRef": holding.broker_ref,
        "sourceNote": shown["source_note"],
        "goalId": holding.goal,
        "goalName": shown["goal_name"],
        "ownValues": own_body(holding.own),
        "fieldSources": sources(one),
        "createdAt": instant(shown["created_at"]),
        "updatedAt": instant(shown["updated_at"]),
        "maturity": None,
        "interestPayout": None,
    }


def payout_block(line: Line | None) -> dict[str, Any] | None:
    """The first missed payout, else the sale or the maturity of a finished bond, else the next one (PF-H3)."""
    if line is None:
        return None
    return {"label": LABELS[line.state], "date": day(line.paid_on), "amount": money(line.amount_minor)}


def plan_body(plan: PayoutPlan) -> dict[str, Any]:
    return {
        "maturityDate": day(plan.maturity_on),
        "noEndDate": plan.no_end_date,
        "ended": plan.ended,
        "monthsLeft": plan.months_left,
        "daysLeft": plan.days_left,
        "endsSoon": plan.ends_soon,
        "paymentsLeft": plan.payments_left,
        "nextInterestDate": day(plan.coming.on) if plan.coming else None,
        "nextInterestEstimated": plan.coming.estimated if plan.coming else None,
    }


def own_body(own: Mapping[str, Any]) -> dict[str, Any] | None:
    if not own:
        return None
    rating, ending, secured = own.get("rating"), own.get("maturity_on"), own.get("is_secured")
    unrated = rating is not None and rating["grade"] == UNRATED
    return {
        "company": own.get("company_name"),
        "rating": rating["grade"] if rating and not unrated else None,
        "agency": rating["agency"] if rating else None,
        "unrated": unrated,
        "couponPercent": percent(own.get("coupon_percent")),
        "faceValue": money(own.get("face_value_minor")),
        "payoutCycle": own.get("payout_cycle"),
        "issuerType": own.get("issuer_type"),
        "listingStatus": own.get("listing_status"),
        "maturityDate": None if ending == NO_END else ending,
        "noEndDate": ending == NO_END,
        "creditDay": own.get("credit_day"),
        "secured": None if secured is None else bool(secured),
    }


def sources(one: Shown) -> dict[str, str | None]:
    """Amount and quantity of a purchase always come from the owner."""
    holding = one.held.one
    own, facts = holding.own, holding.facts
    found: dict[str, str | None] = {
        name: "user" if column in own else None if facts[column] is None else "fetch"
        for name, column in FETCHED.items()
    }
    if holding.credit_day:
        found["creditDay"] = "user"
    offered = None if holding.shown["offered_yield_percent"] is None else "user"
    rating = "user" if "rating" in own else "fetch" if one.facts.answer.rating else None
    return {**found, "amount": "user", "qty": "user", "expectedYieldPercent": offered, "rating": rating}


def months_between(start: dt.date | None, ending: dt.date | None) -> int | None:
    if start is None or ending is None:
        return None
    months = month_count(ending) - month_count(start) - (ending.day < start.day)
    return months if months >= 1 else None


def percent(value: int | None) -> float | None:
    return None if value is None else float(Decimal(value) / PERCENT_PARTS)


def money(minor: int | None) -> dict[str, Any] | None:
    return None if minor is None else {"amountMinor": minor, "currency": "INR"}


def day(on: dt.date | None) -> str | None:
    return on.isoformat() if on else None


def instant(at_ms: int) -> str:
    return dt.datetime.fromtimestamp(at_ms / 1000, dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
