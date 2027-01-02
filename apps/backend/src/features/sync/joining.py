"""The stored facts and the answers of today become one result, for the database and for the form (FEAT-237 §11)."""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from backend.src.features.sync import evidence
from backend.src.features.sync.agency_names import one_name
from backend.src.features.sync.cover import COVER
from backend.src.features.sync.evidence import Heard, Sentence
from backend.src.features.sync.money_risks import RISKS, coming
from backend.src.features.sync.names import company_key
from backend.src.features.sync.rating_story import tell
from backend.src.features.sync.rules import (
    BondFacts,
    SourceFacts,
    merge,
    next_interest,
)
from backend.src.features.sync.steady import (
    NO_WEBSITE,
    coming_in,
    confirmed,
    day_of,
    ending,
    source_of,
)

FACTS = (
    "company",
    "bond_name",
    "series",
    "exchange",
    "issuer_type",
    "secured",
    "face_value_minor",
    "coupon_percent",
    "payout_cycle",
    "start_on",
    "maturity_on",
    "listing_status",
    "credit_day",
    *COVER,
    *RISKS,
)
NOT_IN_THE_HISTORY = ("cover_text", "call_days", "deep_discount")
ON_THE_FORM = (
    "company",
    "rating",
    "coupon_percent",
    "face_value_minor",
    "payout_cycle",
    "issuer_type",
    "listing_status",
    "maturity_on",
    "credit_day",
    "secured",
)


@dataclass(frozen=True)
class Stored:
    """`failed`: the websites that failed in this Fetch; their facts stay (task 699). `name_stays`: the website of the
    company name is silent and stands before every other one that says it, so it stays."""

    facts: SourceFacts
    sources: Mapping[str, str]
    unrated: bool = False
    fetched: bool = False
    ratings: tuple[Sentence, ...] = ()
    said_on: Mapping[str, dt.date] = field(default_factory=dict)
    failed: frozenset[str] = frozenset()
    name_stays: bool = False


@dataclass(frozen=True)
class Moments:
    """The first Save of a bond and the last look at its Details, 0 when there was none, and its last Fetch or Sync."""

    bond: str
    saved_at: int
    seen_at: int
    fetched_at: int | None


@dataclass(frozen=True)
class FactChange:
    fact: str
    old: object
    new: object
    source: str


@dataclass(frozen=True)
class Joined:
    facts: SourceFacts
    sources: Mapping[str, str]
    unrated: bool
    heard: Heard
    changes: tuple[FactChange, ...]
    answer: BondFacts
    said_on: Mapping[str, dt.date]


def join(
    stored: Stored, answers: Sequence[SourceFacts], today: dt.date, now_ms: int, *, for_list: bool = False
) -> Joined:
    """The list shows no story and no change, so with `for_list` only a bond without a rating and without a fact of a
    website gets its story: its past alone says whether a website knows it."""
    isin = stored.facts.isin or ""
    sent = merge(isin, answers)
    facts, sources, kept, told = join_facts(stored, sent, answers, today)
    said_on = {**stored.said_on, **dict.fromkeys(told, today)}
    heard = evidence.hear(stored.ratings, answers, now_ms)
    ratings = evidence.shown(heard.rows, today)
    says = {one.unrated for one in answers}
    unrated = True in says or (stored.unrated and False not in says)
    unrated = unrated and not ratings and not evidence.says_ended(heard.rows)
    changes = fact_changes(stored, facts, sources) if stored.fetched and not for_list else ()
    if not all(evidence.confirmed(one, heard) for one in ratings) or (unrated and True not in says):
        kept = kept | {"rating"}
    answer = shown((facts, sources), ratings, answers, today)
    if not (for_list and (answer.rating or answer.given_by)):
        answer = replace(answer, story=tell(heard.rows, facts.start_on, today))
    answer = replace(answer, said_on=days_of(answer, said_on, ratings))
    answer = replace(
        answer, unrated=False if ratings else unrated or None, older=tuple(name for name in ON_THE_FORM if name in kept)
    )
    return Joined(facts, sources, unrated, heard, changes, answer, said_on)


