from typing import Any

from backend.src.features.watchlist.service import Lookup

SOURCES = {
    "company": "company",
    "rating": "rating",
    "agency": "rating",
    "issuerType": "issuer_type",
    "couponPercent": "coupon_percent",
    "faceValue": "face_value_minor",
    "payoutCycle": "payout_cycle",
    "secured": "secured",
    "maturityDate": "maturity_on",
    "creditDay": "credit_day",
    "listingStatus": "listing_status",
}


def lookup_body(answer: Lookup) -> dict[str, Any]:
    body: dict[str, Any] = {
        "isin": answer.isin,
        "state": "notFound",
        **dict.fromkeys(SOURCES),
        "unrated": None,
        "agencyRatings": [],
        "nextInterestDate": None,
        "nextInterestEstimated": None,
        "duplicateInWatchlist": answer.duplicate,
        "existingBroker": answer.broker,
        "isinLocked": False,
        "identitySource": "fetch",
        "staleData": False,
        "factSources": dict.fromkeys(SOURCES),
        "fetchedAt": None,
    }
    if answer.found is None or answer.fetched_at is None:
        return body
    facts, rating, given_by = answer.found.facts, answer.found.rating, answer.found.given_by
    face, coupon, maturity = facts.face_value_minor, facts.coupon_percent, facts.maturity_on
    coming = answer.found.next_interest
    return {
        **body,
        "state": "found",
        "company": facts.company[:120] if facts.company else None,
        "rating": rating.grade if rating else None,
        "agency": rating.agency if rating else None,
        "issuerType": facts.issuer_type,
        "couponPercent": None if coupon is None else float(coupon),
        "faceValue": None if face is None else {"amountMinor": face, "currency": "INR"},
        "payoutCycle": facts.payout_cycle,
        "secured": facts.secured,
        "maturityDate": maturity.isoformat() if maturity else None,
        "creditDay": facts.credit_day,
        "listingStatus": facts.listing_status,
        "unrated": answer.found.unrated,
        "agencyRatings": [{"agency": one.agency, "rating": one.grade} for one in answer.found.differing],
        "nextInterestDate": coming.on.isoformat() if coming else None,
        "nextInterestEstimated": coming.estimated if coming else None,
        "factSources": {name: given_by.get(fact) for name, fact in SOURCES.items()},
        "fetchedAt": answer.fetched_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
