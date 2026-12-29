import datetime as dt
from typing import Any

from backend.src.features.sync.cover import COVER
from backend.src.features.sync.liquidity import LATEST, Liquidity, average
from backend.src.features.sync.payouts import PayoutPlan
from backend.src.features.sync.rating_facts import RatingStory
from backend.src.features.sync.rules import SourceFacts
from backend.src.features.watchlist.own_values import own_body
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
    "assetCover": "cover",
    "maturityDate": "maturity_on",
    "creditDay": "credit_day",
    "listingStatus": "listing_status",
}
RISKS = {"earlyEnd": "can_end_early", "paidLast": "payment_rank"}
LAST = ("subordinated", "perpetual")
NAMES = {fact: name for name, fact in SOURCES.items() if name not in ("agency", "assetCover")}


def lookup_body(answer: Lookup) -> dict[str, Any]:
    body: dict[str, Any] = {
        "isin": answer.isin,
        "state": "notFound",
        **dict.fromkeys(SOURCES),
        "unrated": None,
        "agencyName": None,
        "noEndDate": False,
        "agencyRatings": [],
        "agenciesDiffer": False,
        "ratingSignals": [],
        "ratingHistory": [],
        "negativeWatches": [],
        "earlyEnd": None,
        "paidLast": None,
        "deepDiscount": False,
        "nextInterestDate": None,
        "nextInterestEstimated": None,
        "payoutPlan": plan_body(answer.payouts),
        "liquidity": liquidity_body(answer.liquidity),
        "duplicateInWatchlist": answer.duplicate,
        "existingBroker": answer.broker,
        "isinLocked": answer.locked,
        "identitySource": "fetch",
        "staleData": False,
        "olderFacts": [],
        "factSources": dict.fromkeys((*SOURCES, *RISKS)),
        "factDays": dict.fromkeys((*SOURCES, *RISKS)),
        "fetchedAt": None,
        "ownValues": own_body(answer.own),
    }
    if answer.found is None or answer.fetched_at is None:
        return body
    facts, rating, given_by = answer.found.facts, answer.found.rating, answer.found.given_by
    face, coupon, maturity = facts.face_value_minor, facts.coupon_percent, facts.maturity_on
    coming = answer.found.next_interest
    cover = next((name for name in COVER if name in given_by), "cover")
    told = {**SOURCES, **RISKS, "assetCover": cover}
    return {
        **body,
        "state": "found",
        "company": facts.company[:120] if facts.company else None,
        "rating": rating.grade if rating else None,
        "agency": rating.agency if rating else None,
        "agencyName": rating.name if rating else None,
        "issuerType": facts.issuer_type,
        "couponPercent": None if coupon is None else float(coupon),
        "faceValue": money(face),
        "payoutCycle": facts.payout_cycle,
        "secured": facts.secured,
        "assetCover": cover_body(facts),
        "maturityDate": maturity.isoformat() if maturity else None,
        "noEndDate": bool(facts.no_end_date),
        "creditDay": facts.credit_day,
        "listingStatus": facts.listing_status,
        "unrated": answer.found.unrated,
        **rating_messages(answer.found.story),
        "earlyEnd": {"from": day(min(facts.call_days or (), default=None))} if facts.can_end_early else None,
        "paidLast": facts.payment_rank if facts.payment_rank in LAST else None,
        "deepDiscount": bool(facts.deep_discount),
        "nextInterestDate": coming.on.isoformat() if coming else None,
        "nextInterestEstimated": coming.estimated if coming else None,
        "factSources": {name: given_by.get(fact) for name, fact in told.items()},
        "factDays": {name: day(answer.found.said_on.get(fact)) for name, fact in told.items()},
        "staleData": answer.found.stale,
        "olderFacts": [NAMES[fact] for fact in answer.found.older],
        "fetchedAt": answer.fetched_at.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


def cover_body(facts: SourceFacts) -> dict[str, Any] | None:
    percent = facts.cover_percent
    if percent is None and facts.cover_text is None:
        return None
    return {
        "percent": None if percent is None else float(percent),
        "covers": facts.cover_kind,
        "text": facts.cover_text,
    }


def rating_messages(story: RatingStory) -> dict[str, Any]:
    """The facts of the messages under Rating; the app writes every sentence, month and sign (FEAT-240 §11)."""
    return {
        "agencyRatings": [
            {**agency(one.agency, one.name), "rating": one.rating, "ratedOn": day(one.rated_on)}
            | {"source": one.source, "saidOn": day(one.said_on)}
            for one in story.ratings
        ],
        "agenciesDiffer": story.differ,
        "ratingSignals": [
            {
                **agency(one.agency, one.name),
                "signal": one.word,
                "from": one.before,
                "to": one.to,
                "on": day(one.on),
                "first": one.first
                and {
                    "rating": one.first.rating,
                    "on": day(one.first.on),
                    "isFirstRating": one.first.near_the_start,
                },
            }
            for one in story.signals
        ],
        "ratingHistory": [
            {
                **agency(one.agency, one.name),
                "changes": [{"rating": row.rating, "on": day(row.on), "change": row.step} for row in one.changes],
                "latest": one.latest and {"rating": one.latest.rating, "on": day(one.latest.on)},
            }
            for one in story.history
        ],
        "negativeWatches": [agency(*one) for one in story.watches],
    }


def agency(code: str, name: str | None) -> dict[str, Any]:
    return {"agency": code, "agencyName": name}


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


def liquidity_body(one: Liquidity) -> dict[str, Any]:
    trades = one.trades
    return {
        "reading": one.reading,
        "grade": one.grade,
        "daysKnown": len(one.days),
        "daysTraded": len(trades),
        "lastTradedOn": day(trades[0].on) if trades else None,
        "lastPrice": money(trades[0].price_minor) if trades else None,
        "bondsTraded": sum(each.bonds for each in trades),
        "valueTraded": money(sum(each.value_minor for each in trades)),
        "trades": sum(each.count for each in trades),
        "bondsPerTradedDay": average(trades),
        "latestDays": [
            {
                "on": day(each.on),
                "bonds": each.bonds,
                "price": money(each.price_minor),
                "value": money(each.value_minor),
            }
            for each in trades[:LATEST]
        ],
        "asOf": day(one.days[0]) if one.days else None,
    }


def money(minor: int | None) -> dict[str, Any] | None:
    return None if minor is None else {"amountMinor": minor, "currency": "INR"}


def day(on: dt.date | None) -> str | None:
    return on.isoformat() if on else None
