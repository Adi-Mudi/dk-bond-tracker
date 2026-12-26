import calendar
import datetime as dt
import itertools
import re
import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Literal

PayoutCycle = Literal["monthly", "quarterly", "halfYearly", "annual", "atMaturity"]
FailureKind = Literal[
    "unreachable", "timeout", "server_error", "rate_limited", "blocked", "layout_changed", "config_error"
]

SELLERS = ("grip", "ezbond", "goldenpi")
CURRENT_DAYS = 730
RATES_ISSUES = ("indiabondinfo", "bondcentral", "indiabonds", "nsdl", "cdsl")
MERGED = (
    "company",
    "issuer_type",
    "coupon_percent",
    "face_value_minor",
    "payout_cycle",
    "secured",
    "maturity_on",
    "credit_day",
    "listing_status",
)
MONTHS: Mapping[PayoutCycle, int] = {"monthly": 1, "quarterly": 3, "halfYearly": 6, "annual": 12}
EMPTY = {"", "-", "--", "na", "n.a", "n.a.", "n/a", "nil", "null", "none", "not applicable"}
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
LETTERS = r"(?:PP[-\s]MLD\s*)?(AAA|AA|A|BBB|BB|B|CCC|CC|C|D)([+-]?)(?![A-Z0-9])\s*(\((?:CE|SO)\))?"
AGENCY_NAMES = (
    r"(?:\[ICRA\]|(?<![A-Z])(?:CRISIL|ICRA|CARE|ACUIT[EÉ]|IND(?:-RA)?|BWR|IVR|SMERA|FITCH)(?![A-Z]))[\s:]*"
    r"(?:(?:PROVISIONAL|LONG[\s-]TERM|RATING|RATED)[\s:]*)*"
)
GRADE_AFTER_AGENCY = re.compile(AGENCY_NAMES + LETTERS)
GRADES = ("AAA", "AA", "A", "BBB", "BB", "B", "CCC", "CC", "C", "D")
LOW_GRADE = re.compile(r"BB?(?!B)|C|D")
GRADE_ALONE = re.compile(r"(?:PROVISIONAL\s+)?" + LETTERS)
OTHER_NAMES = re.compile(r"\((?:erstwhile|formerly|previously|earlier)\b.*?\)", re.IGNORECASE)
LEGAL_WORDS = re.compile(r"\b(?:(?:private|pvt)\b\.?\s+)?(?:limited|ltd)\b.*$", re.IGNORECASE)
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
    grade: str
    agency: str
    outlook: str | None = None
    rated_on: dt.date | None = None


@dataclass(frozen=True)
class NewsItem:
    title: str
    link: str
    published_at: dt.datetime | dt.date
    names_company: bool = False


@dataclass(frozen=True)
class SourceFacts:
    source: str
    isin: str | None = None
    company: str | None = None
    bond_name: str | None = None
    series: str | None = None
    exchange: str | None = None
    issuer_type: str | None = None
    secured: bool | None = None
    face_value_minor: int | None = None
    coupon_percent: Decimal | None = None
    payout_cycle: PayoutCycle | None = None
    credit_day: int | None = None
    interest_on: tuple[dt.date, ...] = ()
    start_on: dt.date | None = None
    maturity_on: dt.date | None = None
    listing_status: str | None = None
    ratings: tuple[Rating, ...] = ()
    ended_ratings: tuple[Rating, ...] = ()
    unrated: bool | None = None
    news: tuple[NewsItem, ...] = ()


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
    differing: tuple[Rating, ...] = ()


def merge(isin: str, answers: Sequence[SourceFacts], today: dt.date) -> BondFacts:
    of_bond = without_ended([one for one in answers if one.isin == isin])
    given: dict[str, SourceFacts] = {}
    for name in MERGED:
        having = [one for one in of_bond if getattr(one, name) is not None]
        sure = [one for one in having if getattr(one, name) != "unknown"]
        if having:
            given[name] = (sure or having)[0]
    if unsecured := [one for one in of_bond if one.secured is False]:
        given["secured"] = unsecured[0]
    if "payout_cycle" in given:
        cycle = given["payout_cycle"].payout_cycle
        same = [one for one in of_bond if one.credit_day is not None and one.payout_cycle in (None, cycle)]
        given.pop("credit_day", None)
        if same and cycle != "atMaturity":
            given["credit_day"] = same[0]
    values = {name: getattr(one, name) for name, one in given.items()}
    given_by = {name: one.source for name, one in given.items()}
    source, rating = newest_rating(of_bond)
    if rating:
        given_by["rating"] = source
    facts = SourceFacts(source="merged", isin=isin, **values)
    had_rating = any(one.ended_ratings for one in of_bond)
    unrated = False if rating else True if any(one.unrated for one in of_bond) and not had_rating else None
    differing = differing_ratings(of_bond, rating, today) if rating else ()
    return BondFacts(facts, rating, given_by, unrated, next_interest(facts, of_bond, today), differing)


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


def without_ended(answers: Sequence[SourceFacts]) -> list[SourceFacts]:
    ended = [(one.source, rating) for one in answers for rating in one.ended_ratings]
    return [
        replace(one, ratings=tuple(r for r in one.ratings if not any(ends(last, (one.source, r)) for last in ended)))
        for one in answers
    ]


