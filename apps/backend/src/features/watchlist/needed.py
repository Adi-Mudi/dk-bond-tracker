"""The boxes of the groups A, B and C that must be full before a Save (FEAT-246, FE-D-35)."""

from collections.abc import Mapping
from typing import Any

from backend.src.features.sync.rules import BondFacts
from backend.src.features.watchlist.own_values import Own, of_website

NEEDED: Mapping[str, str] = {
    "company": "company_name",
    "rating": "rating",
    "agency": "rating",
    "couponPercent": "coupon_percent",
    "expectedYieldPercent": "offered_yield_percent",
    "faceValue": "face_value_minor",
    "payoutCycle": "payout_cycle",
    "issuerType": "issuer_type",
    "listingStatus": "listing_status",
    "maturityDate": "maturity_on",
    "creditDay": "credit_day",
    "secured": "is_secured",
}


def missing(answer: BondFacts | None, own: Own, offered_yield: int | None) -> list[str]:
    """The empty boxes in the order of the form, by the values that count: the own ones, else the websites'.

    A bond that a website knows, but whose rating no website tells or all withdrew, is full with "Not known":
    the 30 seconds of a high risk stand before its Save (FE-D-35, chapter 5).
    """
    full: dict[str, Any] = {**of_website(answer), **own, "offered_yield_percent": offered_yield}
    if answer and (answer.rating or answer.given_by or answer.story.history):
        full.setdefault("rating", answer.rating or "not known")  # an agency without a code is an agency too
    if full.get("listing_status") == "unknown":
        full["listing_status"] = None
    if full.get("payout_cycle") == "atMaturity":
        full["credit_day"] = full.get("credit_day") or "at maturity"
    return [name for name, value in NEEDED.items() if full.get(value) is None]
