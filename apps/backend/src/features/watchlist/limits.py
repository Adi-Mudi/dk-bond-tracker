"""The refusals of the Watchlist, each with its reason and what the app shows beside it. Nothing here reads a clock."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import replace

from backend.src.features.sync.rules import BondFacts
from backend.src.features.watchlist import rules
from backend.src.features.watchlist.needed import missing
from backend.src.features.watchlist.own_values import NO_END, Own, of_website, rating_of
from backend.src.features.watchlist.rules import Active, Risk
from backend.src.shared.brokers import broker_key
from backend.src.shared.errors import Refused

WORDS = {
    "alreadyWatched": "This bond is already on the Watchlist at this broker.",
    "companyWatched": "Another bond of this company is on the Watchlist.",
    "companyBought": "A bond of this company is in the Portfolio.",
    "bondEnded": "This bond already ended.",
    "detailsMissing": "A detail that every saved bond needs is missing.",
    "riskNotConfirmed": "The owner has not confirmed the risk of this bond.",
    "inPortfolio": "This bond is in the Portfolio. Its values can no longer be changed.",
}
REFUSAL = dict.fromkeys(
    (
        "bondId",
        "isin",
        "company",
        "broker",
        "endedOn",
        "risk",
        "waitSeconds",
        "rating",
        "unrated",
        "agency",
        "agencyName",
        "noEndDate",
    )
)


def refused(reason: str, **known: object) -> Refused:
    return Refused({"reason": reason, **REFUSAL, "missing": [], **known}, WORDS[reason])


def refuse_company(new: Active, broker: str | None, active: Sequence[Active]) -> None:
    wish = replace(new, broker=broker, broker_key=broker_key(broker))
    found = rules.in_the_way(wish, active)
    if found:
        reason, one = found
        raise refused(reason, bondId=one.entry, isin=one.isin, company=one.shown_name, broker=one.broker)


def refuse_ended(answer: BondFacts | None, own: Own, today: dt.date) -> None:
    """The maturity date that counts: the own one, else the website's (FEAT-021)."""
    website = answer and answer.facts.maturity_on
    ending = own.get("maturity_on", website and website.isoformat())
    if ending and ending != NO_END and ending < today.isoformat():
        raise refused("bondEnded", endedOn=ending)


def refuse_missing(answer: BondFacts | None, own: Own, offered_yield: int | None) -> None:
    """Every box of the groups A, B and C is full, or nothing is saved (FEAT-246)."""
    if empty := missing(answer, own, offered_yield):
        raise refused("detailsMissing", missing=empty)


def refuse_risk(answer: BondFacts | None, own: Own, confirmed: str | None) -> None:
    endless = NO_END in (own.get("maturity_on"), of_website(answer).get("maturity_on"))
    risk: Risk = rules.risk_of(answer, rating_of(own), endless)
    if rules.is_confirmed(risk, confirmed):
        return
    raise refused(
        "riskNotConfirmed",
        company=own.get("company_name") or (answer and answer.facts.company),
        risk=risk.level,
        waitSeconds=rules.WAIT_S[risk.level],
        rating=risk.grade,
        unrated=risk.unrated,
        agency=risk.agency,
        agencyName=risk.name,
        noEndDate=risk.no_end_date,
    )
