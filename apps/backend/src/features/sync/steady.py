"""A saved fact stays while its website fails, and a warning until its own website takes it back (FEAT-237, task 699)."""

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING

from backend.src.features.sync.cover import COVER
from backend.src.features.sync.money_risks import RANKS, coming
from backend.src.features.sync.names import company_key
from backend.src.features.sync.rules import SourceFacts, day_giver

if TYPE_CHECKING:
    from backend.src.features.sync.joining import Stored

NO_WEBSITE = ("", "oldApp", "owner")
NO_END = "noEndDate"
CAN_WARN = {  # the websites whose readers give this fact; a test compares the list with the readers
    "secured": {"indiabondinfo", "bondcentral", "indiabonds", "cdsl", "ezbond", "goldenpi"},
    "can_end_early": {"indiabondinfo", "bondcentral", "cdsl"},
    "payment_rank": {"indiabondinfo", "bondcentral"},
}
OWN_RULES = ("credit_day", "call_days", *COVER)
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


def with_shared_name(stored: "Stored", given: Mapping[str, dt.date | None], answers: Sequence[SourceFacts]) -> "Stored":
    """All bonds of an issuer share its name. `given`: the websites that gave it, on any of them, and when. A silent one
    keeps it against another name, and stands then as its website here too. A bond with no website for it shows the last."""
    own, name = source_of(stored, "company"), company_key(stored.facts.company)
    another = any(one.company and company_key(one.company) != name for one in answers)
    silent = [code for code in given if another and code in stored.failed]
    if not name or own in silent or not (givers := silent or ([] if own else list(given))):
        return stored
    days = {name: day for name, day in stored.said_on.items() if name != "company"}
    if day := given[givers[0]]:
        days["company"] = day
    return replace(stored, sources={**stored.sources, "company": givers[0]}, said_on=days)


def coming_in(stored: "Stored", given: Given, answers: Sequence[SourceFacts], day: dt.date) -> Given:
    """Of the facts the websites give today those that replace what is saved."""
    given = dict(given)
    if failed(stored, "maturity_on"):
        endless = [one for one in answers if one.no_end_date]
        if better := endless or [one for one in answers if ends_later(one, stored)]:
            given["maturity_on"] = better[0]
    stay = {name for name in given if name not in OWN_RULES and stays(stored, name, given[name], answers)}
    given = {name: one for name, one in given.items() if name not in stay}
    if failed(stored, COVER[0]) and any(getattr(stored.facts, name) is not None for name in COVER):
        given = {name: one for name, one in given.items() if name not in COVER}
    if "can_end_early" in stay or failed(stored, "call_days"):
        given.pop("call_days", None)
        if sooner := with_sooner_days(stored, answers, day):
            given["call_days"] = sooner
    return given


def stays(stored: "Stored", name: str, new: SourceFacts, answers: Sequence[SourceFacts]) -> bool:
    """A warning goes only when its own website takes it back and no website that can give it is silent."""
    old, giver = stored.facts, source_of(stored, name)
    if ending(old, name) in (None, "unknown") or giver in NO_WEBSITE or warns(new, name) > warns(old, name):
        return False
    if giver in stored.failed:
        return name != "maturity_on" or not ends_later(new, stored)
    own = [one for one in answers if one.source == giver and ending(one, name) is not None and not one.partly]
    taken_back = any(warns(one, name) < warns(old, name) for one in own)
    silent = (stored.failed | {one.source for one in answers if one.partly}) & CAN_WARN.get(name, set())
    return warns(new, name) < warns(old, name) and (bool(silent) or not taken_back)


def ends_later(one: SourceFacts, stored: "Stored") -> bool:
    """Only a later day replaces the end date of a silent website: a bond that seems to have ended shows no Danger."""
    saved = stored.facts.maturity_on
    return saved is not None and one.maturity_on is not None and one.maturity_on > saved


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
    """The day of the interest and its website. The saved one counts only while its own cycle is shown. One that was
    saved without a cycle stays too, until a website says a day with the cycle, when it is of the old app or its website
    is silent."""
    old, giver = stored.facts, source_of(stored, "credit_day")
    ends = cycle == "atMaturity" and any(one.payout_cycle == cycle for one in answers)
    same, silent = cycle == old.payout_cycle, giver in stored.failed
    alone = old.payout_cycle is None and (silent or giver in NO_WEBSITE)
    saved = old.credit_day if (same or alone) and not ends else None
    website = day_giver(answers, cycle)
    if website and (saved is None or not (same and silent)):
        return website.credit_day, website.source
    return (None, None) if saved is None else (saved, giver)


def confirmed(stored: "Stored", names: set[str], answers: Sequence[SourceFacts]) -> set[str]:
    """The saved facts that a website says today, whichever it is."""

    def value(facts: SourceFacts, name: str) -> object:
        return company_key(facts.company) if name == "company" else ending(facts, name)

    return {name for name in names if any(value(one, name) == value(stored.facts, name) for one in answers)}
