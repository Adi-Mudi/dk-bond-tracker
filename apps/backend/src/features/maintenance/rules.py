"""Pure rules of the first start and the old-app import (FEAT-236; design/db/operations/legacy-import.md §3, §4).

No database and no files here: values in, values out."""

import datetime as dt
import functools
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
CYCLE_MONTHS = {"quarterly": 3, "halfYearly": 6, "annual": 12, "atMaturity": 1200}
DATE_FIELDS = ("purchase_date", "start_date", "end_date", "maturity_date")
NUMBER_FIELDS = (
    ("amount", "amount"),
    ("qty", "quantity"),
    ("watch_investment", "watch investment"),
    ("face_value", "face value"),
    ("coupon_pct", "coupon"),
    ("expected_yield_pct", "expected yield"),
)
DATE = re.compile(
    r"\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?"
)  # a date, or a date and a time of the old app
MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


PAIRS = [a + b for a in CROCKFORD for b in CROCKFORD]  # 10 bits at a time: the import makes 11,500 ids on a slow phone


@functools.lru_cache(maxsize=8)
def _stamp(now_ms: int) -> str:
    return "".join(CROCKFORD[(now_ms >> shift) & 31] for shift in range(45, -1, -5))


def new_id(now_ms: int) -> str:
    """A ULID: 10 characters of time (48 bits), 16 random ones (80 bits), Crockford base 32, 26 in all."""
    r = int.from_bytes(secrets.token_bytes(10), "big")
    return _stamp(now_ms) + "".join(PAIRS[(r >> shift) & 1023] for shift in range(70, -1, -10))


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
    """A real date as YYYY-MM-DD, or None. Anything after the date other than a time makes it unreadable."""
    if not value or not DATE.fullmatch(str(value)):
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
    return int(n) if n.is_finite() and n == int(n) and n >= 1 else None


def number_problem(value: object, name: str) -> str | None:
    """Why a given value is not a number of 0 or more (NaN and infinity are not numbers here), or None."""
    if not given(value):
        return None
    try:
        n = number(value)
    except InvalidOperation:
        return f'the {name} "{value}" is not a number'
    if not n.is_finite():
        return f'the {name} "{value}" is not a number'
    return f'the {name} "{value}" is below 0' if n < 0 else None


def payment_state(amount: object, month: object) -> str | None:
    """A paid row of the old ledger: 'paid' (it comes over), 'unreadable' (its bond stays), or None (no payment)."""
    try:
        n = number(amount)
    except InvalidOperation:
        return "unreadable" if given(amount) else None
    if not n.is_finite():
        return "unreadable"
    if n <= 0:
        return None
    return "paid" if MONTH.fullmatch(str(month or "")) else "unreadable"


def unreadable(bond: dict[str, object]) -> str | None:
    """A value that is there but cannot be read is not missing (legacy import §4): the bond stays in the old file."""
    for key in DATE_FIELDS:
        if given(bond[key]) and not day(bond[key]):
            return f'the {key.replace("_", " ")} "{bond[key]}" is not a date'
    for key, name in NUMBER_FIELDS:
        problem = number_problem(bond.get(key), name)
        if problem:
            return problem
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


def goal_problem(g: dict[str, object], name: str, start: str | None, end: str | None) -> str | None:
    """Why an old goal stays in legacy-bonds.db, or None (FR-006, XC-2)."""
    if not name:
        return "the name is missing"
    if not given(g["monthly_amount"]):
        return "the monthly amount is missing"
    problem = number_problem(g["monthly_amount"], "monthly amount")
    if problem:
        return problem
    for key, label, value in (("start_date", "start date", start), ("target_end_date", "end date", end)):
        if given(g[key]) and not value:
            return f'the {label} "{g[key]}" is not a date'
    if not (start and end):
        return "the dates are missing"
    return None if end > start else "the end date is not after the start date"


def refused(e: Exception) -> str:
    """The words for a row the new app's own rules refuse (spec Alert copy): the company rule has its own words; every
    other refusal names its rule, so the B1 reasons of the same ISIN at a broker or another company's name stay apart."""
    text = str(e)
    if text.startswith("B1:") and "already has a bought bond" in text:
        return "its company already has a bought bond that is not finished"
    return f"the new app's rule {text.split(':', 1)[0]} refuses it"
