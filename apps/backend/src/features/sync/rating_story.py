"""What the form says about the ratings of a bond: each agency's rating, its last change, its past and its watch.

Worked out at every read from the stored sentences, never stored (FEAT-240 §11, FE-D-28 to FE-D-30)."""

import datetime as dt
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from backend.src.features.sync import evidence
from backend.src.features.sync.evidence import UNNAMED, Agency, Sentence
from backend.src.features.sync.grades import weakness
from backend.src.features.sync.moves import (
    DOWN,
    Lowering,
    Moves,
    Raise,
    Said,
    doubtful,
    ends,
    india_day,
    lowest_of,
    read_moves,
)
from backend.src.features.sync.rating_facts import (
    AgencyRating,
    Change,
    First,
    History,
    Latest,
    RatingStory,
    Signal,
    Step,
    Word,
)
from backend.src.shared import logging as log

MOST_AGENCIES = 20
MOST_CHANGES = 100
NEAR_THE_START = dt.timedelta(days=90)
NEGATIVE = re.compile(r"(?<!non-)(?<!non )(?<!no )\bnegative\b", re.IGNORECASE)


@dataclass(frozen=True)
class OneAgency:
    who: Agency
    rows: tuple[Sentence, ...]
    valid: tuple[Sentence, ...]
    start_on: dt.date | None

    @property
    def named(self) -> tuple[str, str | None]:
        return self.who[0] or UNNAMED, self.who[1] if len(self.who) == 2 else None


Named = list[tuple[OneAgency, Sentence]]


@dataclass(frozen=True)
class Fall:
    """`low` is the last step down, or None when the rating only stands below the first one."""

    word: Word
    low: Lowering | None = None


def tell(rows: Sequence[Sentence], start_on: dt.date | None, today: dt.date) -> RatingStory:
    if not has_grade(rows):
        return RatingStory()
    named, listed, past = agencies_of(rows, start_on, today)
    valid = list(dict.fromkeys(one for one, _ in listed))
    told = [(one, read_moves(one.rows)) for one in past]
    found = [signal for one, moves in told if (signal := signal_of(one, moves))]
    new = {weakness(row.rating.grade) for _, row in named if evidence.is_new(row, today)}
    return RatingStory(
        tuple(as_rating(one, row) for one, row in listed) if len(listed) > 1 else (),
        len(new) > 1,
        tuple(sorted(found, key=order_of_signals)),
        tuple(
            History(*one.named, changes, latest_of(one, today))
            for one, moves in told
            if (changes := changes_of(one, moves))
        ),
        tuple(one.named for one in valid if is_watched(one)),
    )


def in_danger(rows: Sequence[Sentence], today: dt.date) -> bool:
    """Whether the story of these ratings has a fall, without writing the story: the list asks it for every bond."""
    return any(map(may_have_fallen, rows_by_agency(rows).values())) and worked_out_danger(rows, today)


def may_have_fallen(rows: Sequence[Sentence]) -> bool:
    """No fall without two different grades of one agency or its word "downgrade"; everything else is worked out."""
    graded = [one.rating for one in rows if one.kind != "ended" and one.rating.grade]
    return len({weakness(one.grade) for one in graded}) > 1 or any(DOWN.search(one.action or "") for one in graded)


def worked_out_danger(rows: Sequence[Sentence], today: dt.date) -> bool:
    """The whole calculation.

    Up to 20 sentences never name more than 20 agencies, so each agency counts and none has to be chosen."""
    if not has_grade(rows):
        return False
    if len(rows) > MOST_AGENCIES:
        every: Iterable[Sequence[Sentence]] = [one.rows for one in agencies_of(rows, None, today)[2]]
    else:
        every = rows_by_agency(rows).values()
    return any(fall_of(own, read_moves(own)) for own in every)


def has_grade(rows: Sequence[Sentence]) -> bool:
    return any(one.rating.grade for one in rows if one.kind != "ended")


def agencies_of(
    rows: Sequence[Sentence], start_on: dt.date | None, today: dt.date
) -> tuple[Named, Named, list[OneAgency]]:
    """Every rating by its agency, those that the form lists, and the at most 20 agencies whose past is told."""
    agencies = by_agency(rows, start_on)
    named = [(one, row) for one in agencies if one.valid for row in evidence.of_agency(one.who, one.valid, today)]
    listed = at_most(sorted(named, key=lambda pair: place(pair[1])), evidence.shown(rows, today))
    valid = dict.fromkeys(one for one, _ in listed)
    others = [one for one in agencies if not one.valid]
    past = [*valid, *sorted(others, key=lambda one: min(map(place, one.rows)))][:MOST_AGENCIES]
    return named, listed, past


