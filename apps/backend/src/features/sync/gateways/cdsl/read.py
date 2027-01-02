import datetime as dt
import re
from dataclasses import replace
from decimal import Decimal

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell, optional
from backend.src.features.sync.gateways.rating_rows import Said, as_earlier, rating_row
from backend.src.features.sync.gateways.tables import named_rows, read_labels
from backend.src.features.sync.money_risks import may_end_early, written_days
from backend.src.features.sync.rules import (
    Rating,
    SourceFacts,
    SourceFailed,
    Subject,
    cycle,
    day,
    endless,
    minor_units,
    percent,
)
from backend.src.shared.texts import text

RATE = re.compile(r"(?<![\d.])\d{1,2}(?:\.\d+)?(?=\s?%)")
ON_THE_DETAILS_PAGE = frozenset({"secured", "can_end_early", "call_days", "no_end_date"})
ENDS = re.compile(r"\bRE?D\W*DT\W*(\d{2})\W(\d{2})\W(\d{4})")


def coupon_in(name: str) -> Decimal | None:
    found = {Decimal(rate) for rate in RATE.findall(name)}
    return found.pop() if len(found) == 1 else None


def maturity_in(name: str) -> dt.date | None:
    found = {day("-".join(parts)) for parts in ENDS.findall(name)}
    return found.pop() if len(found) == 1 else None


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    element = config.field("label_element")
    summary, details = read_labels(pages["summary"], element), read_labels(pages["details"], element)
    if config.field("summary_isin") not in summary and config.field("details_isin") not in details:
        raise SourceFailed("layout_changed", config.field("summary_isin"))
    in_summary = summary.get(config.field("summary_isin")) == subject.isin
    if details.get(config.field("details_isin"), "").split()[-1:] == [subject.isin]:
        facts = full(details, summary if in_summary else None, subject, config)
        unread = frozenset() if config.field("summary_isin") in summary else frozenset({"company"})
        return replace(facts, unread=unread, earlier_ratings=read_ratings(pages["details"], config))
    if not in_summary:
        return None
    name = cell(summary, config, "summary_name")
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=company_in(summary, config),
        bond_name=text(name),
        coupon_percent=coupon_in(name.upper()),
        maturity_on=maturity_in(name.upper()),
        face_value_minor=minor_units(cell(summary, config, "summary_face")),
        listing_status=listing(summary, config),
        unread=ON_THE_DETAILS_PAGE,
    )


def read_ratings(page: str, config: SourceConfig) -> tuple[Rating, ...]:
    """The ratings with their day; nothing on the page says that they are valid today, so they are earlier ones."""
    return as_earlier(
        rating_row(
            Said(one["rating"], one["agency"], one["outlook"], day(one["rated_on"]), one["action"], one["watch"])
        )
        for one in named_rows(page, config.table("ratings"), config.table("more_ratings"))
    )


def company_in(summary: dict[str, str], config: SourceConfig) -> str | None:
    """The two pages write the company in two ways, so its name comes from the short page alone (XC-18 (8))."""
    return text(cell(summary, config, "summary_address").partition("\n")[0])


def listing(summary: dict[str, str], config: SourceConfig) -> str:
    return choose(config.table("listing"), cell(summary, config, "listing")) or "unknown"


def full(
    details: dict[str, str], summary: dict[str, str] | None, subject: Subject, config: SourceConfig
) -> SourceFacts:
    rate: Decimal | None = percent(cell(details, config, "coupon"))
    secured = choose(config.table("security"), cell(details, config, "security"))
    lasting = cell(details, config, "perpetual").lower() == "yes"
    call, from_day = optional(details, config, "call"), optional(details, config, "call_from")
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        can_end_early=may_end_early(call),
        call_days=tuple(on for one in written_days(from_day) if (on := day(one))) or None,
        company=company_in(summary, config) if summary else None,
        bond_name=text(cell(details, config, "bond_name")),
        series=text(cell(details, config, "series")),
        secured=None if secured is None else secured == "yes",
        face_value_minor=minor_units(cell(details, config, "face_value")),
        coupon_percent=rate,
        payout_cycle=cycle(cell(details, config, "cycle")),
        start_on=day(cell(details, config, "start_on")),
        maturity_on=None if lasting else day(cell(details, config, "maturity_on")),
        no_end_date=lasting or endless(cell(details, config, "maturity_on")),
        listing_status=listing(summary, config) if summary else None,
    )
