import calendar
import datetime as dt
import itertools
import re
import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Literal

from backend.src.features.sync.cover import COVER
from backend.src.features.sync.grades import letters
from backend.src.features.sync.money_risks import RANKS
from backend.src.features.sync.rating_facts import RatingStory
from backend.src.shared.texts import text

PayoutCycle = Literal["monthly", "quarterly", "halfYearly", "annual", "atMaturity"]
FailureKind = Literal[
    "unreachable", "timeout", "server_error", "rate_limited", "blocked", "layout_changed", "config_error"
]

CURRENT_DAYS = 730
MERGED = (
    "company",
    "bond_name",
    "series",
    "exchange",
    "issuer_type",
    "coupon_percent",
    "face_value_minor",
    "payout_cycle",
    "secured",
    "start_on",
    "listing_status",
)
MONTHS: Mapping[PayoutCycle, int] = {"monthly": 1, "quarterly": 3, "halfYearly": 6, "annual": 12}
CYCLES: tuple[tuple[str, PayoutCycle], ...] = (
    (r"half|semi|(?:twice|two times|2 times) (?:a|per) year|(?:six|6) month", "halfYearly"),
    (r"quarter|(?:four|4) times (?:a|per) year|(?:three|3) month", "quarterly"),
    (r"(?:twelve|12) times (?:a|per) year|month", "monthly"),
    (r"once (?:a|per|in a) year|annual|(?<!times a )(?<!times per )year", "annual"),
    (r"maturity|cumulative", "atMaturity"),
)
GAPS: tuple[tuple[int, int, PayoutCycle], ...] = (
    (26, 35, "monthly"),
    (85, 97, "quarterly"),
    (175, 190, "halfYearly"),
    (358, 372, "annual"),
)
AGENCIES = (
    ("crisil", "crisil"),
    ("icra", "icra"),
    ("care", "care"),
    ("acuite", "acuite"),
    ("acuité", "acuite"),
    ("india rating", "indiaRatings"),
    ("ind-ra", "indiaRatings"),
)
ENDED = re.compile(
    r"(?<!not)(?<!not[\s-])(?<!no )(?<!non)(?<!non[\s-])(?:withdr|suspend|discontinu|\bWD\b)", re.IGNORECASE
)
NO_END_YEAR = 9999
DATE_FORMS = (
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d-%b-%Y",
    "%d %b %Y",
    "%Y-%m-%d",
    "%d-%b-%y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %y",
)


class SourceFailed(Exception):
    """`answered`: the facts whose own page did answer, though the website failed as a whole (FEAT-237 XC-18 (8))."""

    answered: frozenset[str] = frozenset()

    def __init__(self, kind: FailureKind, field: str = "", retry_after: int = 0) -> None:
        super().__init__(f"{kind}: {field}" if field else kind)
        self.kind = kind
        self.field = field
        self.retry_after = retry_after


@dataclass(frozen=True)
class Subject:
    isin: str
    company: str | None = None

    def need_company(self) -> str:
        if not self.company:
            raise SourceFailed("config_error", "company name")
        return self.company


@dataclass(frozen=True)
class Rating:
    """A rating as one website says it. `text` is the grade as sent; `name` only for an agency without a code."""

    grade: str | None
    agency: str
    outlook: str | None = None
    rated_on: dt.date | None = None
    name: str | None = None
    action: str | None = None
    watch: str | None = None
    text: str | None = None


@dataclass(frozen=True)
class NewsItem:
    title: str
    link: str
    published_at: dt.datetime | dt.date
    names_company: bool = False


@dataclass(frozen=True)
class SourceFacts:
    """`unread`: the facts whose page could not be read, so this website is silent for them (FEAT-237 XC-18 (9))."""

    source: str
    isin: str | None = None
    company: str | None = None
    bond_name: str | None = None
    series: str | None = None
    exchange: str | None = None
    issuer_type: str | None = None
    secured: bool | None = None
    cover_percent: Decimal | None = None
    cover_kind: str | None = None
    cover_text: str | None = None
    face_value_minor: int | None = None
    coupon_percent: Decimal | None = None
    payout_cycle: PayoutCycle | None = None
    credit_day: int | None = None
    interest_on: tuple[dt.date, ...] = ()
    start_on: dt.date | None = None
    maturity_on: dt.date | None = None
    no_end_date: bool | None = None
    listing_status: str | None = None
    can_end_early: bool | None = None
    call_days: tuple[dt.date, ...] | None = None
    payment_rank: str | None = None
    deep_discount: bool | None = None
    ratings: tuple[Rating, ...] = ()
    ended_ratings: tuple[Rating, ...] = ()
    earlier_ratings: tuple[Rating, ...] = ()
    unrated: bool | None = None
    news: tuple[NewsItem, ...] = ()
    unread: frozenset[str] = frozenset()


