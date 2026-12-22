"""Pure rules of the first start and the old-app import (FEAT-236; design/db/operations/legacy-import.md §3, §4).

No database and no files here: values in, values out."""

import datetime as dt
import re
import secrets
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")
AGENCIES = {
    "crisil": "crisil",
    "icra": "icra",
    "care": "care",
    "acuite": "acuite",
    "india ratings": "indiaRatings",
    "ind-ra": "indiaRatings",
}
CYCLE_MONTHS = {"quarterly": 3, "annual": 12}
DATE_FIELDS = ("purchase_date", "start_date", "end_date", "maturity_date")
NUMBER_FIELDS = (("amount", "amount"), ("qty", "quantity"), ("watch_investment", "watch investment"))


def new_id(now_ms: int) -> str:
    """A ULID: 10 characters of time, 16 random ones (Crockford base 32), 26 in all."""
    stamp = "".join(CROCKFORD[(now_ms >> shift) & 31] for shift in range(45, -1, -5))
    return stamp + "".join(secrets.choice(CROCKFORD) for _ in range(16))


def isin_ok(text: str) -> bool:
    """ISO 6166: the pattern and the check digit (Luhn over the letters written as numbers)."""
    if not ISIN.fullmatch(text):
        return False
    digits = "".join(str(int(c, 36)) for c in text)
    total = sum(sum(divmod(int(c) * (2 if i % 2 else 1), 10)) for i, c in enumerate(reversed(digits)))
    return total % 10 == 0


def number(value: object) -> Decimal:
    """The old app keeps numbers as REAL or text; str() first keeps 0.1 as 0.1."""
    return Decimal(str(value))


def paise(value: object) -> int:
    """Rupees to whole paise, half up (FEAT-236 FR-004, TC-6)."""
    return int((number(value) * 100).quantize(Decimal(1), ROUND_HALF_UP))


def percent(value: object) -> int | None:
    """A percent kept as percent × 10 000 (8.125 → 81 250)."""
    return None if value is None else int((number(value) * 10000).quantize(Decimal(1), ROUND_HALF_UP))


def day(value: object) -> str | None:
    """A real date as YYYY-MM-DD, or None."""
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def instant(value: object, fallback: int) -> int:
    """An old 'YYYY-MM-DD HH:MM:SS' time as Unix milliseconds (UTC), or the fallback."""
    try:
        moment = dt.datetime.fromisoformat(str(value)).replace(tzinfo=dt.UTC)
    except (TypeError, ValueError):
        return fallback
    return int(moment.timestamp() * 1000)


def given(value: object) -> bool:
    """0 is a value; only nothing or blank text is missing (TC-28)."""
    return value is not None and str(value).strip() != ""


def whole(value: object) -> int | None:
    """A quantity of 1 or more whole units, or None."""
    if not given(value):
        return None
    try:
        n = number(value)
    except InvalidOperation:
        return None
    return int(n) if n == int(n) and n >= 1 else None


def unreadable(bond: dict[str, object]) -> str | None:
    """A value that is there but cannot be read is not missing (legacy import §4): the bond stays in the old file."""
    for key in DATE_FIELDS:
        if given(bond[key]) and not day(bond[key]):
            return f'the {key.replace("_", " ")} "{bond[key]}" is not a date'
    for key, name in NUMBER_FIELDS:
        if given(bond[key]):
            try:
                n = number(bond[key])
            except InvalidOperation:
                return f'the {name} "{bond[key]}" is not a number'
            if n < 0:
                return f'the {name} "{bond[key]}" is below 0'
    return None


def missing_detail(bond: dict[str, object]) -> str:
    """Why a bought bond comes in as a Watchlist Entry (FR-007)."""
    if not day(bond["purchase_date"]):
        return "the purchase date was missing"
    if not given(bond["amount"]):
        return "the amount was missing"
    if not given(bond["qty"]):
        return "the quantity was missing"
    return "the quantity was 0" if number(bond["qty"]) == 0 else "the quantity was not a whole number"


def agency(value: object) -> str | None:
    text = str(value or "").strip().lower()
    return AGENCIES.get(text, "other") if text else None


def month_no(month: str) -> int:
    return int(month[:4]) * 12 + int(month[5:7])


def tds_of(net_paise: int) -> int:
    """The old app saved the amount after 10 % TDS: the tax is a ninth of it."""
    return int((Decimal(net_paise) / 9).quantize(Decimal(1), ROUND_HALF_UP))


def payments_text(n: int) -> str:
    return f"its {n} recorded payment{'' if n == 1 else 's'} come{'s' if n == 1 else ''} with it"
