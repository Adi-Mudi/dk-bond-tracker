"""The changes of one agency's rating, read from every sentence of every website (FEAT-240 §11, rules R1 to R6)."""

import datetime as dt
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cached_property

from backend.src.features.sync.evidence import Sentence, day_of
from backend.src.features.sync.grades import ending_order, weakness
from backend.src.shared.india import INDIA

DOWN = re.compile(r"\bdowngrad(?:e|ed|es)\b", re.IGNORECASE)
Grade = tuple[int, int]


@dataclass(frozen=True)
class Said:
    """A sentence with a grade, and the two days that count: the one it names, and that one or the day it was first seen."""

    site: str
    kind: str
    text: str
    on: dt.date | None
    first: int
    last: int
    word_down: bool

    @cached_property
    def grade(self) -> Grade:
        return weakness(self.text)

    @cached_property
    def day(self) -> dt.date:
        return self.on or india_day(self.first)

    @cached_property
    def last_day(self) -> dt.date:
        return india_day(self.last)


@dataclass(frozen=True)
class Point:
    """The rating of a line on one day: the lowest one of that day. The old app has no day and stands first."""

    day: dt.date
    said: tuple[Said, ...]

    @cached_property
    def low(self) -> Said:
        return lowest_of(self.said)


@dataclass(frozen=True)
class Lowering:
    to: Said
    before: Said | None
    day: dt.date
    sites: frozenset[str]
    seen: int
    dated: bool
    own_line: bool
    word: bool


@dataclass(frozen=True)
class Raise:
    """`site` is the website that raised without a day, or None on the common line; `step` tells a raise from a mere later day."""

    to: Said
    before: Said | None
    day: dt.date
    site: str | None = None
    seen: int = 0
    step: bool = True
    one_site: bool = False


@dataclass(frozen=True)
class Moves:
    said: tuple[Said, ...]
    web: tuple[Said, ...]
    line: tuple[Point, ...]
    lowered: tuple[Lowering, ...]
    raised: tuple[Raise, ...]


def india_day(moment: int) -> dt.date:
    return dt.datetime.fromtimestamp(moment / 1000, INDIA).date()


def graded(rows: Iterable[Sentence]) -> tuple[Said, ...]:
    return tuple(
        Said(
            one.source or "",
            one.kind,
            one.rating.grade,
            day_of(one),
            one.first_seen,
            one.last_seen,
            DOWN.search(one.rating.action or "") is not None,
        )
        for one in rows
        if one.kind != "ended" and one.rating.grade
    )


def lowest_of(said: Iterable[Said]) -> Said:
    """The weakest grade; of equal ones the spelling with an ending, and always the same one of the rest."""
    return min(
        said, key=lambda one: ((-one.grade[0], -one.grade[1]), ending_order(one.text), one.site, one.kind, one.first)
    )


def points(said: Iterable[Said]) -> list[Point]:
    by_day: dict[dt.date, list[Said]] = {}
    for one in said:
        if one.on:
            by_day.setdefault(one.on, []).append(one)
    return [Point(on, tuple(by_day[on])) for on in sorted(by_day)]


def read_moves(rows: Sequence[Sentence]) -> Moves:
    said = graded(rows)
    web = tuple(one for one in said if one.site)
    old = next((one for one in said if not one.site), None)
    lows, ups = common_line(web, old)
    for site in sorted({one.site for one in web}):
        lows += own_line(web, old, site)
        more_lows, more_ups = without_days(web, old, site)
        lows += more_lows
        ups += more_ups
    return Moves(said, web, tuple(points(web)), without_repeats(lows, ups, web), tuple(ups))


def common_line(web: Sequence[Said], old: Said | None) -> tuple[list[Lowering], list[Raise]]:
    lows, ups = [], []
    last, before = dt.date.min, old
    here: set[tuple[str, dt.date, Grade]] = {(one.site, one.on, one.grade) for one in web if one.on}
    sites = {one.site for one in web}
    for point in points(web):
        now = point.low
        start = between(web, last, before, point)
        lows += lowerings(point, start, own=False)
        if before and start is before and now.grade < before.grade:
            ends_of_step = (last, before.grade), (point.day, now.grade)
            alone = any(all((site, *end) in here for end in ends_of_step) for site in sites)
            ups.append(Raise(now, before, point.day, one_site=alone))
        ups.append(Raise(now, None, point.day, step=False))
        last, before = point.day, now
    return lows, ups


def between(web: Sequence[Said], last: dt.date, before: Said | None, point: Point) -> Said | None:
    """R5: a better grade that a website named without a day, after the day before and only before this one."""
    better = [
        one for one in web if one.on is None and one.kind == "valid" and last < one.day and one.last_day < point.day
    ]
    if better and (before is None or point.low.grade <= before.grade) and lowest_of(better).grade < point.low.grade:
        return lowest_of(better)
    return before


def own_line(web: Sequence[Said], old: Said | None, site: str) -> list[Lowering]:
    lows, before = [], old
    for point in points(one for one in web if one.site == site):
        lows += lowerings(point, before, own=True)
        before = point.low
    return lows