@dataclass(frozen=True)
class NextInterest:
    on: dt.date
    estimated: bool


@dataclass(frozen=True)
class BondFacts:
    facts: SourceFacts
    rating: Rating | None
    given_by: Mapping[str, str]
    unrated: bool | None = None
    next_interest: NextInterest | None = None
    story: RatingStory = field(default_factory=RatingStory)
    older: tuple[str, ...] = ()
    said_on: Mapping[str, dt.date] = field(default_factory=dict)

    @property
    def stale(self) -> bool:
        return bool(self.older)


def merge(isin: str, answers: Sequence[SourceFacts]) -> BondFacts:
    """The facts of the bond, each from the first website that has it; the rating is joining's work."""
    of_bond = [one for one in answers if one.isin == isin]
    given: dict[str, SourceFacts] = {}
    for name in MERGED:
        having = [one for one in of_bond if getattr(one, name) is not None]
        sure = [one for one in having if getattr(one, name) != "unknown"]
        if having:
            given[name] = (sure or having)[0]
    if unsecured := [one for one in of_bond if one.secured is False]:
        given["secured"] = unsecured[0]
    if "secured" in given and given["secured"].secured:
        covered = [one for one in of_bond if one.secured and any(getattr(one, name) is not None for name in COVER)]
        given |= dict.fromkeys(COVER, covered[0]) if covered else {}
    if website := day_giver(of_bond, given["payout_cycle"].payout_cycle if "payout_cycle" in given else None):
        given["credit_day"] = website
    given |= money_risks(of_bond)
    values = {name: getattr(one, name) for name, one in given.items()}
    if ending := next((one for one in of_bond if one.maturity_on or one.no_end_date), None):
        given["maturity_on"] = ending
        values |= {"maturity_on": ending.maturity_on, "no_end_date": ending.no_end_date}
    given_by = {name: one.source for name, one in given.items()}
    return BondFacts(SourceFacts(source="merged", isin=isin, **values), None, given_by)


def day_giver(answers: Sequence[SourceFacts], cycle: str | None) -> SourceFacts | None:
    """The cycle and the day are one pair: a day comes only from a website that says this cycle."""
    told = (one for one in answers if one.payout_cycle == cycle and one.credit_day is not None)
    return None if cycle == "atMaturity" else next(told, None)


def money_risks(of_bond: Sequence[SourceFacts]) -> dict[str, SourceFacts]:
    """One website that names a risk is enough; another one that is silent or says the opposite does not hide it."""
    given: dict[str, SourceFacts] = {}
    told = [one for one in of_bond if one.can_end_early is not None]
    if yes := [one for one in told if one.can_end_early]:
        given["can_end_early"] = next((one for one in yes if one.call_days), yes[0])
        given |= {"call_days": given["can_end_early"]} if given["can_end_early"].call_days else {}
    elif told:
        given["can_end_early"] = told[0]
    if ranked := [one for one in of_bond if one.payment_rank in RANKS]:
        given["payment_rank"] = max(ranked, key=lambda one: RANKS.index(one.payment_rank or "senior"))
    if named := [one for one in of_bond if one.deep_discount]:
        given["deep_discount"] = named[0]
    return given


def next_interest(facts: SourceFacts, answers: Sequence[SourceFacts], today: dt.date) -> NextInterest | None:
    pays, end = facts.payout_cycle, facts.maturity_on
    if pays == "atMaturity" or facts.coupon_percent == 0 or (end and end < today):
        return None
    lists = [one.interest_on for one in answers if one.payout_cycle in (None, pays)]
    for dates in lists:
        if ahead := [one for one in dates if one >= today]:
            return NextInterest(min(ahead), estimated=False)
    known = max((one for dates in lists for one in dates), default=end)
    if pays is None or known is None:
        return None
    on = next_in_cycle(known, MONTHS[pays], facts.credit_day or known.day, today)
    return NextInterest(min(on, end) if end else on, estimated=True)


