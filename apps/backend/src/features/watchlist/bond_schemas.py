import datetime as dt
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from backend.src.features.portfolio.bond_schemas import counts_body
from backend.src.features.portfolio.ledger import Counts
from backend.src.features.sync.joining import NO_END
from backend.src.features.sync.news import RATING, News
from backend.src.features.watchlist.ledger import Page, shown_company
from backend.src.features.watchlist.own_values import own_body, percent, rating_of
from backend.src.features.watchlist.rules import Entry, Status
from backend.src.features.watchlist.schemas import money, plan_body
from backend.src.features.watchlist.watched import Watched

FILLED = {
    "amount": "planned_amount_minor",
    "expectedYieldPercent": "offered_yield_percent",
    "qty": "planned_quantity",
}
GROUPS: Mapping[str, Status] = {"danger": "Danger", "maturing": "Maturing", "onGoing": "On-going", "matured": "Matured"}
FETCHED = {
    "couponPercent": "coupon_percent",
    "faceValue": "face_value_minor",
    "payoutCycle": "payout_cycle",
    "creditDay": "credit_day",
}


def page_body(page: Page, rows: Sequence[Watched]) -> dict[str, Any]:
    return {
        "items": [bond_body(one) for one in rows],
        "nextCursor": page.cursor,
        "sort": page.sort,
        "counts": {"all": page.found, **watch_counts(page), **held_counts(page.held)},
    }


def watch_counts(page: Page) -> dict[str, int]:
    """The numbers of the Watchlist, the same in both lists."""
    return {
        "watching": page.entries,
        **{name: page.groups[status] for name, status in GROUPS.items()},
        "ratingLowered": page.lowered,
        "newDetails": page.fresh,
    }


def held_counts(held: Counts | int) -> dict[str, int]:
    """Without the Portfolio only the number of holdings is known."""
    return (
        counts_body(held) if isinstance(held, Counts) else {"holding": held, "activeAccruing": 0, "maturingRedeemed": 0}
    )


def bond_body(one: Watched) -> dict[str, Any]:
    """A watched entry in the shape of every bond; what only a holding has is null."""
    entry, values = one.entry, one.entry.values
    company, ending = shown_company(entry), entry.maturity_on
    secured = values["is_secured"]
    return {
        "id": entry.row,
        "isin": entry.isin,
        "company": company,
        "name": values["bond_name"] or company,
        "companyKey": entry.company_key,
        "series": values["series"],
        "exchange": values["exchange"],
        "watchState": "watching",
        "status": one.status,
        "dangerReason": "ratingLowered" if one.status == "Danger" else None,
        "daysToMaturity": one.days,
        "payoutPlan": plan_body(one.payouts),
        "liquidityGrade": one.liquidity.grade,
        "missing": one.missing,
        "hasNewDetails": one.news.fresh,
        **rating_body(one),
        "couponPercent": percent(values["coupon_percent"]),
        "faceValue": money(values["face_value_minor"]),
        "payoutCycle": values["payout_cycle"],
        "issuerType": values["issuer_type"],
        "secured": None if secured is None else bool(secured),
        "listingStatus": values["listing_status"] or "unknown",
        "creditDay": None if values["payout_cycle"] == "atMaturity" else values["credit_day"],
        "startDate": values["start_on"],
        "endDate": values["maturity_on"],
        "maturityDate": values["maturity_on"],
        "noEndDate": bool(values["has_no_end_date"]),
        "tenureMonths": months_between(values["start_on"], ending),
        "amount": money(values["planned_amount_minor"]),
        "expectedYieldPercent": percent(values["offered_yield_percent"]),
        "qty": values["planned_quantity"],
        "broker": values["broker_name"],
        "sourceNote": values["source_note"],
        "goalId": values["goal_id"],
        "ownValues": own_body(entry.own),
        "fieldSources": sources(one),
        "createdAt": instant(entry.saved_at),
        "updatedAt": instant(entry.updated_at),
        **dict.fromkeys(("payoutBlock", "maturity", "purchaseDate", "brokerRef", "interestPayout")),
    }


def before_body(told: News) -> dict[str, Any]:
    """The values of the websites before their last change: only the changed facts have a value."""
    old = told.before
    ending, face = old.get("maturity_on"), old.get("face_value_minor")
    return {
        "company": old.get("company_name"),
        "rating": old.get(RATING),
        "couponPercent": as_number(old.get("coupon_percent")),
        "faceValue": money(face if isinstance(face, int) else None),
        "payoutCycle": old.get("payout_cycle"),
        "issuerType": old.get("issuer_type"),
        "listingStatus": old.get("listing_status"),
        "maturityDate": ending.isoformat() if isinstance(ending, dt.date) else None,
        "noEndDate": ending == NO_END,
        "creditDay": old.get("credit_day"),
        "secured": old.get("is_secured"),
        "coverPercent": as_number(old.get("cover_percent")),
    }


def as_number(value: object) -> float | None:
    return float(value) if isinstance(value, Decimal) else None


def brokers_body(entries: list[Entry]) -> list[dict[str, Any]]:
    return [
        {"broker": one.values["broker_name"], "expectedYieldPercent": percent(one.values["offered_yield_percent"])}
        for one in entries
    ]


def rating_body(one: Watched) -> dict[str, Any]:
    """The rating that counts: the own one, else the one of the websites."""
    own = rating_of(one.entry.own)
    if own:
        return {"rating": own.grade, "agency": own.agency, "agencyName": None, "unrated": own.unrated}
    answer = one.facts.answer if one.facts else None
    found = answer.rating if answer else None
    return {
        "rating": found.grade if found else None,
        "agency": found.agency if found else None,
        "agencyName": found.name if found else None,
        "unrated": answer.unrated if answer else None,
    }


def months_between(start: str | None, ending: dt.date | None) -> int | None:
    if start is None or ending is None:
        return None
    first = dt.date.fromisoformat(start)
    months = (ending.year - first.year) * 12 + ending.month - first.month - (ending.day < first.day)
    return months if months >= 1 else None


def sources(one: Watched) -> dict[str, str | None]:
    own, values = one.entry.own, one.entry.values
    found: dict[str, str | None] = {name: None if values[column] is None else "user" for name, column in FILLED.items()}
    for name, column in FETCHED.items():
        found[name] = "user" if column in own else None if values[column] is None else "fetch"
    rated = one.facts and one.facts.answer.rating
    found["rating"] = "user" if "rating" in own else "fetch" if rated else None
    return found


def instant(at_ms: int) -> str:
    return dt.datetime.fromtimestamp(at_ms / 1000, dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
