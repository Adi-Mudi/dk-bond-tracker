"""One row of the list: an entry with what is worked out of it, from one moment and for one day."""

import datetime as dt
from dataclasses import dataclass, field

from backend.src.features.sync import saved
from backend.src.features.sync.liquidity import Liquidity
from backend.src.features.sync.news import News
from backend.src.features.sync.payouts import PayoutPlan, time_left
from backend.src.features.sync.saved import SavedFacts
from backend.src.features.watchlist import rules
from backend.src.features.watchlist.needed import missing
from backend.src.features.watchlist.own_values import for_payouts
from backend.src.features.watchlist.repository import Entry


@dataclass(frozen=True)
class Listed:
    """An entry with what the order, the filters and the counts of the list need of every bond."""

    entry: Entry
    status: rules.Status
    days: int | None
    time_left: tuple[int, int] | None
    fresh: bool


@dataclass(frozen=True)
class Watched:
    """An entry with all that is worked out when it is read."""

    entry: Entry
    facts: SavedFacts | None
    status: rules.Status
    days: int | None
    payouts: PayoutPlan = field(default_factory=PayoutPlan)
    liquidity: Liquidity = field(default_factory=Liquidity)
    news: News = field(default_factory=News)

    @property
    def missing(self) -> list[str]:
        entry = self.entry
        return missing(self.facts.answer if self.facts else None, entry.own, entry.values["offered_yield_percent"])


def listed_of(one: Entry, told: News, today: dt.date, in_danger: bool) -> Listed:
    ending = one.maturity_on
    days = rules.days_to(ending, today)
    left = time_left(ending, today) if ending and ending >= today else None
    return Listed(one, rules.status_of(days, in_danger=in_danger), days, left, told.fresh)


def worked_out(one: Listed, facts: SavedFacts, traded: Liquidity, told: News, today: dt.date) -> Watched:
    plan = saved.payouts(facts.answer, for_payouts(one.entry.own), today)
    return Watched(one.entry, facts, one.status, one.days, plan, traded, told)


def best_yield(one: Entry) -> tuple[bool, int, str, str]:
    """The best expected yield first, without a yield last, then the name of the broker."""
    offered = one.values["offered_yield_percent"]
    return offered is None, -(offered or 0), (one.values["broker_name"] or "").casefold(), one.row
