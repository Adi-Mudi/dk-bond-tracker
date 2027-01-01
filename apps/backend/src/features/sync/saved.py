"""The stored facts of a bond without asking a website: the door for the Watchlist (FEAT-021, FEAT-026, FEAT-034)."""

import datetime as dt
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from backend.src.features.sync import lowerings, rating_story, repository, storing
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.joining import Moments, Stored, join
from backend.src.features.sync.payouts import PayoutPlan, plan_of
from backend.src.features.sync.rules import BondFacts, NextInterest, SourceFacts, next_interest
from backend.src.shared.india import INDIA

if TYPE_CHECKING:
    from backend.src.shared.db import Connection


@dataclass(frozen=True)
class SavedFacts:
    """`answer` is what a Fetch would show; `fetched_at` is empty when no website was ever asked with success."""

    answer: BondFacts
    fetched_at: dt.datetime | None
    moments: Moments


def today() -> dt.date:
    return storing.now().astimezone(INDIA).date()


def read(conn: "Connection", isin: str) -> SavedFacts | None:
    return read_all(conn, [isin]).get(isin)


def read_all(conn: "Connection", isins: Iterable[str]) -> dict[str, SavedFacts]:
    """By ISIN; a bond that is not stored is left out."""
    return {isin: worked_out(*one) for isin, one in rows_of(conn, isins).items()}


def rows_of(conn: "Connection", isins: Iterable[str]) -> dict[str, tuple[Stored, Moments]]:
    """The stored rows by ISIN, before anything is worked out from them."""
    return repository.read_bonds(conn, isins)


def worked_out(stored: Stored, moments: Moments) -> SavedFacts:
    return with_moments(answer_of(stored, today()), moments)


def answer_of(stored: Stored, day: dt.date, *, for_list: bool = False) -> BondFacts:
    """From the rows and the day alone, so it can be kept. No website answers here, so the moment does not count.

    With `for_list` the story of the ratings is left out where the list does not need it."""
    return replace(join(stored, (), day, now_ms=0, for_list=for_list).answer, older=())


def answer_for_list(stored: Stored, day: dt.date) -> BondFacts:
    return answer_of(stored, day, for_list=True)


def with_moments(answer: BondFacts, moments: Moments) -> SavedFacts:
    at = dt.datetime.fromtimestamp(moments.fetched_at / 1000, dt.UTC) if moments.fetched_at else None
    return SavedFacts(answer, at, moments)


def in_danger(ratings: Sequence[Sentence], day: dt.date) -> bool:
    """Whether a rating of the bond was lowered, from its stored sentences alone (DBC-29)."""
    return rating_story.in_danger(ratings, day)


def next_interest_with(answer: BondFacts, own: Mapping[str, Any], day: dt.date) -> NextInterest | None:
    """The next interest date of a saved bond: from the values that count, so the own ones come first."""
    return next_interest(replace(answer.facts, **own), (), day) if own else answer.next_interest


def payouts(answer: BondFacts | None, own: Mapping[str, Any], day: dt.date | None = None) -> PayoutPlan:
    """Months left and interest payments from the values that count, so the own ones come first."""
    day = day or today()
    if answer:
        return plan_of(replace(answer.facts, **own), next_interest_with(answer, own, day), day)
    typed = SourceFacts("typed", **own)
    return plan_of(typed, next_interest(typed, (), day), day)


def names_left_out(conn: "Connection", company: str) -> list[str]:
    return repository.names_left_out(conn, company)


def make_bond(conn: "Connection", isin: str) -> str:
    return storing.bond_with_only_its_isin(conn, isin)


def warn(conn: "Connection", bond: str, saved: SavedFacts | None) -> None:
    """The alerts of a bond that is now on the Watchlist: a lowering found before the Save counts too."""
    if saved:
        lowerings.renew(conn, bond, saved.answer.story, storing.in_ms(storing.now()))


def forget(conn: "Connection", bond: str) -> None:
    """After its last entry: the bond with its facts, ratings, history and alerts (DBC-32)."""
    repository.drop_bond(conn, bond)