def by_agency(rows: Sequence[Sentence], start_on: dt.date | None) -> list[OneAgency]:
    rated = [one for one in rows if one.kind == "valid" and one.rating.grade]
    return [
        OneAgency(who, tuple(own), tuple(evidence.present(who, rows, rated)), start_on)
        for who, own in rows_by_agency(rows).items()
    ]


def rows_by_agency(rows: Sequence[Sentence]) -> dict[Agency, list[Sentence]]:
    """An old app's rating without an agency goes as soon as a website names one."""
    from_web = any(one.source for one in rows if one.kind == "valid" and one.rating.grade)
    found: dict[Agency, list[Sentence]] = {}
    for one in rows:
        who = evidence.agency_of(one)
        if one.source or who[0] != UNNAMED or not from_web:
            found.setdefault(who, []).append(one)
    return found


def at_most(listed: Named, shown: Sequence[Sentence]) -> Named:
    """Of more than 20 ratings the strongest are left out, never the one of the form."""
    others = [row for _, row in listed if row not in shown[:1]]
    strongest = sorted(others, key=lambda row: weakness(row.rating.grade))[: max(0, len(listed) - MOST_AGENCIES)]
    return [pair for pair in listed if pair[1] not in strongest]


def place(one: Sentence) -> tuple[bool, int, int, int, str, str, str]:
    """The newest day first, on one day the lowest rating, then the name; without a day last."""
    on, (grade, step) = evidence.day_of(one), weakness(one.rating.grade)
    names = one.rating.agency, one.rating.name or "", one.source or ""
    return on is None, -(on.toordinal() if on else 0), -grade, -step, *names


def as_rating(one: OneAgency, latest: Sentence) -> AgencyRating:
    said_on = evidence.said_on(latest) if latest.source else None
    return AgencyRating(*one.named, latest.rating.grade or "", evidence.day_of(latest), latest.source, said_on)


def latest_of(one: OneAgency, today: dt.date) -> Latest | None:
    """The newest day of its valid ratings; None when it has none or no website named a day."""
    rows = evidence.of_agency(one.who, one.valid, today) if one.valid else []
    dated = [(on, row.rating.grade) for row in rows if row.rating.grade and (on := evidence.day_of(row))]
    if not dated:
        return None
    on, grade = max(dated, key=lambda pair: pair[0])
    return Latest(grade, on)


def is_watched(one: OneAgency) -> bool:
    """A watch with the word "negative" beside a valid rating of the newest day."""
    days = [evidence.day_of(row) or dt.date.min for row in one.valid]
    newest = [row for row, on in zip(one.valid, days, strict=True) if on == max(days)]
    return any(NEGATIVE.search(row.rating.watch or "") for row in newest)


def order_of_signals(one: Signal) -> tuple[bool, int, int, int, str, str]:
    grade, step = weakness(one.to)
    return one.on is None, -(one.on.toordinal() if one.on else 0), -grade, -step, one.agency, one.name or ""


def fall_of(rows: Sequence[Sentence], moves: Moves) -> Fall | None:
    """The one decision for Danger (DBC-29): question (2), the last change went down; then question (1), below the first one."""
    if not moves.said:
        return None
    low = max(moves.lowered, key=newest_low, default=None)
    if low and not any(ends(up, low, moves.web) for up in moves.raised):
        return Fall("lowered", low)
    return Fall("belowFirst") if rating_of_today(rows, moves).grade > first_of(moves).grade else None


def signal_of(one: OneAgency, moves: Moves) -> Signal | None:
    """A fall first, then a sure raise."""
    fall = fall_of(one.rows, moves)
    if fall and fall.low:
        return signal(one, moves, fall.word, fall.low)
    up = max(
        (up for up in moves.raised if up.step and not (up.site and doubtful(up, moves.web))),
        key=lambda up: (up.day, -up.to.grade[0], -up.to.grade[1]),
        default=None,
    )
    if fall:
        return signal(one, moves, fall.word, up)
    if up and one.valid and is_sure(up, moves):
        return signal(one, moves, "raised", up)
    return None


def signal(one: OneAgency, moves: Moves, word: Word, step: Lowering | Raise | None) -> Signal:
    if step is None:
        return Signal(*one.named, word, first=as_first(one, first_of(moves)))
    before = step.before.text if step.before else None
    first: Said | None = first_of(moves)
    if first and is_same(first, step):
        first = step.before
    return Signal(*one.named, word, before, step.to.text, step.to.on, as_first(one, first) if first else None)


def is_same(first: Said, step: Lowering | Raise) -> bool:
    return (first.day, first.grade) == (step.day, step.to.grade)


def newest_low(one: Lowering) -> tuple[dt.date, tuple[int, int], bool, bool, int, int]:
    grade, step = one.before.grade if one.before else (0, 0)
    return one.day, one.to.grade, one.before is not None, one.own_line, -grade, -step


