import datetime as dt
import re
from decimal import Decimal

from backend.src.features.sync.gateways.config import SourceConfig, choose
from backend.src.features.sync.gateways.engine import Pages, cell
from backend.src.features.sync.gateways.tables import read_labels
from backend.src.features.sync.rules import (
    SourceFacts,
    SourceFailed,
    Subject,
    cycle,
    day,
    minor_units,
    percent,
    text,
)

RATE = re.compile(r"(?<![\d.])\d{1,2}(?:\.\d+)?(?=\s?%)")
ENDS = re.compile(r"\bRE?D\W*DT\W*(\d{2})\W(\d{2})\W(\d{4})")


def coupon_in(name: str) -> Decimal | None:
    found = {Decimal(rate) for rate in RATE.findall(name)}
    return found.pop() if len(found) == 1 else None


def maturity_in(name: str) -> dt.date | None:
    found = {day("-".join(parts)) for parts in ENDS.findall(name)}
    return found.pop() if len(found) == 1 else None


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    summary, details = read_labels(pages["summary"]), read_labels(pages["details"])
    if config.field("summary_isin") not in summary and config.field("details_isin") not in details:
        raise SourceFailed("layout_changed", config.field("summary_isin"))
    in_summary = summary.get(config.field("summary_isin")) == subject.isin
    if details.get(config.field("details_isin"), "").split()[-1:] == [subject.isin]:
        return full(details, summary if in_summary else None, subject, config)
    if not in_summary:
        return None
    name = cell(summary, config, "summary_name")
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(summary, config, "summary_address").partition("\n")[0]),
        bond_name=text(name),
        coupon_percent=coupon_in(name.upper()),
        maturity_on=maturity_in(name.upper()),
        face_value_minor=minor_units(cell(summary, config, "summary_face")),
        listing_status=listing(summary, config),
    )


def listing(summary: dict[str, str], config: SourceConfig) -> str:
    return choose(config.table("listing"), cell(summary, config, "listing")) or "unknown"


def full(
    details: dict[str, str], summary: dict[str, str] | None, subject: Subject, config: SourceConfig
) -> SourceFacts:
    rate: Decimal | None = percent(cell(details, config, "coupon"))
    secured = choose(config.table("security"), cell(details, config, "security"))
    lasting = cell(details, config, "perpetual").lower() == "yes"
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=text(cell(details, config, "company")),
        bond_name=text(cell(details, config, "bond_name")),
        series=text(cell(details, config, "series")),
        secured=None if secured is None else secured == "yes",
        face_value_minor=minor_units(cell(details, config, "face_value")),
        coupon_percent=rate,
        payout_cycle=cycle(cell(details, config, "cycle")),
        start_on=day(cell(details, config, "start_on")),
        maturity_on=None if lasting else day(cell(details, config, "maturity_on")),
        listing_status=listing(summary, config) if summary else None,
    )
