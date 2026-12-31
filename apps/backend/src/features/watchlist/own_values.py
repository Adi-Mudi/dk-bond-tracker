"""The values the owner puts beside the facts of the websites (FEAT-242 §11): checked, stored by column name, given back."""

import datetime as dt
import json
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from backend.src.features.sync.rules import BondFacts
from backend.src.shared.errors import ValidationFailed

NO_END = "noEndDate"
UNRATED = "unrated"
MOST_FACE = 100_000_000_000  # paise: 1,00,00,00,000 rupees
FIRST_DAY, LAST_DAY = dt.date(1990, 1, 1), dt.date(2199, 12, 31)
PLAIN = {
    "payoutCycle": "payout_cycle",
    "issuerType": "issuer_type",
    "listingStatus": "listing_status",
    "creditDay": "credit_day",
}
JOINERS = "\u200c\u200d"  # they join letters of Indian scripts, alone they show nothing
UNSEEN = "\u115f\u1160\u2800\u3164\uffa0"  # Python calls them printable, but they show nothing
Own = dict[str, Any]


@dataclass(frozen=True)
class OwnRating:
    grade: str | None
    agency: str | None

    @property
    def unrated(self) -> bool:
        return self.grade is None


def one_line(value: str | None) -> str | None:
    """Outer and double blanks go, a line break or another control sign counts as a blank."""
    shown = "".join(
        sign if (sign.isprintable() or sign in JOINERS) and sign not in UNSEEN else " " for sign in value or ""
    )
    line = " ".join(shown.split())
    return line if line.strip(f" {JOINERS}") else None


def name_of(value: str | None) -> str | None:
    """A name has a letter or a number; without one it is as empty as blanks."""
    line = one_line(value)
    return line if line and any(sign.isalnum() for sign in line) else None


def scaled(value: object, field: str) -> int | None:
    """A percentage as the database keeps it: ten-thousandths."""
    if value is None:
        return None
    number = Decimal(str(value))
    if number != (kept := number.quantize(Decimal("0.0001"))):
        raise ValidationFailed(errors=[(field, "has more than 4 decimals")])
    return int(kept * 10_000)


def percent(value: int | None) -> float | None:
    return None if value is None else float(Decimal(value) / 10_000)


def read_own(sent: Mapping[str, Any], start_on: dt.date | None) -> Own:
    """The whole set as it is stored; an own value that breaks a limit is a mistake of the request."""
    wrong: list[tuple[str, str]] = []
    if (sent["rating"] is None) != (sent["agency"] is None):
        wrong.append(("/ownValues/rating", "stands together with agency"))
    if sent["unrated"] and sent["rating"] is not None:
        wrong.append(("/ownValues/unrated", "stands without a rating"))
    if sent["noEndDate"] and sent["maturityDate"] is not None:
        wrong.append(("/ownValues/noEndDate", "stands without a maturity date"))
    face = sent["faceValue"] and sent["faceValue"]["amountMinor"]
    if face is not None and not 1 <= face <= MOST_FACE:
        wrong.append(("/ownValues/faceValue", "is outside the limits"))
    ending = day_of(sent["maturityDate"], wrong)
    if ending and not max(FIRST_DAY, start_on or FIRST_DAY) <= ending <= LAST_DAY:
        wrong.append(("/ownValues/maturityDate", "is outside the limits"))
    if wrong:
        raise ValidationFailed(errors=sorted(wrong))
    own: Own = {
        "company_name": name_of(sent["company"]),
        "coupon_percent": scaled(sent["couponPercent"], "/ownValues/couponPercent"),
        "face_value_minor": None if face is None else int(face),
        "is_secured": None if sent["secured"] is None else int(sent["secured"]),
        "maturity_on": NO_END if sent["noEndDate"] else ending and ending.isoformat(),
        **{column: sent[name] for name, column in PLAIN.items()},
    }
    if own["credit_day"] is not None:
        own["credit_day"] = int(own["credit_day"])
    if sent["unrated"]:
        own["rating"] = {"grade": UNRATED, "agency": None}
    elif sent["rating"]:
        own["rating"] = {"grade": sent["rating"], "agency": sent["agency"]}
    return {name: value for name, value in own.items() if value is not None}


