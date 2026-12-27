"""The rules of the Watchlist: the risk of a bond, its status, and the one bond of a company (DBC-01, DBC-29, FE-D-34)."""

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from backend.src.features.sync.grades import weakness
from backend.src.features.sync.lowerings import lowered
from backend.src.features.sync.payouts import SOON_DAYS
from backend.src.features.sync.rules import BondFacts
from backend.src.features.watchlist.own_values import OwnRating

Level = Literal["none", "raised", "high"]
Status = Literal["Danger", "Maturing", "On-going", "Matured"]
LEVELS: tuple[Level, ...] = ("none", "raised", "high")
WAIT_S = {"none": 0, "raised": 15, "high": 30}
LAST_SAFE = weakness("A-")
LAST_RAISED = weakness("BBB-")
STATUSES: tuple[Status, ...] = ("Danger", "Maturing", "On-going", "Matured")
CUT = str.maketrans(dict.fromkeys(".,-&()/'", " "))
LEGAL = (" LIMITED ", " LTD ", " PRIVATE ", " PVT ")
SMALL = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")


@dataclass(frozen=True)
class Risk:
    level: Level
    grade: str | None = None
    agency: str | None = None
    name: str | None = None
    unrated: bool = False


def level_of(grade: str) -> Level:
    """A rating by its letters: the endings (CE) and (SO) do not count."""
    step = weakness(grade)
    return "none" if step <= LAST_SAFE else "raised" if step <= LAST_RAISED else "high"


def risk_of(website: BondFacts | None, own: OwnRating | None) -> Risk:
    """The worse of the website's rating and the own one. One rule for every bond, whoever issues it."""
    found = [website_risk(website)]
    if own:
        found.append(Risk("high", unrated=True) if own.grade is None else rated(own.grade, own.agency))
    return max(found, key=lambda one: (LEVELS.index(one.level), weakness(one.grade)))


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


def status_of(website: BondFacts | None, days: int | None) -> Status:
    """A bond that ended says so, whatever its rating did before."""
    if days is not None and days < 0:
        return "Matured"
    if website and lowered(website.story):
        return "Danger"
    return "Maturing" if days is not None and days <= SOON_DAYS else "On-going"


def days_to(ending: dt.date | None, today: dt.date) -> int | None:
    return None if ending is None else (ending - today).days


def name_key(name: str | None) -> str:
    """The name as issuer_company.normalised_name writes it, for an own name of a company no website named (DBC-03)."""
    words = f" {(name or '').translate(SMALL).translate(CUT)} "
    for word in LEGAL:
        words = words.replace(word, " ")
    return words.replace(" ", "")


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