def next_in_cycle(known: dt.date, months: int, day_of_month: int, today: dt.date) -> dt.date:
    now = today.year * 12 + today.month - 1
    first = now + (known.year * 12 + known.month - 1 - now) % months
    return next(on for step in (0, months) if (on := day_in_month(first + step, day_of_month)) >= today)


def day_in_month(count: int, day_of_month: int) -> dt.date:
    year, month = count // 12, count % 12 + 1
    return dt.date(year, month, min(day_of_month, calendar.monthrange(year, month)[1]))


def number(value: object) -> Decimal | None:
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text(value) or "")
    try:
        return Decimal(match.group().replace(",", "")) if match else None
    except InvalidOperation:
        return None


def percent(value: object) -> Decimal | None:
    found = text(value)
    if found and re.search(r"\bzero\b", found, re.IGNORECASE):
        return Decimal(0)
    match = re.fullmatch(r"(\d{1,3}(?:\.\d+)?)\s*(?:%.*)?", found or "", re.DOTALL)
    return Decimal(match.group(1)) if match else None


def minor_units(value: object) -> int | None:
    amount = number(value)
    sign = -1 if (text(value) or "").startswith("-") else 1
    return sign * int((amount * 100).to_integral_value()) if amount else None


def written_day(value: object) -> dt.date | None:
    found = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", text(value) or "")
    for form in DATE_FORMS:
        try:
            return dt.datetime.strptime(found, form).replace(tzinfo=dt.UTC).date()
        except ValueError:
            continue
    return None


def day(value: object) -> dt.date | None:
    on = written_day(value)
    return None if on is None or on.year == NO_END_YEAR else on


def endless(*written: object) -> bool | None:
    return any(on.year == NO_END_YEAR for one in written if (on := written_day(one))) or None


def moment(value: object) -> dt.datetime | dt.date | None:
    found = (text(value) or "").replace(",", "")
    match = re.search(r"(\d{1,2} [A-Z][a-z]{2} \d{4})(?: (\d{2}:\d{2}:\d{2}))?(?: ([+-]\d{4}|GMT))?", found)
    if not match:
        return None
    date, clock, zone = match.groups()
    if clock is None:
        return day(date)
    zone = "+0000" if zone == "GMT" else zone or "+0530"
    try:
        return dt.datetime.strptime(f"{date} {clock} {zone}", "%d %b %Y %H:%M:%S %z").astimezone(dt.UTC)
    except (ValueError, OverflowError):
        return None


def cycle(value: object) -> PayoutCycle | None:
    found = (text(value) or "").lower()
    return next((name for pattern, name in CYCLES if re.search(pattern, found)), None)


def cycle_of(dates: Iterable[dt.date]) -> PayoutCycle | None:
    found = sorted(set(dates))
    if len(found) < 3:
        return None
    gap = statistics.median((later - earlier).days for earlier, later in itertools.pairwise(found))
    return next((name for low, high, name in GAPS if low <= gap <= high), None)


def agency(value: object) -> str | None:
    found = (text(value) or "").lower()
    known = next((name for word, name in AGENCIES if word in found), None)
    return known or ("indiaRatings" if re.match(r"ind\b", found) else "other" if found else None)


def ended(*values: object) -> bool:
    return any(ENDED.search(text(value) or "") for value in values)


def grade(value: object) -> str | None:
    return None if ended(value) else letters(value)


def outlook(value: object) -> str | None:
    match = re.search(
        r"(?<!non-)(?<!non )\b(?:stable|positive|negative|developing)\b", text(value) or "", re.IGNORECASE
    )
    return match.group().capitalize() if match else None


def usual_day(dates: Iterable[dt.date]) -> int | None:
    found = list(dates)
    if not found:
        return None
    if len(found) > 1 and all(d.day == calendar.monthrange(d.year, d.month)[1] for d in found):
        return 31
    number_of_day, times = Counter(d.day for d in found).most_common(1)[0]
    return number_of_day if times * 5 >= len(found) * 4 else None