def lowerings(point: Point, before: Said | None, *, own: bool) -> list[Lowering]:
    """The step down of this day, and the word "Downgrade" for the grade of the sentence that carries it."""
    now = point.low
    same = [one for one in point.said if one.grade == now.grade]
    word = any(one.word_down for one in same)
    found = []
    if word or (before and now.grade > before.grade):
        sites, seen = frozenset(one.site for one in same), max(one.first for one in same)
        found.append(Lowering(now, better(before, now), point.day, sites, seen, dated=True, own_line=own, word=word))
    for one in point.said:
        if one.word_down and one.grade != now.grade:
            sites = frozenset({one.site})
            found.append(
                Lowering(one, better(before, one), point.day, sites, one.first, dated=True, own_line=own, word=True)
            )
    return found


def better(before: Said | None, now: Said) -> Said | None:
    return before if before and before.grade < now.grade else None


def without_days(web: Sequence[Said], old: Said | None, site: str) -> tuple[list[Lowering], list[Raise]]:
    """R3 and R4: what one website says, answer by answer, where at least one of two sentences has no day."""
    own = [one for one in web if one.site == site]
    valid = [one for one in own if one.kind == "valid"]
    lows: list[Lowering] = []
    ups: list[Raise] = []
    sites = frozenset({site})
    before: Said | None = None
    for now in answer_by_answer(valid, sites, lows):
        if now.on is None:
            before = own_earlier(own, before, now) or before
        known = before or (old or last_of_others(web, now) if now.on is None else None)
        if now.on is None or (before and before.on is None):
            word = now.word_down and now.on is None
            if word or (known and now.grade > known.grade):
                low = Lowering(
                    now, better(known, now), now.day, sites, now.first, dated=False, own_line=True, word=word
                )
                lows.append(low)
            elif before and now.grade < before.grade:
                ups.append(Raise(now, before, now.day, site, now.first))
        before = now
    return lows, ups


def answer_by_answer(valid: Sequence[Said], sites: frozenset[str], lows: list[Lowering]) -> list[Said]:
    """One answer counts once, with its lowest grade; its other sentences count only with the word "Downgrade"."""
    found: list[Said] = []
    for moment in sorted({one.first for one in valid}):
        answer = [one for one in valid if one.first <= moment <= one.last]
        low = max(answer, key=lambda one: (one.grade, one.on or dt.date.min, one.text))
        lows += [
            Lowering(one, None, one.day, sites, one.first, dated=False, own_line=True, word=True)
            for one in answer
            if one.word_down and one.on is None and one.first == moment and one is not low
        ]
        if not found or low is not found[-1]:
            found.append(low)
    return found


def own_earlier(own: Sequence[Said], before: Said | None, now: Said) -> Said | None:
    """The website's own list of earlier ratings, when it is newer than its sentence before and was seen by then."""
    listed = [
        (one.on, one.grade, one)
        for one in own
        if one.kind == "earlier" and one.on and one.first <= now.first and (before is None or one.on > before.day)
    ]
    return max(listed, key=lambda one: one[:2])[2] if listed else None


def last_of_others(web: Sequence[Said], now: Said) -> Said | None:
    """R4: the lowest of what the other websites had last said in earlier Fetches."""
    found: list[Said] = []
    for site in sorted({one.site for one in web} - {now.site}):
        seen = [one for one in web if one.site == site and one.first < now.first]
        valid = [one for one in seen if one.kind == "valid"]
        till = max((min(one.last, now.first - 1) for one in valid), default=0)
        listed = sorted((one for one in seen if one.on), key=lambda one: (one.day, one.grade))
        found += [one for one in valid if min(one.last, now.first - 1) == till] or listed[-1:]
    return lowest_of(found) if found else None


def without_repeats(lows: Sequence[Lowering], ups: Sequence[Raise], web: Sequence[Said]) -> tuple[Lowering, ...]:
    """R6: another website that names a known lowering later, without a day, brings no new one."""
    kept: list[Lowering] = []
    for low in sorted(lows, key=lambda one: (one.day, not one.dated)):
        if low.dated or low.word:
            kept.append(low)
            continue
        better_since = max((up.day for up in ups if up.site in low.sites and up.seen < low.seen), default=None)
        if not any(repeats(low, one, better_since, ups, web) for one in kept):
            kept.append(low)
    return tuple(kept)


def repeats(
    low: Lowering, known: Lowering, better_since: dt.date | None, ups: Sequence[Raise], web: Sequence[Said]
) -> bool:
    """`better_since`: the last day on which a website of this lowering had raised without a day before it."""
    if known.to.grade != low.to.grade or known.day >= low.day or known.sites >= low.sites:
        return False
    if better_since and better_since >= known.day:
        return False
    return not any(up.day <= low.day and ends(up, known, web) for up in ups)


def ends(up: Raise, low: Lowering, web: Sequence[Said]) -> bool:
    """Whether this raise ended that lowering, E1 to E5. In doubt it did not, and the Danger stays."""
    if up.site is None:
        if up.day > low.day:
            return up.to.grade < low.to.grade or (up.step and up.one_site and low.dated and low.before is not None)
        same = (up.day, up.to.grade) == (low.day, low.to.grade)
        return up.step and same and low.own_line and low.dated and not low.word
    if up.site not in low.sites or up.seen <= low.seen or up.to.grade >= low.to.grade:
        return False
    return not doubtful(up, web)


def doubtful(up: Raise, web: Sequence[Said]) -> bool:
    """E5: another website still shows a lower grade than this raise without a day."""
    start = up.before
    return start is not None and any(
        one.site != up.site
        and one.grade > up.to.grade
        and (one.on >= start.day if one.on else one.last > start.last or one.last >= up.seen)
        for one in web
    )
