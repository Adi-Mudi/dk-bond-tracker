import csv
import datetime as dt
import io
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell, rows
from backend.src.features.sync.gateways.rating_rows import split_ended
from backend.src.features.sync.rules import (
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    day,
    ended,
    grade,
    outlook,
    percent,
    text,
    weakness,
)
from backend.src.shared import logging as log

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
        listing_status=choose(config.table("listing"), status) or "unknown",
    )


def read_rating(row: Mapping[str, Any], config: SourceConfig) -> tuple[str, bool, Rating] | None:
    name = text(cell(row, config, "rating_agency"))
    who, words = agency(name), text(cell(row, config, "rating_grade")) or ""
    remarks = [words, cell(row, config, "rating_action"), cell(row, config, "rating_outlook")]
    withdrawn = ended(*remarks)
    letters = grade(words)
    if name is None or who is None or not (letters or withdrawn):
        return None
    said = outlook(cell(row, config, "rating_outlook")) or outlook(words)
    rating = Rating(letters or "", who, said, day(cell(row, config, "rated_on")))
    return name.lower() if who == "other" else who, withdrawn, rating


def read_ratings(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    of_bond = [row for row in rows(pages, config, "ratings") if cell(row, config, "rated_isin") == subject.isin]
    if not of_bond:
        return None
    last: dict[str, tuple[bool, Rating]] = {}
    for found in (read_rating(row, config) for row in of_bond):
        if found and (found[0] not in last or age(found[1:]) > age(last[found[0]])):
            last[found[0]] = found[1:]
    ratings, ended_ratings = split_ended([(name, *found) for name, found in last.items()])
    company = text(cell(of_bond[0], config, "rated_company"))
    return SourceFacts(
        source=config.code, isin=subject.isin, company=company, ratings=ratings, ended_ratings=ended_ratings
    )


def age(found: tuple[bool, Rating]) -> tuple[dt.date, bool, tuple[int, int]]:
    withdrawn, rating = found
    return rating.rated_on or dt.date.min, withdrawn, weakness(rating.grade)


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
        raise failed[0]
    for failure in failed:
        if failure.kind == "layout_changed":
            log.event("source_drift", source=config.code, selector=failure.field)
        else:
            log.event("source_blocked", source=config.code, reason=str(failure))
    if isinstance(bond, SourceFacts) and isinstance(rated, SourceFacts):
        return replace(bond, company=rated.company, ratings=rated.ratings, ended_ratings=rated.ended_ratings)
    return next((one for one in (bond, rated) if isinstance(one, SourceFacts)), None)
