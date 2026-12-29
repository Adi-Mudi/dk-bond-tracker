"""The rating sentences of the websites: how they are kept, and which rating they show (FEAT-237 §11, DBC-41)."""

import datetime as dt
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from backend.src.features.sync.agency_names import one_name
from backend.src.features.sync.grades import ending_order, low_grade, weakness
from backend.src.features.sync.rules import CURRENT_DAYS, Rating, SourceFacts

INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))
UNNAMED = "other"
NO_SURE_DAY = "goldenpi"  # its day stands beside the rating document, perhaps not the day of the rating
Kind = Literal["valid", "earlier", "ended"]
Agency = tuple[str | None, ...]


@dataclass(frozen=True)
class Sentence:
    """What one website said about one rating, in one unbroken run. The old app is no website: its source is None."""

    source: str | None
    kind: Kind
    rating: Rating
    first_seen: int
    last_seen: int
    row: str | None = None


@dataclass(frozen=True)
class Heard:
    """Every sentence of a bond after one Fetch. `new` and `again` are what the database has to write."""

    rows: tuple[Sentence, ...]
    new: tuple[Sentence, ...]
    again: tuple[Sentence, ...]
    stamp: int


def hear(before: Sequence[Sentence], answers: Iterable[SourceFacts], now_ms: int) -> Heard:
    """A sentence of the last answer of its website goes on; every other one begins a new run."""
    stamp = max([now_ms, *(one.last_seen + 1 for one in before)])
    new, again, said = [], [], []
    for answer in answers:
        last = {(one.kind, one.rating): one for one in last_answer(before, answer.source)}
        for kind, rating in dict.fromkeys(sentences(answer)):
            if known := last.get((kind, rating)):
                again.append(replace(known, last_seen=stamp))
                said.append(again[-1])
            else:
                new.append(Sentence(answer.source, kind, rating, stamp, stamp))
                said.append(new[-1])
    moved = {run_of(one) for one in again}
    return Heard((*said, *(one for one in before if run_of(one) not in moved)), tuple(new), tuple(again), stamp)


def run_of(one: Sentence) -> tuple[str | None, Kind, Rating, int]:
    return one.source, one.kind, one.rating, one.first_seen


def sentences(answer: SourceFacts) -> list[tuple[Kind, Rating]]:
    valid: list[tuple[Kind, Rating]] = [("valid", one) for one in answer.ratings]
    earlier: list[tuple[Kind, Rating]] = [("earlier", one) for one in answer.earlier_ratings]
    return [*valid, *earlier, *(("ended", one) for one in answer.ended_ratings)]


def last_answer(rows: Sequence[Sentence], source: str | None) -> list[Sentence]:
    own = [one for one in rows if one.source == source]
    last = max((one.last_seen for one in own), default=0)
    return [one for one in own if one.last_seen == last]


def agency_of(one: Sentence) -> Agency:
    """An agency is one on every website, by any of its names; without a name each website stands for itself."""
    who, name = one.rating.agency, one_name(one.rating.name)
    return (who,) if who != UNNAMED else (who, name) if name else (who, None, one.source)


def said_on(one: Sentence) -> dt.date:
    """The day in India on which the website last said it."""
    return dt.datetime.fromtimestamp(one.last_seen / 1000, INDIA).date()


def day_of(one: Sentence) -> dt.date | None:
    """The day that counts: none when it had not come yet at the last answer."""
    on = one.rating.rated_on
    return on if on and on <= said_on(one) and one.source != NO_SURE_DAY else None


def shown(rows: Sequence[Sentence], today: dt.date) -> tuple[Sentence, ...]:
    """The ratings of the agencies, the one of the form first: the lowest of the last two years (FE-D-18).

    Only without any of the last two years it is the lowest of the older ones."""
    rated = [one for one in rows if one.kind == "valid" and one.rating.grade]
    found = ((who, present(who, rows, rated)) for who in dict.fromkeys(map(agency_of, rated)))
    chosen = [one for who, left in found if left for one in of_agency(who, left, today)]
    return tuple(sorted(chosen, key=lambda one: (not is_new(one, today), *lowest(one))))