def days_of(answer: BondFacts, said_on: Mapping[str, dt.date], ratings: Sequence[Sentence]) -> dict[str, dt.date]:
    """For each fact of a website the day on which it last said it (DS-06)."""
    days = {name: said_on[name] for name in answer.given_by if name in said_on}
    if "rating" in answer.given_by:
        days["rating"] = evidence.said_on(ratings[0])
    return days


def join_facts(
    stored: Stored, sent: BondFacts, answers: Sequence[SourceFacts], day: dt.date
) -> tuple[SourceFacts, dict[str, str], set[str], set[str]]:
    """The facts, the website of each, those that are marked old, and those that their own website says today."""
    before = stored.facts
    by_code = {one.source: one for one in answers}
    given = coming_in(stored, {name: by_code[code] for name, code in sent.given_by.items()}, answers, day)
    given.pop("credit_day", None)
    new = {name: getattr(one, name) for name, one in given.items()}
    if new.get("listing_status") == "unknown" and before.listing_status not in (None, "unknown"):
        del new["listing_status"]
    if "company" in new and company_key(new["company"]) == company_key(before.company):
        new["company"] = before.company
    told = set(new)
    kept = {name for name in FACTS if name not in new and ending(before, name) is not None}
    sources = {name: source_of(stored, name) for name in kept}
    sources |= {name: given[name].source for name in new}
    if "maturity_on" in new:
        new["no_end_date"] = given["maturity_on"].no_end_date or None
    facts = replace(before, **new)
    same = confirmed(stored, kept - {"credit_day"}, answers)
    told |= {
        name for name in same if confirmed(stored, {name}, [one for one in answers if one.source == sources[name]])
    }
    kept -= same | {"credit_day"}
    day_of_interest, website = day_of(stored, facts.payout_cycle, answers)
    facts = replace(facts, credit_day=day_of_interest)
    if website or before.credit_day is not None:
        sources["credit_day"] = sources["payout_cycle"] if website is None else website
    pair = facts.payout_cycle, day_of_interest
    say_so = {one.source for one in answers if (one.payout_cycle, one.credit_day) == pair}
    told |= {"credit_day"} if website in say_so else set()
    kept |= set() if say_so else {"credit_day"}
    if facts.start_on and facts.maturity_on and facts.start_on > facts.maturity_on:
        end = facts.maturity_on
        fits = [(one.start_on, one.source) for one in answers if one.start_on and one.start_on <= end]
        fits += [(before.start_on, source_of(stored, "start_on"))] if before.start_on and before.start_on <= end else []
        start, source = fits[0] if fits else (None, sources["maturity_on"])
        facts = replace(facts, start_on=start)
        sources["start_on"] = source
        if start != before.start_on:
            told.add("start_on")
    if not facts.secured and any(getattr(facts, name) is not None for name in COVER):
        facts = replace(facts, cover_percent=None, cover_kind=None, cover_text=None)
        sources |= dict.fromkeys(COVER, sources.get("secured", ""))
    days = coming(facts.call_days or (), day) if facts.can_end_early else None
    facts = replace(facts, call_days=days)
    kept = {name for name in kept if getattr(facts, name) not in (None, "unknown")}
    kept -= set() if sources.get("company") else {"company"}  # no website said it for this bond, so none is down
    return facts, sources, kept | {"secured"} if kept & set(COVER) else kept, told


def fact_changes(stored: Stored, facts: SourceFacts, sources: Mapping[str, str]) -> tuple[FactChange, ...]:
    pairs = [
        (name, ending(stored.facts, name), ending(facts, name)) for name in FACTS if name not in NOT_IN_THE_HISTORY
    ]
    return tuple(FactChange(name, old, new, sources[name]) for name, old, new in pairs if old != new)


def shown(
    joined: tuple[SourceFacts, Mapping[str, str]],
    ratings: Sequence[Sentence],
    answers: Sequence[SourceFacts],
    today: dt.date,
) -> BondFacts:
    facts, sources = joined
    given = {name: code for name, code in sources.items() if code not in NO_WEBSITE and ending(facts, name) is not None}
    coming = next_interest(facts, answers, today)
    if not ratings:
        return BondFacts(facts, None, given, None, coming)
    if ratings[0].source:
        given["rating"] = ratings[0].source
    first = ratings[0].rating
    rating = replace(first, rated_on=evidence.day_of(ratings[0]), name=one_name(first.name))
    return BondFacts(facts, rating, given, None, coming)