def rating_of_today(rows: Sequence[Sentence], moves: Moves) -> Said:
    last: dict[str, int] = {}
    for row in rows:
        last[row.source or ""] = max(last.get(row.source or "", 0), row.last_seen)
    valid = [said for said in moves.said if said.kind == "valid"]
    now = [said for said in valid if said.site and said.last == last[said.site]] or valid or moves.said
    newest = max(said.day for said in now)
    return lowest_of(said for said in now if said.day == newest)


def first_of(moves: Moves) -> Said:
    oldest = min(one.day for one in moves.said)
    return lowest_of(one for one in moves.said if one.day == oldest)


def as_first(one: OneAgency, first: Said) -> First:
    near = first.on is not None and one.start_on is not None and first.on <= one.start_on + NEAR_THE_START
    return First(first.text, first.on, near)


def is_sure(up: Raise, moves: Moves) -> bool:
    """G1: one website alone said both grades, and nobody had this grade or a better one between the two."""
    if up.site is None and not up.one_site:
        return False
    if up.site and up.before:
        start = up.before.day
    else:
        start = max((point.day for point in moves.line if point.day < up.day), default=up.day)
    return not any(one.grade <= up.to.grade and stood_between(one, start, up) for one in moves.web)


def stood_between(one: Said, start: dt.date, up: Raise) -> bool:
    if one.on:
        return start <= one.on < up.day
    before = one.first < up.seen if up.site else india_day(one.first) < up.day
    return india_day(one.last) >= start and before


@dataclass(frozen=True)
class Event:
    day: dt.date
    order: int
    step: Step
    said: Said | None = None
    on: dt.date | None = None
    without_day: bool = False


def changes_of(one: OneAgency, moves: Moves) -> tuple[Change, ...]:
    """Every known change, the newest first, without a day last; of more than 100 the first and the newest 99."""
    told: list[Event] = []
    for event in sorted(events_of(one, moves), key=lambda event: (event.day, event.order)):
        if new := next_step(event, told):
            told.append(new)
    changes = [
        Change(event.said.text if event.said else None, event.said.on if event.said else event.on, event.step)
        for event in told
    ]
    rows = sorted(reversed(range(len(changes))), key=lambda n: newest_first(changes[n].on))
    if len(rows) > MOST_CHANGES:
        log.event("data_rejected", source="ratings", field="ratingHistory", rule="at most 100 changes")
        rows = [n for n in rows if n][: MOST_CHANGES - 1] + [0]
    return tuple(changes[n] for n in rows)


def newest_first(on: dt.date | None) -> tuple[bool, int]:
    return on is None, -(on.toordinal() if on else 0)


def events_of(one: OneAgency, moves: Moves) -> list[Event]:
    lows = [low for low in moves.lowered if not (low.dated and low.own_line)]
    found = [Event(low.day, 1, "lowered", low.to) for low in lows]
    newest = max(moves.lowered, key=newest_low, default=None)
    if newest and not any(low.to.grade == newest.to.grade for low in lows):
        found.append(Event(newest.day, 1, "lowered", newest.to))
    found += [
        Event(up.day, 1, "raised", up.to, without_day=up.site is not None)
        for up in moves.raised
        if up.step and not (up.site and doubtful(up, moves.web))
    ]
    if moves.said:
        first = first_of(moves)
        step: Step = "firstRating" if as_first(one, first).near_the_start else "firstKnown"
        if not any((event.day, event.said and event.said.grade) == (first.day, first.grade) for event in found):
            found.append(Event(first.day, 0, step, first))
    found += [Event(point.day, 2, "ratedAgain", point.low) for point in moves.line]
    found += [Event(said.day, 2, "ratedAgain", said) for said in moves.web if said.kind == "valid" and not said.on]
    over = [row for row in one.rows if row.kind == "ended"]
    found += [Event(on, 3, "withdrawn", on=on) for row in over if (on := evidence.day_of(row))]
    if over and not one.valid:
        found.append(Event(dt.date.max, 3, "withdrawn"))
    return found


def next_step(event: Event, told: Sequence[Event]) -> Event | None:
    """The event as it stands in the history, or None when it says nothing new."""
    over = bool(told) and told[-1].step == "withdrawn"
    if event.step == "withdrawn":
        return None if over else event
    before = next((one.said for one in reversed(told) if one.said), None)
    if event.said is None or before is None:
        return event if event.step != "ratedAgain" else None
    if event.step == "ratedAgain":
        return after_the_end(event, before) if over else None
    if event.step == "raised" and event.without_day and before.grade <= event.said.grade:
        return None
    twice = (told[-1].day, told[-1].step) == (event.day, event.step) and before.grade == event.said.grade
    return None if twice else event


def after_the_end(event: Event, before: Said) -> Event:
    said = event.said or before
    word: Step = "lowered" if said.grade > before.grade else "raised" if said.grade < before.grade else "ratedAgain"
    return Event(event.day, event.order, word, said)
