"""A saved fact stays while its website fails, and a warning until its own website takes it back (FEAT-237, task 699)."""

import datetime as dt
from collections.abc import Sequence
from typing import TYPE_CHECKING

from backend.src.features.sync.cover import COVER
from backend.src.features.sync.money_risks import RANKS, coming
from backend.src.features.sync.rules import SourceFacts, day_giver

if TYPE_CHECKING:
    from backend.src.features.sync.joining import Stored

NO_WEBSITE = ("", "oldApp", "owner")
NO_END = "noEndDate"
OWN_RULES = ("company", "credit_day", "call_days", *COVER)
Given = dict[str, SourceFacts]  # the website each fact comes from today


def source_of(stored: "Stored", name: str) -> str:
    return stored.sources.get(name) or stored.sources.get("all", "")


def ending(facts: SourceFacts, name: str) -> object:
    """A fact as its history tells it: a bond without an end date has the word for it in place of the date."""
    return NO_END if name == "maturity_on" and facts.no_end_date else getattr(facts, name)


def warns(facts: SourceFacts, name: str) -> int:
    """How much a fact warns the owner; 0 is no warning."""
    if name == "payment_rank":
        return RANKS.index(facts.payment_rank) if facts.payment_rank in RANKS else 0
    return int(
        (name == "secured" and facts.secured is False)
        or (name == "can_end_early" and bool(facts.can_end_early))
        or (name == "maturity_on" and bool(facts.no_end_date))
    )


def failed(stored: "Stored", name: str) -> bool:
    return source_of(stored, name) in stored.failed


def coming_in(stored: "Stored", given: Given, answers: Sequence[SourceFacts], day: dt.date) -> Given:
    """Of the facts the websites give today those that replace what is saved."""
    given = dict(given)
    endless = next((one for one in answers if one.no_end_date), None)
    if endless and failed(stored, "maturity_on"):
        given["maturity_on"] = endless
    stay = {name for name in given if name not in OWN_RULES and stays(stored, name, given[name], answers, day)}
    given = {name: one for name, one in given.items() if name not in stay}
    if failed(stored, COVER[0]) and any(getattr(stored.facts, name) is not None for name in COVER):
        given = {name: one for name, one in given.items() if name not in COVER}
    if "can_end_early" in stay or failed(stored, "call_days"):
        given.pop("call_days", None)
        if sooner := with_sooner_days(stored, answers, day):
            given["call_days"] = sooner
    return given


def stays(stored: "Stored", name: str, new: SourceFacts, answers: Sequence[SourceFacts], day: dt.date) -> bool:
    old, giver = stored.facts, source_of(stored, name)
    if ending(old, name) in (None, "unknown") or giver in NO_WEBSITE or warns(new, name) > warns(old, name):
        return False
    if giver in stored.failed:
        passed = name == "maturity_on" and old.maturity_on is not None and old.maturity_on < day
        return not passed or ending(new, name) == ending(old, name)
    own = [one for one in answers if one.source == giver and ending(one, name) is not None]
    return warns(new, name) < warns(old, name) and all(warns(one, name) >= warns(old, name) for one in own)


def with_sooner_days(stored: "Stored", answers: Sequence[SourceFacts], day: dt.date) -> SourceFacts | None:
    """The website with the next call day, when the saved one comes later, is empty, or was its own."""
    told = [(days[0], one) for one in answers if one.can_end_early and (days := coming(one.call_days or (), day))]
    if not told:
        return None
    first, website = min(told, key=lambda one: one[0])
    saved = coming(stored.facts.call_days or (), day)
    own = any(one.source == source_of(stored, "call_days") for _, one in told)
    return website if own or not saved or first < saved[0] else None


def day_of(stored: "Stored", cycle: str | None, answers: Sequence[SourceFacts]) -> tuple[int | None, str | None]:
    """The day of the interest and its website. The saved one counts only while its own cycle is shown; the old app
    saved days without a cycle."""
    old, giver = stored.facts, source_of(stored, "credit_day")
    ends = cycle == "atMaturity" and any(one.payout_cycle == cycle for one in answers)
    same = cycle == old.payout_cycle or (old.payout_cycle is None and giver in NO_WEBSITE)
    saved = old.credit_day if same and not ends else None
    website = day_giver(answers, cycle)
    if website and (saved is None or giver not in stored.failed):
        return website.credit_day, website.source
    return (None, None) if saved is None else (saved, giver)


def confirmed(stored: "Stored", names: set[str], answers: Sequence[SourceFacts]) -> set[str]:
    """The saved facts that a website says today, whichever it is."""
    return {name for name in names if any(ending(one, name) == ending(stored.facts, name) for one in answers)}
