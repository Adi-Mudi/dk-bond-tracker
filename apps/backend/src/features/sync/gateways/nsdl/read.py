import datetime as dt
import re
from collections.abc import Mapping
from decimal import Decimal

from backend.src.features.sync.gateways.config import SourceConfig
from backend.src.features.sync.gateways.engine import Pages, cell, pick, rows
from backend.src.features.sync.money_risks import deep_discount
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.shared.texts import text

LAST_ALLOTMENT = re.compile(r"UPTO\W*\d{2}\s?[A-Z]{2,4}\s?\d{2}(?:\d{2})?(?=FV|LOA|(?![A-Z0-9]))")
DATE = re.compile(
    r"(?:(?<![\w.])|(?<=[A-Z]BD)|(?<=[ -]BD)|(?<=[ .\d]BD)|(?<=NCD)|(?<=OCD)|(?<=CCD))"
    r"(\d{2})\s?([A-Z]{2,4})\s?(20\d{2}|\d{2})(?=FV|LOA|(?![A-Z0-9]))"
)
RATE = re.compile(r"(?<![\w./-])(\d{1,2}\.\d{1,4})(?=%|\s|NCD|BD|$)")
WHOLE_RATE = re.compile(
    r"(?<!SR )(?<!TR )(?<!SERIES )(?<!TRANCHE )(?<!OPT )(?<!OP )(?<!SCHEME )(?<!PDI )(?<!\. )(?<![\w./-])"
    r"(\d{1,2})%? (?:RR )?(?:NCD|BD|LOA)\b"
)
FACE = r"FV\s*RS\.?\s*(\d+(?:\.\d+)?)\s*"


def maturity(description: str, months: Mapping[str, str], government: bool) -> dt.date | None:
    found = []
    for day, month, year in DATE.findall(LAST_ALLOTMENT.sub(" ", description)):
        if month not in months or (government and month == "JN" and day != "31"):
            continue
        try:
            found.append(dt.date(2000 + int(year[-2:]), int(months[month]), int(day)))
        except ValueError:
            continue
    return max(found, default=None)


def coupon(description: str) -> Decimal | None:
    words = re.sub(FACE, " ", description)
    found = {
        Decimal(one) for one in RATE.findall(words) or ("PERPETUAL" not in words and WHOLE_RATE.findall(words)) or ()
    }
    return found.pop() if len(found) == 1 else None


def face_value(description: str, amounts: Mapping[str, str]) -> int | None:
    units = "|".join(re.escape(unit) for unit in sorted(amounts, key=len, reverse=True) if unit)
    match = re.search(f"{FACE}({units})?", description)
    return int(Decimal(match.group(1)) * int(amounts[match.group(2) or ""]) * 100) if match else None


def issuer_type(kind: str, description: str, kinds: Mapping[str, str]) -> str | None:
    found = next((name for word, name in kinds.items() if word in kind), None)
    return "corporate_bond" if found == "ncd" and re.search(r"\b[OC]CD\b", description) else found


def read(pages: Pages, subject: Subject, config: SourceConfig) -> SourceFacts | None:
    if not isinstance(pick(pages, config, "records"), list):
        raise SourceFailed("layout_changed", config.field("records"))
    records = rows(pages, config, "records")
    record = next((row for row in records if cell(row, config, "isin") == subject.isin), None)
    if record is None:
        return None
    company = text(cell(record, config, "company"))
    if company is None:
        raise SourceFailed("layout_changed", config.field("company"))
    kind = (text(cell(record, config, "kind")) or "").upper()
    name = text(cell(record, config, "description")) or ""
    description = name.upper().removeprefix(company.upper())
    named_by_issue_date = config.table("named_by_issue_date")
    code = subject.isin[7:9] if subject.isin.startswith("INE") else ""
    government = "GOVERNMENT" in kind or subject.isin[2].isdigit()
    by_code = code in named_by_issue_date
    ending = None if by_code else maturity(description, config.table("months"), government)
    return SourceFacts(
        source=config.code,
        isin=subject.isin,
        company=company,
        bond_name=name or None,
        issuer_type=(
            named_by_issue_date[code] or None if by_code else issuer_type(kind, description, config.table("kinds"))
        ),
        face_value_minor=face_value(description, config.table("amounts")),
        coupon_percent=coupon(description),
        maturity_on=ending,
        no_end_date=("PERPETUAL" in description and ending is None) or None,
        deep_discount=deep_discount(kind, description),
    )
