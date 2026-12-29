"""How a value of the engine stands in a column of the database, and back."""

import datetime as dt
import json
from decimal import Decimal


def as_column(value: object) -> object:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, Decimal):
        return int(value * 10_000)
    if isinstance(value, tuple):
        return json.dumps([one.isoformat() for one in value])
    return value.isoformat() if isinstance(value, dt.date) else value


def as_text(value: object) -> str | None:
    found = as_column(value)
    return None if found is None else str(found)


def as_day(value: str | None) -> dt.date | None:
    return dt.date.fromisoformat(value) if value else None


def as_days(value: str | None) -> tuple[dt.date, ...] | None:
    return tuple(map(dt.date.fromisoformat, json.loads(value or "[]"))) or None


def as_percent(value: int | None) -> Decimal | None:
    return None if value is None else Decimal(value) / 10_000


def as_yes_or_no(value: int | None) -> bool | None:
    return None if value is None else bool(value)
