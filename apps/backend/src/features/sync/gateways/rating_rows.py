"""One way for every website to hand on what it says about a rating: nothing is left out (FEAT-237 §11)."""

import datetime as dt
import re
from collections.abc import Iterable, Mapping
from typing import NamedTuple

from backend.src.features.sync.grades import letters
from backend.src.features.sync.rules import AGENCIES, Rating, agency, ended, outlook
from backend.src.shared.texts import raw_name, text

WATCH = re.compile(r"[^;,/()]*\bwatch\b[^;,/()]*", re.IGNORECASE)
CODES = {code for _, code in AGENCIES}
Row = tuple[bool, Rating]
Split = tuple[tuple[Rating, ...], tuple[Rating, ...]]


class Said(NamedTuple):
    """What a website sends about one rating. `named` is the name of the agency, or its code when it is known."""

    written: object
    named: object = None
    view: object = None
    on: dt.date | None = None
    action: object = None
    watch: object = None


def rating_row(said: Said) -> Row | None:
    """The rating and whether it has ended; None when there is neither a grade text nor an end."""
    over = ended(said.written, said.action, said.view)
    if text(said.written) is None and not over:
        return None
    view, watch = view_and_watch(said)
    who = str(said.named) if said.named in CODES else agency(said.named) or "other"
    return over, Rating(
        letters(said.written),
        who,
        view,
        said.on,
        raw_name(said.named) if who == "other" else None,
        text(said.action),
        watch,
        text(said.written),
    )


def view_and_watch(said: Said) -> tuple[str | None, str | None]:
    """The outlook and the watch. A watch in the text of the outlook or of the grade is never an outlook (FEAT-240 §11)."""
    view, watch = text(said.view), text(said.watch)
    if view and WATCH.search(view):
        view, watch = None, view if watch is None or watch == view else f"{watch}; {view}"
        return view, watch
    in_grade = WATCH.search(text(said.written) or "")
    if in_grade is None:
        return view or outlook(said.written), watch
    return view, watch or in_grade[0].strip()


def split_ended(rows: Iterable[Row | None]) -> Split:
    """The valid and the ended ratings; what an end covers is decided from all websites together (evidence.py)."""
    found = [row for row in rows if row]
    return tuple(one for over, one in found if not over), tuple(one for over, one in found if over)


def as_earlier(rows: Iterable[Row | None]) -> tuple[Rating, ...]:
    """The rows of a list of old ratings; a row without a grade text says nothing about an old grade."""
    return tuple(row[1] for row in rows if row and row[1].text)


def rating_of_rows(rows: Iterable[Mapping[str, str]], who: str, on: dt.date | None) -> Split:
    return split_ended(rating_row(Said(row["rating"], who, on=on)) for row in rows)
