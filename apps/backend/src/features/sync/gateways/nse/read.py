import csv
import datetime as dt
import io
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from backend.src.features.sync.agency_names import one_name
from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell, rows
from backend.src.features.sync.gateways.rating_rows import Row, Said, as_earlier, rating_row, split_ended
from backend.src.features.sync.grades import weakness
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject, cycle, day, endless, percent
from backend.src.shared import logging as log
from backend.src.shared.texts import text

Reader = Callable[[Pages, Subject, SourceConfig], SourceFacts | None]


def read_bond(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    table = csv.DictReader(io.StringIO(pages["bonds"]))
    if config.field("isin") not in (table.fieldnames or ()):
        raise SourceFailed("layout_changed", config.field("isin"))
    row = next((one for one in table if cell(one, config, "isin") == subject.isin), None)
    if row is None:
        return None
    rate = percent(cell(row, config, "rate"))
    pays = "atMaturity" if rate == 0 else cycle(cell(row, config, "frequency"))
    pays_on = day(cell(row, config, "next_payment"))
    status = text(cell(row, config, "status")) or ""
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        bond_name=text(cell(row, config, "bond_name")),
        exchange=config.field("exchange"),
        issuer_type=config.table("kinds").get(cell(row, config, "kind")),
        coupon_percent=rate,
        payout_cycle=pays,
        credit_day=pays_on.day if pays_on and pays not in (None, "atMaturity") else None,
        interest_on=(pays_on,) if pays_on else (),
        start_on=day(cell(row, config, "start_on")),
        maturity_on=day(cell(row, config, "maturity_on")),
        no_end_date=endless(cell(row, config, "maturity_on")),
        listing_status=choose(config.table("listing"), status) or "unknown",
    )


def read_rating(row: Mapping[str, Any], config: SourceConfig) -> Row | None:
    said = Said(
        cell(row, config, "rating_grade"),
        cell(row, config, "rating_agency"),
        cell(row, config, "rating_outlook"),
        day(cell(row, config, "rated_on")),
        cell(row, config, "rating_action"),
    )
    return rating_row(said)


def read_ratings(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    of_bond = [row for row in rows(pages, config, "ratings") if cell(row, config, "rated_isin") == subject.isin]
    if not of_bond:
        return None
    every = [found for row in of_bond if (found := read_rating(row, config))]
    last = newest_of_each(every)
    ratings, ended_ratings = split_ended(last)
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(of_bond[0], config, "rated_company")),
        ratings=ratings,
        ended_ratings=ended_ratings,
        earlier_ratings=as_earlier(found for found in every if found not in last),
    )


def newest_of_each(every: Sequence[Row]) -> list[Row]:
    """The newest row of each agency with a grade or an end, then its newest row with neither ("A1+"): a short-term
    grade never takes the place of a long-term one."""
    last: dict[tuple[bool, str, str | None], Row] = {}
    for found in every:
        over, rating = found
        key = (rating.grade is None and not over, rating.agency, one_name(rating.name))
        if key not in last or age(found) > age(last[key]):
            last[key] = found
    return sorted(last.values(), key=lambda found: found[1].grade is None and not found[0])


def age(found: Row) -> tuple[dt.date, bool, tuple[int, int]]:
    over, rating = found
    return rating.rated_on or dt.date.min, over, weakness(rating.grade)


def facts_or_failure(
    read_page: Reader, page: str, pages: Pages, subject: Subject, config: SourceConfig
) -> SourceFacts | SourceFailed | None:
    failure = pages[page]
    if isinstance(failure, SourceFailed):
        return failure
    try:
        return read_page(pages, subject, config)
    except SourceFailed as unreadable:
        return unreadable


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    bond = facts_or_failure(read_bond, "bonds", pages, subject, config)
    rated = facts_or_failure(read_ratings, "ratings", pages, subject, config)
    failed = [one for one in (bond, rated) if isinstance(one, SourceFailed)]
    if failed and not any(isinstance(one, SourceFacts) for one in (bond, rated)):
        failed[0].answered = frozenset() if isinstance(rated, SourceFailed) else frozenset({"company"})
        raise failed[0]
    for failure in failed:
        if failure.kind == "layout_changed":
            log.event("source_drift", source=config.code, selector=failure.field)
        else:
            log.event("source_blocked", source=config.code, reason=str(failure))
    if isinstance(bond, SourceFacts) and isinstance(rated, SourceFacts):
        return replace(
            bond,
            company=rated.company,
            ratings=rated.ratings,
            ended_ratings=rated.ended_ratings,
            earlier_ratings=rated.earlier_ratings,
        )
    if isinstance(bond, SourceFacts):
        return replace(bond, unread=frozenset({"company"})) if failed else bond
    if isinstance(rated, SourceFacts):
        return replace(rated, unread=frozenset({"no_end_date"})) if failed else rated
    return None
