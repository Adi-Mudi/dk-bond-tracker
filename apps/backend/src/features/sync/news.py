"""What the websites changed at a watched bond since the owner last opened its Details (FE-D-51)."""

import datetime as dt
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING

from backend.src.features.sync import change_store
from backend.src.features.sync.columns import as_day, as_percent
from backend.src.features.sync.joining import Moments
from backend.src.features.sync.steady import NO_END

if TYPE_CHECKING:
    from backend.src.shared.db import Connection

RATING = "credit_rating"
Told = str | int | bool | Decimal | dt.date | None


def whole_percent(text: str) -> Decimal | None:
    return as_percent(int(text))


def an_end(text: str) -> dt.date | str | None:
    return text if text == NO_END else as_day(text)


READ: Mapping[str, Callable[[str], Told]] = {
    "company_name": str,
    RATING: str,
    "coupon_percent": whole_percent,
    "face_value_minor": int,
    "payout_cycle": str,
    "issuer_type": str,
    "listing_status": str,
    "maturity_on": an_end,
    "credit_day": int,
    "is_secured": lambda text: text == "1",
    "cover_percent": whole_percent,
}
NOT_KNOWN = (None, "unknown")


@dataclass(frozen=True)
class News:
    """`before` has the old value of each changed fact, by column; `fresh` until the owner opens the Details."""

    before: Mapping[str, Told] = field(default_factory=dict)
    fresh: bool = False


def of_bonds(conn: "Connection", moments: Mapping[str, Moments]) -> dict[str, News]:
    """By the key of each bond in `moments`: only the changes after its first Save count."""
    rows = change_store.changes_after(conn, {one.bond: one.saved_at for one in moments.values()})
    return {key: told(rows.get(one.bond, []), one) for key, one in moments.items()}


def told(rows: Sequence[change_store.Change], moments: Moments) -> News:
    """The changes the owner has not seen, else those of the last Fetch or Sync."""
    seen_at, fetched_at = moments.seen_at, moments.fetched_at or 0
    unseen = changed(row for row in rows if row[3] > seen_at)
    return News(unseen, True) if unseen else News(changed(row for row in rows if fetched_at <= row[3] <= seen_at))


def changed(rows: Iterable[change_store.Change]) -> dict[str, Told]:
    """From the oldest to the newest: a fact that came back, or that was not known before, is no change."""
    first: dict[str, str | None] = {}
    last: dict[str, str | None] = {}
    for column, old, new, _ in rows:
        if old not in NOT_KNOWN:
            first.setdefault(column, old)
        last[column] = new
    return {
        column: read(before)
        for column, read in READ.items()
        if (before := first.get(column)) not in NOT_KNOWN
        and before is not None
        and last[column] not in (*NOT_KNOWN, before)
    }


def seen(conn: "Connection", isin: str, now_ms: int) -> None:
    change_store.keep_seen(conn, isin, now_ms)
