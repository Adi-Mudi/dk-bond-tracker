"""The bought bonds as the Portfolio lists them: the dangerous first, then by the day of the payout, page by page."""

import base64
import binascii
import datetime as dt
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any

from backend.src.features.portfolio import rules
from backend.src.features.portfolio.plan import COUPON_PARTS, terms_of
from backend.src.features.portfolio.rules import STATES, Bought, Holding, Payment, Saved
from backend.src.features.sync import saved
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.liquidity import Liquidity
from backend.src.features.sync.payouts import PayoutPlan
from backend.src.features.sync.rules import BondFacts, SourceFacts
from backend.src.features.sync.saved import SavedFacts
from backend.src.shared.errors import ValidationFailed

LIMIT = 100
UNRATED = "unrated"
GROUPS: Mapping[str, tuple[str, ...]] = {
    "allHoldings": STATES,
    "activeAccruing": ("Danger", "On-going"),
    "maturingRedeemed": ("Maturing", "Matured"),
}
Rows = tuple[Holding, Sequence[Payment], Sequence[Sentence]]
Key = tuple[int, str, str, str]


@dataclass(frozen=True)
class Held:
    """A holding with its payments by month and what is worked out of them for one day."""

    one: Holding
    payments: Mapping[str, Payment]
    bought: Bought

    @property
    def company(self) -> str:
        return self.one.company_name or self.one.isin

    @property
    def status(self) -> rules.StateName:
        return self.bought.state.name


@dataclass(frozen=True)
class RatingShown:
    grade: str | None = None
    agency: str | None = None
    name: str | None = None
    unrated: bool | None = None


@dataclass(frozen=True)
class Shown:
    """A bought bond with what only its card and its page need."""

    held: Held
    facts: SavedFacts
    plan: PayoutPlan
    liquidity: Liquidity
    today: dt.date

    @property
    def rating(self) -> RatingShown:
        return rating_of(self.held.one, self.facts.answer)


@dataclass(frozen=True)
class Counts:
    """Of every holding; no search and no filter changes them."""

    holding: int
    danger: int
    on_going: int
    maturing: int
    matured: int


@dataclass(frozen=True)
class Page:
    rows: Sequence[Held]
    cursor: str | None
    found: int
    counts: Counts


@dataclass(frozen=True)
class HeldPage:
    """A page with its rows worked out in full."""

    page: Page
    rows: Sequence[Shown]


def rating_of(one: Holding, answer: BondFacts) -> RatingShown:
    """The rating that counts: the own one, else the one of the websites."""
    if own := one.own.get("rating"):
        unrated = own["grade"] == UNRATED
        return RatingShown(None if unrated else own["grade"], own["agency"], unrated=unrated)
    if found := answer.rating:
        return RatingShown(found.grade, found.agency, found.name, answer.unrated)
    return RatingShown(unrated=answer.unrated)


def facts_of(one: Holding) -> SourceFacts:
    """What counts for the bond, in the words of a website; the day of the holding comes before every other one."""
    found = terms_facts(one.facts, one.start_on)
    return replace(found, credit_day=one.credit_day) if one.credit_day else found


def terms_facts(facts: Mapping[str, Any], start_on: dt.date | None) -> SourceFacts:
    coupon = facts["coupon_percent"]
    return SourceFacts(
        "stored",
        face_value_minor=facts["face_value_minor"],
        coupon_percent=None if coupon is None else Decimal(coupon) / COUPON_PARTS,
        payout_cycle=facts["payout_cycle"],
        credit_day=facts["credit_day"],
        start_on=start_on,
        maturity_on=day(facts["maturity_on"]),
        no_end_date=bool(facts["has_no_end_date"]) or None,
    )


def day(text: str | None) -> dt.date | None:
    return dt.date.fromisoformat(text) if text else None


def own_terms(one: Holding) -> dict[str, Any]:
    """The values of the owner that move the payouts."""
    counting, names = facts_of(one), {"coupon_percent", "payout_cycle", "credit_day"} & one.own.keys()
    if "maturity_on" in one.own:
        names |= {"maturity_on", "no_end_date"}
    if one.credit_day:
        names.add("credit_day")
    return {name: getattr(counting, name) for name in names}


def as_saved(one: Payment) -> Saved:
    amount = one.proceeds if one.kind == "earlyExit" else one.received
    kind: Any = one.kind
    on = one.exit_on or one.credit_on
    return Saved(one.month, kind, amount or 0, one.principal or 0, one.tds or 0, on, one.not_for_me)


def held_of(rows: Rows, today: dt.date) -> Held:
    """From the stored rows and the day alone, so it can be kept in memory."""
    one, payments, ratings = rows
    terms = terms_of(facts_of(one), one.purchase_on, one.quantity, one.credit_day)
    bought = rules.worked_out(terms, [as_saved(each) for each in payments], ratings, today)
    return Held(one, {each.month: each for each in payments}, bought)


def shown_of(held: Held, facts: SavedFacts, traded: Liquidity, today: dt.date) -> Shown:
    return Shown(held, facts, saved.payouts(facts.answer, own_terms(held.one), today), traded, today)


def counts_of(found: Sequence[Held]) -> Counts:
    states = [one.status for one in found]
    return Counts(len(states), *(states.count(name) for name in ("Danger", "On-going", "Maturing", "Matured")))


def page_of(found: Sequence[Held], query: Mapping[str, Any]) -> Page:
    words = (query.get("q") or "").strip().casefold()
    status, group = query.get("status"), query.get("group") or "allHoldings"
    asked = [status or "", group, words]
    fitting = sorted(((key_of(one), one) for one in found if fits(one, words, status, group)), key=lambda pair: pair[0])
    after, limit = opened(query.get("cursor"), asked), query.get("limit", LIMIT)
    left = [pair for pair in fitting if after is None or pair[0] > after]
    cursor = closed(asked, left[limit - 1][0]) if len(left) > limit else None
    return Page([one for _, one in left[:limit]], cursor, len(fitting), counts_of(found))


def key_of(one: Held) -> Key:
    line = rules.last_or_next(one.bought.lines, is_repaid=one.bought.is_repaid)
    on = line.paid_on.isoformat() if line else "9999"
    return STATES.index(one.status), on, one.company.casefold(), one.one.row


def fits(one: Held, words: str, status: str | None, group: str) -> bool:
    holding = one.one
    shown = holding.shown
    names = (
        one.company,
        shown["bond_name"],
        holding.isin,
        holding.broker,
        holding.broker_ref,
        shown["goal_name"],
    )
    return (
        status in (None, one.status)
        and one.status in GROUPS[group]
        and any(words in name.casefold() for name in names if name)
    )


def closed(asked: Sequence[str], key: Key) -> str:
    return base64.urlsafe_b64encode(json.dumps([*asked, *key]).encode()).decode()


def opened(cursor: str | None, asked: Sequence[str]) -> Key | None:
    """A cursor belongs to one question; with another one it is refused."""
    if cursor is None:
        return None
    try:
        found = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    except (ValueError, binascii.Error):
        found = None
    if isinstance(found, list) and [type(one) for one in found] == [str, str, str, int, str, str, str]:
        group, on, company, row = found[len(asked) :]
        if found[: len(asked)] == asked:
            return group, on, company, row
    raise ValidationFailed(errors=[("query:/cursor", "is no cursor of this list")])
