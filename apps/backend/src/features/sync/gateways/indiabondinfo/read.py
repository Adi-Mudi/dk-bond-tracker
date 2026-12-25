import datetime as dt
from collections.abc import Iterator, Mapping
from decimal import Decimal

from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell, issuer_type, pick, rows
from backend.src.features.sync.gateways.rating_rows import split_ended
from backend.src.features.sync.rules import (
    PayoutCycle,
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    agency,
    cycle,
    cycle_of,
    day,
    ended,
    grade,
    minor_units,
    percent,
    text,
    usual_day,
)


def isins_in(found: object, name: str) -> Iterator[object]:
    if isinstance(found, Mapping):
        for key, value in found.items():
            if key == name and value:
                yield value
            else:
                yield from isins_in(value, name)
    elif isinstance(found, list):
        for value in found:
            yield from isins_in(value, name)


def read_ratings(pages: Pages, config: SourceConfig) -> tuple[tuple[Rating, ...], tuple[Rating, ...]]:
    found = []
    for row in rows(pages, config, "ratings"):
        written, named = cell(row, config, "rating_grade"), cell(row, config, "rating_agency")
        letters, who = grade(written), agency(named)
        over = ended(written, cell(row, config, "rating_action"), cell(row, config, "rating_outlook"))
        if who and (letters or over):
            changed = day(cell(row, config, "rating_changed_on")) or day(cell(row, config, "rating_first_on"))
            rating = Rating(letters or "", who, text(cell(row, config, "rating_outlook")), changed)
            found.append((str(named).lower() if who == "other" else who, over, rating))
    return split_ended(sorted(found, key=lambda one: one[2].rated_on or dt.date.min, reverse=True))


def read_coupon(pages: Pages, config: SourceConfig) -> tuple[Decimal | None, PayoutCycle | None, int | None]:
    rate = percent(pick(pages, config, "coupon_rate"))
    pays = cycle(pick(pages, config, "frequency"))
    if "zero" in (text(pick(pages, config, "coupon_basis")) or "").lower():
        return Decimal(0), "atMaturity", None
    dates = [
        day(cell(row, config, "cash_flow_date"))
        for row in rows(pages, config, "cash_flows")
        if text(cell(row, config, "cash_flow_event")) == "Interest"
    ]
    known = [one for one in dates if one]
    pays = cycle_of(known) or pays
    return rate, pays, None if pays in (None, "atMaturity") else usual_day(known)


def read_interest_dates(pages: Pages, config: SourceConfig) -> tuple[dt.date, ...]:
    found = [
        day(cell(row, config, "cash_flow_paid_on")) or day(cell(row, config, "cash_flow_date"))
        for row in rows(pages, config, "cash_flows")
        if text(cell(row, config, "cash_flow_event")) == "Interest"
    ]
    return tuple(one for one in found if one)


def read_listing(pages: Pages, config: SourceConfig, description: str) -> tuple[str, str | None]:
    if pages["listing"] is None:
        return ("unlisted" if "UNLISTED" in description else "unknown"), None
    status = (text(pick(pages, config, "listing_status")) or "").lower()
    names = {text(cell(row, config, "listing_exchange")) for row in rows(pages, config, "listings")}
    exchange = ", ".join(sorted(name for name in names if name)) or None
    return (status if status in ("listed", "unlisted") else "unknown"), exchange


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts:
    company = text(pick(pages, config, "company"))
    if pick(pages, config, "isin") != subject.isin or company is None:
        raise SourceFailed("layout_changed", config.field("company"))
    if any(isin != subject.isin for isin in isins_in(pages, config.field("any_isin"))):
        raise SourceFailed("layout_changed", "a page of another bond")
    description = (text(pick(pages, config, "description")) or "").upper()
    secured = {"secured": True, "unsecured": False}.get((text(pick(pages, config, "secured")) or "").lower())
    perpetual = (text(pick(pages, config, "perpetual")) or "").lower() == "yes"
    rate, pays, credit_day = read_coupon(pages, config)
    listing_status, exchange = read_listing(pages, config, description)
    ratings, ended_ratings = read_ratings(pages, config)
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=company,
        bond_name=text(pick(pages, config, "bond_name")),
        series=text(pick(pages, config, "series")),
        exchange=exchange,
        issuer_type=issuer_type(text(pick(pages, config, "instrument_type")) or "", description),
        secured=secured,
        face_value_minor=minor_units(pick(pages, config, "face_value")),
        coupon_percent=rate,
        payout_cycle=pays,
        credit_day=credit_day,
        interest_on=read_interest_dates(pages, config),
        start_on=day(pick(pages, config, "start_on")),
        maturity_on=None if perpetual else day(pick(pages, config, "maturity_on")),
        listing_status=listing_status,
        ratings=ratings,
        ended_ratings=ended_ratings,
        unrated={"unrated": True, "rated": False}.get((text(pick(pages, config, "rated")) or "").lower()),
    )
