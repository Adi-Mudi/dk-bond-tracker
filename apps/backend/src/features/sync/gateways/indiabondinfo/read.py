import datetime as dt
from collections.abc import Iterator, Mapping
from decimal import Decimal
from typing import Any

from backend.src.features.sync.cover import cover_kind, cover_percent, cover_text
from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell, issuer_type, optional, pick, rows
from backend.src.features.sync.gateways.rating_rows import Row, Said, Split, as_earlier, rating_row, split_ended
from backend.src.features.sync.money_risks import deep_discount, may_end_early, rank
from backend.src.features.sync.rules import (
    PayoutCycle,
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    cycle,
    cycle_of,
    day,
    endless,
    minor_units,
    percent,
    usual_day,
)
from backend.src.shared.texts import text

HELD_BY = {  # the facts of each page that only this page holds and that nobody else may take back without it
    "instrument": {"secured", "payment_rank", "no_end_date", "maturity_on"},
    "coupon": {"can_end_early", "call_days"},
}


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


def read_rating(row: Mapping[str, Any], config: SourceConfig) -> Row | None:
    said = Said(
        cell(row, config, "rating_grade"),
        cell(row, config, "rating_agency"),
        cell(row, config, "rating_outlook"),
        day(cell(row, config, "rating_changed_on")) or day(cell(row, config, "rating_first_on")),
        cell(row, config, "rating_action"),
        optional(row, config, "rating_watch"),
    )
    return rating_row(said)


def read_ratings(pages: Pages, config: SourceConfig) -> Split:
    found = [one for row in rows(pages, config, "ratings") if (one := read_rating(row, config))]
    return split_ended(sorted(found, key=lambda one: one[1].rated_on or dt.date.min, reverse=True))


def read_earlier(pages: Pages, config: SourceConfig) -> tuple[Rating, ...]:
    page, _, name = config.field("earlier_ratings").partition(".")
    if name not in (pages[page] or {}):
        return ()
    return as_earlier(read_rating(row, config) for row in rows(pages, config, "earlier_ratings"))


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


def read_cover(pages: Pages, config: SourceConfig) -> dict[str, Any]:
    """The percentage, what it covers and the text of the pledged assets; an answer without them is no failure."""
    page = pick(pages, config, "cover_page") or {}
    found = page.get(config.field("cover_box")) or {}
    texts = [optional(page.get(config.field("terms_box")) or {}, config, "charge_text")]
    assets = found.get(config.field("asset_rows")) or []
    texts += [optional(row, config, "asset_text") for row in assets if isinstance(row, Mapping)]
    return {
        "cover_percent": cover_percent(optional(found, config, "cover_percent")),
        "cover_kind": cover_kind(optional(found, config, "cover_kind")),
        "cover_text": next((plain for one in texts if (plain := cover_text(one))), None),
    }


def read_risks(pages: Pages, config: SourceConfig) -> dict[str, Any]:
    """A row of the schedule marked "Call" is a day on which the company may pay back; without one nothing is said."""
    marked = [
        row for row in rows(pages, config, "cash_flows") if may_end_early(is_call(optional(row, config, "option")))
    ]
    days = tuple(on for row in marked if (on := day(cell(row, config, "cash_flow_date"))))
    seniority = optional(pick(pages, config, "bond") or {}, config, "seniority")
    return {"can_end_early": bool(marked) or None, "call_days": days or None, "payment_rank": rank(seniority)}


def is_call(option: object) -> str | None:
    found = text(option) or ""
    return found if "call" in found.lower() else None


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
        **read_cover(pages, config),
        face_value_minor=minor_units(pick(pages, config, "face_value")),
        coupon_percent=rate,
        payout_cycle=pays,
        credit_day=credit_day,
        interest_on=read_interest_dates(pages, config),
        start_on=day(pick(pages, config, "start_on")),
        maturity_on=None if perpetual else day(pick(pages, config, "maturity_on")),
        no_end_date=perpetual or endless(pick(pages, config, "maturity_on")),
        listing_status=listing_status,
        **read_risks(pages, config),
        deep_discount=deep_discount(description),
        ratings=ratings,
        ended_ratings=ended_ratings,
        earlier_ratings=read_earlier(pages, config),
        unrated={"unrated": True, "rated": False}.get((text(pick(pages, config, "rated")) or "").lower()),
        unread=frozenset(name for page, names in HELD_BY.items() if pages[page] is None for name in names),
    )
