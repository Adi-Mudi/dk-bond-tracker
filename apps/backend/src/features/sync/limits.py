"""Every value of a website against the limits of the tables, before the merge chooses (FEAT-237 FR-004)."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from decimal import ROUND_DOWN, Decimal
from typing import Any

from backend.src.features.sync.cover import COVER
from backend.src.features.sync.grades import KNOWN_GRADE
from backend.src.features.sync.money_risks import RANKS
from backend.src.features.sync.rules import AGENCIES, Rating, SourceFacts
from backend.src.shared.texts import MOST, raw_name

NAME = 120
MOST_MINOR = 2**53 - 1
FOUR_DECIMALS = Decimal("0.0001")
MOST_ROUNDED = 1000
AGENCY_WORDS = {word for _, word in AGENCIES} | {"other"}
LISTS = ("ratings", "earlier_ratings", "ended_ratings")
WORDS = {
    "issuer_type": {"corporate_bond", "ncd", "sdi", "government", "fd", "nbfc"},
    "payout_cycle": {"monthly", "quarterly", "halfYearly", "annual", "atMaturity"},
    "listing_status": {"listed", "unlisted", "unknown"},
}
RULES: Mapping[str, tuple[str, Callable[[Any], bool]]] = {
    "series": ("at most 60 characters", lambda value: len(value) <= 60),
    "exchange": ("at most 20 characters", lambda value: len(value) <= 20),
    "face_value_minor": ("0 to 2^53-1", lambda value: 0 <= value <= MOST_MINOR),
    "coupon_percent": ("0 to 100", lambda value: value.is_finite() and 0 <= value <= 100),
    "credit_day": ("1 to 31", lambda value: 1 <= value <= 31),
    "cover_percent": ("10 to 1000", lambda value: value.is_finite() and 10 <= value <= 1000),
    "cover_kind": ("known word", {"principal", "principalAndInterest"}.__contains__),
    "issuer_type": ("known word", WORDS["issuer_type"].__contains__),
    "payout_cycle": ("known word", WORDS["payout_cycle"].__contains__),
    "listing_status": ("known word", WORDS["listing_status"].__contains__),
    "payment_rank": ("known word", RANKS.__contains__),
}


@dataclass(frozen=True)
class Refused:
    source: str
    field: str
    rule: str


def checked(answer: SourceFacts) -> tuple[SourceFacts, tuple[Refused, ...]]:
    facts = replace(
        answer,
        company=words(answer.company, NAME),
        bond_name=words(answer.bond_name, NAME),
        series=words(answer.series),
        exchange=words(answer.exchange),
        coupon_percent=rounded(answer.coupon_percent),
        cover_percent=cut_off(answer.cover_percent),
        maturity_on=None if answer.no_end_date else answer.maturity_on,
    )
    wrong = {
        name: rule for name, (rule, fits) in RULES.items() if (v := getattr(facts, name)) is not None and not fits(v)
    }
    if facts.start_on and facts.maturity_on and facts.start_on > facts.maturity_on:
        wrong["start_on"] = "not after the maturity date"
    percent, kind = facts.cover_percent, facts.cover_kind
    if percent is not None and kind is None and "cover_percent" not in wrong:
        wrong["cover_kind"] = "known beside the percentage"
    fitting: dict[str, Any] = dict.fromkeys(wrong)
    if not facts.can_end_early:
        fitting["call_days"] = None
    if not facts.secured:
        fitting |= dict.fromkeys(COVER)
    elif percent is None or kind is None or wrong.keys() & {"cover_percent", "cover_kind"}:
        fitting |= {"cover_percent": None, "cover_kind": None}
    refused: list[str] = []
    for name in LISTS:
        cleaned = [cut(one) for one in getattr(facts, name)]
        with_text = [one for one in cleaned if one.text or name == "ended_ratings"]
        fitting[name] = tuple(one for one in with_text if one.agency in AGENCY_WORDS)
        if len(with_text) < len(cleaned):
            refused.append("grade text")
        if len(fitting[name]) < len(with_text):
            refused.append("known agency")
    facts = replace(facts, **fitting)
    rules = [*wrong.items(), *(("rating", rule) for rule in dict.fromkeys(refused))]
    return facts, tuple(Refused(answer.source, name, rule) for name, rule in rules)


def words(value: str | None, most: int | None = None) -> str | None:
    """A text without blanks around it; a text of blanks only counts as not sent."""
    return (value or "").strip()[:most].strip() or None


def rounded(value: Decimal | None) -> Decimal | None:
    """A number that is far outside the limits stays as it is, for the check to refuse it."""
    if value is None or not value.is_finite() or value.copy_abs() > MOST_ROUNDED:
        return value
    return value.quantize(FOUR_DECIMALS)


def cut_off(value: Decimal | None) -> Decimal | None:
    """Four decimals at most and never rounded up: 99.99999 percent is not the whole money."""
    if value is None or not value.is_finite() or value.copy_abs() > MOST_ROUNDED:
        return value
    return value.quantize(FOUR_DECIMALS, ROUND_DOWN)


def cut(rating: Rating) -> Rating:
    """The texts inside their limits; a grade that is none of the 26 grades is left empty, its text stays."""
    return replace(
        rating,
        grade=rating.grade if KNOWN_GRADE.fullmatch(rating.grade or "") else None,
        name=raw_name(rating.name) if rating.agency == "other" else None,
        outlook=words(rating.outlook, MOST),
        action=words(rating.action, MOST),
        watch=words(rating.watch, MOST),
        text=words(rating.text, MOST),
    )
