import datetime as dt
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell, issuer_type, rows
from backend.src.features.sync.gateways.rating_rows import split_ended
from backend.src.features.sync.rules import (
    PayoutCycle,
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    day,
    ended,
    grade,
    minor_units,
    outlook,
    percent,
    text,
    usual_day,
)

Row = Mapping[str, Any]


def date_in(row: Row, config: SourceConfig, name: str) -> dt.date | None:
    return day((text(cell(row, config, name)) or "").partition(" ")[0])


def inner_rows(row: Row, config: SourceConfig, name: str) -> list[Row]:
    return rows({config.field(name): cell(row, config, name)}, config, name)


def read_ratings(facts: Row, config: SourceConfig) -> tuple[tuple[Rating, ...], tuple[Rating, ...]]:
    found = []
    for row in inner_rows(facts, config, "ratings"):
        written, named = cell(row, config, "rating_grade"), cell(row, config, "rating_agency")
        letters, who, view = grade(written), agency(named), cell(row, config, "rating_outlook")
        over = ended(written, view)
        if who and (letters or over):
            rating = Rating(letters or "", who, outlook(view), date_in(row, config, "rated_on"))
            found.append((str(named).lower() if who == "other" else who, over, rating))
    return split_ended(found)


def read_coupon(facts: Row, config: SourceConfig) -> tuple[Decimal | None, PayoutCycle | None]:
    if "zero" in (text(cell(facts, config, "interest_type")) or "").lower():
        return Decimal(0), "atMaturity"
    return percent(cell(facts, config, "coupon_rate")), cycle(cell(facts, config, "frequency"))


def read_listing(facts: Row, config: SourceConfig, description: str) -> tuple[str, str | None]:
    names = {
        choose(config.table("exchanges"), cell(row, config, "exchange"))
        for row in inner_rows(facts, config, "exchanges")
        if (text(cell(row, config, "listing")) or "").lower() == "listed"
    }
    if names:
        return "listed", ", ".join(sorted(name for name in names if name)) or None
    return ("unlisted" if "UNLISTED" in description else "unknown"), None


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    found = [row for row in rows(pages, config, "securities") if cell(row, config, "isin") == subject.isin]
    if not found:
        return None
    facts = cell(found[0], config, "facts")
    if not isinstance(facts, Mapping) or cell(facts, config, "isin") != subject.isin:
        raise SourceFailed("layout_changed", config.field("facts"))
    company = text(cell(facts, config, "company"))
    if company is None:
        raise SourceFailed("layout_changed", config.field("company"))
    description = (text(cell(facts, config, "description")) or "").upper()
    rate, pays = read_coupon(facts, config)
    paid = [on for name in ("next_interest_on", "first_interest_on") if (on := date_in(facts, config, name))]
    paid = [] if pays in (None, "atMaturity") else paid
    listing_status, exchange = read_listing(facts, config, description)
    perpetual = (text(cell(facts, config, "perpetual")) or "").lower() == "yes"
    ratings, ended_ratings = read_ratings(facts, config)
    rated = {"unrated": True, "rated": False}.get((text(cell(facts, config, "rated")) or "").lower())
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=company,
        bond_name=text(cell(facts, config, "bond_name")),
        series=text(cell(facts, config, "series")),
        exchange=exchange,
        issuer_type=issuer_type(text(cell(facts, config, "kind")) or "", description),
        secured={"secured": True, "unsecured": False}.get((text(cell(facts, config, "secured")) or "").lower()),
        face_value_minor=minor_units(cell(facts, config, "face_value")),
        coupon_percent=rate,
        payout_cycle=pays,
        credit_day=usual_day(paid) or (paid[0].day if paid else None),
        interest_on=tuple(paid),
        start_on=date_in(facts, config, "start_on"),
        maturity_on=None if perpetual else date_in(facts, config, "maturity_on"),
        listing_status=listing_status,
        ratings=ratings,
        ended_ratings=ended_ratings,
        unrated=rated and not ratings,
    )
