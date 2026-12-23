import calendar
import datetime as dt
import itertools
import re
import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Literal

PayoutCycle = Literal["monthly", "quarterly", "halfYearly", "annual", "atMaturity"]
FailureKind = Literal[
    "unreachable", "timeout", "server_error", "rate_limited", "blocked", "layout_changed", "config_error"
]

RATES_ISSUES = ("indiabondinfo", "nsdl", "cdsl")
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
LETTERS = r"(?:PP-MLD\s*)?(AAA|AA|A|BBB|BB|B|C|D)([+-]?)(?![A-Z0-9])\s*(\((?:CE|SO)\))?"
AGENCY_NAMES = (
    r"(?:\[ICRA\]|(?<![A-Z])(?:CRISIL|ICRA|CARE|ACUIT[EÉ]|IND(?:-RA)?|BWR|IVR|SMERA|FITCH)(?![A-Z]))[\s:]*"
    r"(?:(?:PROVISIONAL|LONG[\s-]TERM|RATING|RATED)[\s:]*)*"
)
GRADE_AFTER_AGENCY = re.compile(AGENCY_NAMES + LETTERS)
GRADE_ALONE = re.compile(r"(?:PROVISIONAL\s+)?" + LETTERS)
OTHER_NAMES = re.compile(r"\((?:erstwhile|formerly|previously|earlier)\b.*?\)", re.IGNORECASE)
LEGAL_WORDS = re.compile(r"\b(?:(?:private|pvt)\b\.?\s+)?(?:limited|ltd)\b.*$", re.IGNORECASE)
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
    start_on: dt.date | None = None
    maturity_on: dt.date | None = None
    listing_status: str | None = None
    ratings: tuple[Rating, ...] = ()
    news: tuple[NewsItem, ...] = ()


@dataclass(frozen=True)
class BondFacts:
    facts: SourceFacts
    rating: Rating | None
    given_by: Mapping[str, str]


def merge(isin: str, answers: Sequence[SourceFacts]) -> BondFacts:
    of_bond = [one for one in answers if one.isin == isin]
    given: dict[str, SourceFacts] = {}
    for name in MERGED:
        having = [one for one in of_bond if getattr(one, name) is not None]
        sure = [one for one in having if getattr(one, name) != "unknown"]
        if having:
            given[name] = (sure or having)[0]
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
    return BondFacts(SourceFacts(source="merged", isin=isin, **values), rating, given_by)


def newest_rating(answers: Sequence[SourceFacts]) -> tuple[str, Rating | None]:
    found = [(one.source, rating) for one in answers for rating in one.ratings]
    if not found:
        return "", None
    if found[0][0] in RATES_ISSUES:
        found = [pair for pair in found if pair[1].agency == found[0][1].agency]
    return max(found, key=lambda pair: pair[1].rated_on or dt.date.min)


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
            return dt.datetime.strptime(found, form).replace(tzinfo=dt.UTC).date()
        except ValueError:
            continue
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
    return dt.datetime.strptime(f"{date} {clock} {zone}", "%d %b %Y %H:%M:%S %z").astimezone(dt.UTC)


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
    return next((name for word, name in AGENCIES if word in found), "other") if found else None


def grade(value: object) -> str | None:
    found = (text(value) or "").upper()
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
