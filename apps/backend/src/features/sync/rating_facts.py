"""What the form gets about the ratings of a bond (FEAT-240 §11, change 8 of the contract)."""

import datetime as dt
from dataclasses import dataclass
from typing import Literal

Word = Literal["lowered", "belowFirst", "raised"]
Step = Literal["lowered", "raised", "firstRating", "firstKnown", "withdrawn", "ratedAgain"]


@dataclass(frozen=True)
class AgencyRating:
    agency: str
    name: str | None
    rating: str
    rated_on: dt.date | None
    source: str | None = None
    said_on: dt.date | None = None


@dataclass(frozen=True)
class First:
    rating: str
    on: dt.date | None
    near_the_start: bool


@dataclass(frozen=True)
class Signal:
    agency: str
    name: str | None
    word: Word
    before: str | None = None
    to: str | None = None
    on: dt.date | None = None
    first: First | None = None


@dataclass(frozen=True)
class Change:
    rating: str | None
    on: dt.date | None
    step: Step


@dataclass(frozen=True)
class Latest:
    """The rating an agency gives today and the day it last said it (FE-D-47)."""

    rating: str
    on: dt.date


@dataclass(frozen=True)
class History:
    agency: str
    name: str | None
    changes: tuple[Change, ...]
    latest: Latest | None = None


@dataclass(frozen=True)
class RatingStory:
    ratings: tuple[AgencyRating, ...] = ()
    differ: bool = False
    signals: tuple[Signal, ...] = ()
    history: tuple[History, ...] = ()
    watches: tuple[tuple[str, str | None], ...] = ()


@dataclass(frozen=True)
class Lowered:
    """An alert that stands: the row in the database and what it says."""

    row: str
    agency: str
    name: str | None
    to: str
    on: dt.date | None