def ends(last: tuple[str, Rating], pair: tuple[str, Rating]) -> bool:
    end, rating = last[1], pair[1]
    if end.agency != rating.agency or end.agency == "other":
        return False
    if end.rated_on is None or rating.rated_on is None:
        return last[0] == pair[0]
    return end.rated_on >= rating.rated_on


def newest_rating(answers: Sequence[SourceFacts]) -> tuple[str, Rating | None]:
    found = [(one.source, rating) for one in answers for rating in one.ratings]
    if not found:
        return "", None
    valid = [pair for pair in found if not any(replaces(other, pair) for other in found)]
    first, official = found[0][1].agency, found[0][0] in RATES_ISSUES
    chosen = newest([pair for pair in valid if pair[1].agency == first or not official])
    return newest([pair for pair in valid if warns(pair[1], chosen[1])] or [chosen])


def differing_ratings(answers: Sequence[SourceFacts], shown: Rating, today: dt.date) -> tuple[Rating, ...]:
    by_agency: dict[str, list[tuple[str, Rating]]] = {}
    for one in answers:
        for rating in one.ratings:
            if rating.agency != shown.agency and is_current(one.source, rating, today):
                by_agency.setdefault(rating.agency, []).append((one.source, rating))
    ratings = (shown, *(newest(pairs)[1] for pairs in by_agency.values()))
    return ratings if len({weakness(rating.grade) for rating in ratings}) > 1 else ()


def is_current(source: str, rating: Rating, today: dt.date) -> bool:
    if rating.rated_on is None:
        return source not in SELLERS
    return (today - rating.rated_on).days <= CURRENT_DAYS


def replaces(other: tuple[str, Rating], pair: tuple[str, Rating]) -> bool:
    later, earlier = other[1], pair[1]
    if later.agency != earlier.agency or later.agency == "other" or later.rated_on is None:
        return False
    if earlier.rated_on is None:
        return other[0] == pair[0]
    return later.rated_on > earlier.rated_on


def warns(rating: Rating, shown: Rating) -> bool:
    as_new = rating.rated_on is None or shown.rated_on is None or rating.rated_on >= shown.rated_on
    return as_new and LOW_GRADE.match(rating.grade) is not None


def newest(found: Sequence[tuple[str, Rating]]) -> tuple[str, Rating]:
    return max(found, key=lambda pair: (pair[1].rated_on or dt.date.min, weakness(pair[1].grade)))


def weakness(letters: str) -> tuple[int, int]:
    step = re.match(r"([A-D]+)([+-]?)", letters)
    return (GRADES.index(step[1]), ("+", "", "-").index(step[2])) if step else (0, 0)


def text(value: object) -> str | None:
    found = " ".join(str(value if value is not None else "").replace("\xa0", " ").split()).strip("\"' ")
    return None if found.lower() in EMPTY else found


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
    rate = Decimal(match.group(1)) if match else None
    return rate if rate is not None and rate <= 100 else None


def minor_units(value: object) -> int | None:
    amount = number(value)
    return int((amount * 100).to_integral_value()) if amount else None


def day(value: object) -> dt.date | None:
    found = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", text(value) or "")
    for form in DATE_FORMS:
        try:
            on = dt.datetime.strptime(found, form).replace(tzinfo=dt.UTC).date()
        except ValueError:
            continue
        return None if on.year == NO_END_YEAR else on
    return None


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
    found = (text(value) or "").upper()
    if ended(found):
        return None
    match = GRADE_AFTER_AGENCY.search(found) or GRADE_ALONE.match(found)
    return "".join(part or "" for part in match.groups()) if match else None


def outlook(value: object) -> str | None:
    match = re.search(
        r"(?<!non-)(?<!non )\b(?:stable|positive|negative|developing)\b", text(value) or "", re.IGNORECASE
    )
    return match.group().capitalize() if match else None


def company_key(value: object) -> str:
    words = OTHER_NAMES.sub(" ", text(value) or "").lower().replace("&", " and ")
    short = {"ltd": "limited", "pvt": "private", "co": "company", "corpn": "corporation"}
    return " ".join(short.get(word, word) for word in re.findall(r"[a-z0-9]+", words) if word != "the")


def spellings(name: str) -> list[str]:
    full = re.sub(
        r"\bPvt\b\.?", "Private", re.sub(r"\bLtd\b\.?", "Limited", name, flags=re.IGNORECASE), flags=re.IGNORECASE
    )
    other = re.sub(r"\sand\s", " & ", full, flags=re.IGNORECASE) if " & " not in full else full.replace(" & ", " and ")
    return list(dict.fromkeys([full, other]))


def without_legal_words(name: str) -> str:
    plain = re.sub(r"\(.*?\)", " ", name)
    return " ".join(LEGAL_WORDS.sub("", plain).split()) or name


def usual_day(dates: Iterable[dt.date]) -> int | None:
    found = list(dates)
    if not found:
        return None
    if len(found) > 1 and all(d.day == calendar.monthrange(d.year, d.month)[1] for d in found):
        return 31
    number_of_day, times = Counter(d.day for d in found).most_common(1)[0]
    return number_of_day if times * 5 >= len(found) * 4 else None
