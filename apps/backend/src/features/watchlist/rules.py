"""The rules of the Watchlist: the risk of a bond, its status, and the one bond of a company (DBC-01, DBC-29, FE-D-34)."""

import datetime as dt
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Literal

from backend.src.features.sync.grades import weakness
from backend.src.features.sync.payouts import SOON_DAYS
from backend.src.features.sync.rules import BondFacts
from backend.src.features.watchlist.own_values import Own, OwnRating

Level = Literal["none", "raised", "high"]
Status = Literal["Danger", "Maturing", "On-going", "Matured"]
LEVELS: tuple[Level, ...] = ("none", "raised", "high")
WAIT_S = {"none": 0, "raised": 15, "high": 30}
LAST_SAFE = weakness("A-")
LAST_RAISED = weakness("BBB-")
STATUSES: tuple[Status, ...] = ("Danger", "Maturing", "On-going", "Matured")


@dataclass(frozen=True)
class Risk:
    level: Level
    grade: str | None = None
    agency: str | None = None
    name: str | None = None
    unrated: bool = False
    no_end_date: bool = False


def level_of(grade: str) -> Level:
    """A rating by its letters: the endings (CE) and (SO) do not count."""
    step = weakness(grade)
    return "none" if step <= LAST_SAFE else "raised" if step <= LAST_RAISED else "high"


def risk_of(website: BondFacts | None, own: OwnRating | None, no_end_date: bool = False) -> Risk:
    """The worse of the website's rating and the own one; a bond without an end date is always a high risk (FE-D-44).

    One rule for every bond, whoever issues it."""
    found = [website_risk(website)]
    if own:
        found.append(Risk("high", unrated=True) if own.grade is None else rated(own.grade, own.agency))
    worst = max(found, key=lambda one: (LEVELS.index(one.level), weakness(one.grade)))
    return replace(worst, level="high", no_end_date=True) if no_end_date else worst


def website_risk(website: BondFacts | None) -> Risk:
    if website and website.rating and website.rating.grade:
        return rated(website.rating.grade, website.rating.agency, website.rating.name)
    return Risk("high", unrated=bool(website and website.unrated))


def is_confirmed(risk: Risk, confirmed: str | None) -> bool:
    """A risk that got worse since the owner confirmed it needs a new confirmation."""
    order: dict[str, int] = {level: n for n, level in enumerate(LEVELS)}
    return order[risk.level] <= order.get(confirmed or "none", 0)


def rated(grade: str, agency: str | None, name: str | None = None) -> Risk:
    return Risk(level_of(grade), grade, agency, name)


def status_of(days: int | None, *, in_danger: bool) -> Status:
    """A bond that ended says so, whatever its rating did before."""
    if days is not None and days < 0:
        return "Matured"
    if in_danger:
        return "Danger"
    return "Maturing" if days is not None and days <= SOON_DAYS else "On-going"


def days_to(ending: dt.date | None, today: dt.date) -> int | None:
    return None if ending is None else (ending - today).days


@dataclass(frozen=True)
class Active:
    """One entry that is watched, or bought and not finished."""

    entry: str
    isin: str
    company: str
    name: str
    shown_name: str | None
    broker: str | None
    broker_key: str
    watching: bool
    left_out: frozenset[str] = frozenset()

    def is_of_company(self, other: "Active") -> bool:
        """By the code of the ISIN, or by a name: the stored one, or one that rule B1 left out."""
        names = ({self.name} | self.left_out) & ({other.name} | other.left_out)
        return self.company == other.company or bool(names - {""})


def in_the_way(new: Active, active: Iterable[Active]) -> tuple[str, Active] | None:
    """The first refusal of the company rule, in the order of the contract, with the entry it is about."""
    of_company = [one for one in active if one.entry != new.entry and one.is_of_company(new)]
    same = [one for one in of_company if one.isin == new.isin and one.watching and one.broker_key == new.broker_key]
    other = [one for one in of_company if one.isin != new.isin and one.watching]
    bought = [one for one in of_company if not one.watching]
    for reason, found in (("alreadyWatched", same), ("companyWatched", other), ("companyBought", bought)):
        if found:
            return reason, found[0]
    return None


@dataclass(frozen=True)
class Entry:
    """One entry of a bond at one broker; `facts` are the values that count, `own` those the owner typed."""

    row: str
    bond: str
    isin: str
    company_key: str
    watching: bool
    version: int
    saved_at: int
    updated_at: int
    values: Mapping[str, Any]
    own: Own

    @property
    def maturity_on(self) -> dt.date | None:
        found = self.values["maturity_on"]
        return dt.date.fromisoformat(found) if found else None