def typed_payouts(query: Mapping[str, Any]) -> dict[str, Any]:
    """The values typed in the open form that move the interest payments."""
    endless, wrong = bool(query.get("noEndDate")), list[tuple[str, str]]()
    if endless and "maturityDate" in query:
        wrong.append(("query:/noEndDate", "stands without a maturity date"))
    ending = day_of(query.get("maturityDate"), wrong, "query:/maturityDate")
    if ending and not FIRST_DAY <= ending <= LAST_DAY:
        wrong.append(("query:/maturityDate", "is outside the limits"))
    if wrong:
        raise ValidationFailed(errors=sorted(wrong))
    own: Own = {
        "payout_cycle": query.get("payoutCycle"),
        "credit_day": query.get("creditDay"),
        "coupon_percent": scaled(query.get("couponPercent"), "query:/couponPercent"),
        "maturity_on": NO_END if endless else ending and ending.isoformat(),
    }
    return for_payouts({name: value for name, value in own.items() if value is not None})


def day_of(value: str | None, wrong: list[tuple[str, str]], field: str = "/ownValues/maturityDate") -> dt.date | None:
    try:
        return dt.date.fromisoformat(value) if value else None
    except ValueError:
        wrong.append((field, "is no day"))
        return None


def of_website(answer: BondFacts | None) -> Own:
    """The website's values in the same words, to tell an own value from the same value typed again."""
    if answer is None:
        return {}
    facts, rating = answer.facts, answer.rating
    coupon, ending = facts.coupon_percent, facts.maturity_on
    found: Own = {
        "company_name": facts.company,
        "coupon_percent": None if coupon is None else int(coupon * 10_000),
        "face_value_minor": facts.face_value_minor,
        "payout_cycle": facts.payout_cycle,
        "issuer_type": facts.issuer_type,
        "listing_status": facts.listing_status,
        "credit_day": facts.credit_day,
        "is_secured": None if facts.secured is None else int(facts.secured),
        "maturity_on": NO_END if facts.no_end_date else ending and ending.isoformat(),
    }
    if rating and not rating.name:
        found["rating"] = {"grade": rating.grade, "agency": rating.agency}
    elif answer.unrated:
        found["rating"] = {"grade": UNRATED, "agency": None}
    return found


def without_the_same(own: Own, website: Own) -> Own:
    return {name: value for name, value in own.items() if website.get(name) != value}


def written(own: Own) -> str | None:
    """Plain letters: with escapes the longest set would not fit into the column."""
    return json.dumps(own, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if own else None


def loaded(text: str | None) -> Own:
    found: Own = json.loads(text) if text else {}
    return found


def for_payouts(own: Own) -> dict[str, Any]:
    """The own values that move the interest payments, by the names of the website's facts."""
    found: dict[str, Any] = {name: own[name] for name in ("payout_cycle", "credit_day") if name in own}
    if "coupon_percent" in own:
        found["coupon_percent"] = Decimal(own["coupon_percent"]) / 10_000
    if "maturity_on" in own:
        ending = own["maturity_on"]
        found["maturity_on"] = None if ending == NO_END else dt.date.fromisoformat(ending)
        found["no_end_date"] = ending == NO_END or None
    return found


def rating_of(own: Own) -> OwnRating | None:
    pair = own.get("rating")
    if pair is None:
        return None
    return OwnRating(None if pair["grade"] == UNRATED else pair["grade"], pair["agency"])


def own_body(own: Own) -> dict[str, Any] | None:
    if not own:
        return None
    rating, face, ending = rating_of(own), own.get("face_value_minor"), own.get("maturity_on")
    return {
        "company": own.get("company_name"),
        "rating": rating and rating.grade,
        "agency": rating and rating.agency,
        "unrated": rating is not None and rating.unrated,
        "couponPercent": percent(own.get("coupon_percent")),
        "faceValue": None if face is None else {"amountMinor": face, "currency": "INR"},
        "maturityDate": None if ending == NO_END else ending,
        "noEndDate": ending == NO_END,
        "secured": None if own.get("is_secured") is None else bool(own["is_secured"]),
        **{name: own.get(column) for name, column in PLAIN.items()},
    }
