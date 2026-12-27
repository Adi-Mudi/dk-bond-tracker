"""The alerts about lowered ratings: one for each lowering that counts, closed when a later rating ends it (FEAT-006)."""

import datetime as dt
from collections.abc import Sequence
from typing import TYPE_CHECKING

from backend.src.features.sync import repository
from backend.src.features.sync.agency_names import one_name
from backend.src.features.sync.grades import letters
from backend.src.features.sync.rating_facts import Lowered, RatingStory, Signal

if TYPE_CHECKING:
    from sqlite3 import Connection

SAME = dt.timedelta(days=30)  # two websites can name different days for one lowering


def renew(conn: "Connection", bond: str, story: RatingStory, now_ms: int) -> None:
    """Runs in the transaction that stored the ratings or the entry; a bond only looked up, or sold, has no alert."""
    if not repository.is_in_use(conn, bond):
        return
    new = [one for one in story.signals if one.word == "lowered" and one.to]
    for known in repository.open_lowerings(conn, bond):
        again = next((one for one in new if is_same(known, one)), None)
        if again is None:
            repository.change_lowering(conn, known.row, "ended_at", now_ms)
        else:
            new.remove(again)
            if again.on and not known.on:
                repository.change_lowering(conn, known.row, "changed_on", again.on)
    unread = read_later(conn, bond) if new else set()
    for one in new:
        if (one.agency, one.name, one.to, one.on) in unread:
            continue
        repository.add_lowering(conn, bond, one, now_ms)


def read_later(conn: "Connection", bond: str) -> set[tuple[str, str | None, str | None, dt.date | None]]:
    """Ratings that were stored before the Save without a grade, and that a newer reader understands: old facts."""
    saved = repository.first_saved_at(conn, bond)
    rows = [one for one in repository.read_ratings(conn, bond) if one.source and one.rating.grade is None]
    early = [one.rating for one in rows if saved is not None and one.first_seen <= saved]
    return {(one.agency, one_name(one.name), letters(one.text), one.rated_on) for one in early}


def is_same(known: Lowered, one: Signal) -> bool:
    if (known.agency, one_name(known.name), known.to) != (one.agency, one.name, one.to):
        return False
    return known.on is None or one.on is None or abs(known.on - one.on) <= SAME


def lowered(story: RatingStory) -> Sequence[Signal]:
    """What makes a bond Danger: an agency lowered its rating, or rates the bond lower than at first (DBC-29)."""
    return [one for one in story.signals if one.word in ("lowered", "belowFirst")]