def of_agency(who: Agency, left: Sequence[Sentence], today: dt.date) -> list[Sentence]:
    """Its rating of the last two years and, beside it, an older low one that no later rating is known to replace."""
    new = [one for one in left if is_new(one, today)]
    old_low = [one for one in left if one not in new and is_low(one)]
    replaced = who[:2] != (UNNAMED, None) and any(day_of(one) for one in new)
    if not new or not old_low or replaced:
        return [choose(who, new or left)]
    return [choose(who, new), choose(who, old_low)]


def is_new(one: Sentence, today: dt.date) -> bool:
    on = day_of(one)
    return on is None or (today - on).days <= CURRENT_DAYS


def present(who: Agency, rows: Sequence[Sentence], rated: Sequence[Sentence]) -> list[Sentence]:
    """The ratings of the last answers of the websites that no end covers; without a website, those of the old app."""
    web = [one for one in rated if one.source]
    own = [one for one in web if agency_of(one) == who]
    ends = [one for one in rows if one.kind == "ended" and agency_of(one) == who]
    if own or ends or (who[0] == UNNAMED and web):
        last = [one for one in own if one in last_answer(own, one.source)]
        return [one for one in last if not any(covers(end, one) for end in ends)]
    return [one for one in rated if agency_of(one) == who]


def choose(who: Agency, left: Sequence[Sentence]) -> Sentence:
    """The weakest low rating that a better one does not beat, or else the newest one (FEAT-009 XC-31 (7)).

    Two ratings of one website without a name can be two agencies, so the weakest low one shows, with a day or not.
    A named agency's low rating without a day gives way only to a better one with a day of the same website."""
    first = min(left, key=newest)
    low = [one for one in left if is_low(one)]
    if who[:2] != (UNNAMED, None):
        weak = weakness(first.rating.grade)
        low = [
            one for one in low if day_of(one) is None and weakness(one.rating.grade) >= weak and not raised(one, left)
        ]
    return min(low, key=lowest, default=first)


def raised(low: Sentence, left: Sequence[Sentence]) -> bool:
    with_day = [one for one in left if one.source == low.source and day_of(one)]
    return bool(with_day) and not is_low(min(with_day, key=newest))


def is_low(one: Sentence) -> bool:
    return low_grade(one.rating.grade)


def covers(end: Sentence, one: Sentence) -> bool:
    ended_on, rated_on = day_of(end), day_of(one)
    if ended_on and rated_on:
        return ended_on >= rated_on
    if end.source == one.source:
        return end.last_seen >= one.last_seen
    return end.first_seen > one.last_seen


def newest(one: Sentence) -> tuple[int, int, int, int, str, str]:
    """The newest day first, then the weakest grade, "(CE)" and "(SO)" before the plain spelling, the website, its words."""
    grade, step = weakness(one.rating.grade)
    return -days_of(one), -grade, -step, ending_order(one.rating.grade), one.source or "", words(one)


def words(one: Sentence) -> str:
    """So that the order of the rows never decides between two sentences that differ only in these words."""
    said = one.rating
    return repr((said.outlook, said.action, said.watch, said.text))


def lowest(one: Sentence) -> tuple[int, int, int, int, str, str, str, str]:
    """The weakest grade first, then the newest day, the spelling, the agency, the website."""
    day, grade, step, special, source, said = newest(one)
    return grade, step, day, special, one.rating.agency, one.rating.name or "", source, said


def days_of(one: Sentence) -> int:
    on = day_of(one)
    return on.toordinal() if on else 0


def confirmed(one: Sentence, heard: Heard) -> bool:
    """Whether a website of this Fetch names the shown grade, and not with an earlier day."""
    on = day_of(one)
    same = [
        said
        for said in heard.rows
        if said.last_seen == heard.stamp and said.kind == "valid" and agency_of(said) == agency_of(one)
    ]
    days = [day_of(said) for said in same if said.rating.grade == one.rating.grade]
    return any(on is None or day is None or day >= on for day in days)


def says_ended(rows: Sequence[Sentence]) -> bool:
    """Whether a website says in its last answer that a rating ended: the bond is then not "Unrated" (XC-42 (5))."""
    sources = {one.source for one in rows}
    return any(one.kind == "ended" for source in sources for one in last_answer(rows, source))
