"""The rows of the ledger: one card for each company, the dangerous first, in the order the owner chose, page by page (FEAT-022 to 024)."""

import base64
import binascii
import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.portfolio.ledger import Counts
from backend.src.features.watchlist.rules import STATUSES, Entry, Status
from backend.src.features.watchlist.watched import Listed, best_yield
from backend.src.shared.errors import ValidationFailed

LIMIT = 100
NO_MONTHS = 99_999
Key = tuple[str | int, ...]
SORTS: Mapping[str, tuple[type, ...]] = {
    "monthsLeft": (int, int, int, int, str, str),
    "expectedYield": (int, int, int, int, str, str),
    "company": (int, str, str),
}


@dataclass(frozen=True)
class Page:
    rows: tuple[Listed, ...]
    cursor: str | None
    sort: str
    found: int
    entries: int
    groups: Mapping[Status, int]
    lowered: int
    fresh: int
    held: Counts | int


def shown_company(one: Entry) -> str:
    return one.values["company_name"] or one.isin


def page_of(entries: Sequence[Listed], held: Counts | int, kept_sort: str, query: Mapping[str, Any]) -> Page:
    """A page ends before a company that does not fit any more: its entries always stand on one page."""
    if "view" not in query:
        raise ValidationFailed(errors=[("query:view", "is watching or holding")])
    if query["view"] != "watching":
        raise ValidationFailed(errors=[("query:view", "is watching until the Portfolio is built")])
    sort = query.get("sort", kept_sort)
    asked = [sort, query.get("status") or "", words_of(query)]
    fitting = [one for one in entries if fits(one, query)]
    cards = sorted((key_of(card, sort), card) for card in cards_of(fitting))
    after, limit = opened(query.get("cursor"), asked), query.get("limit", LIMIT)
    rows: list[Listed] = []
    cursor, last = None, after
    for key, card in cards:
        if after and key <= after:
            continue
        if rows and last and len(rows) + len(card) > limit:
            cursor = closed(asked, last)
            break
        rows += card
        last = key
    lowered = {one.entry.isin for one in entries if one.status == "Danger"}
    fresh = {one.entry.isin for one in entries if one.fresh}
    groups = Counter(one.status for one in entries)
    return Page(tuple(rows), cursor, sort, len(fitting), len(entries), groups, len(lowered), len(fresh), held)


def words_of(query: Mapping[str, Any]) -> str:
    return (query.get("q") or "").strip().casefold()


def fits(one: Listed, query: Mapping[str, Any]) -> bool:
    words, status = words_of(query), query.get("status")
    names = (shown_company(one.entry), one.entry.values["bond_name"] or "", one.entry.isin)
    return status in (None, one.status) and any(words in name.casefold() for name in names)


def cards_of(entries: Iterable[Listed]) -> list[list[Listed]]:
    """One card for each company; its rows with the best Expected Yield first."""
    cards: dict[str, list[Listed]] = {}
    for one in entries:
        cards.setdefault(one.entry.company_key, []).append(one)
    return [sorted(card, key=lambda one: best_yield(one.entry)) for card in cards.values()]


def key_of(card: Sequence[Listed], sort: str) -> Key:
    """The groups always stand in one order; the sort works inside a group. A company counts with its best row."""
    group = min(STATUSES.index(one.status) for one in card)
    name = (shown_company(card[0].entry).casefold(), card[0].entry.company_key)
    if sort == "company":
        return (group, *name)
    offered = card[0].entry.values["offered_yield_percent"]
    best = 1 if offered is None else -offered
    left = min(shown_time(one) for one in card)
    return (group, *left, best, *name) if sort == "monthsLeft" else (group, best, *left, *name)


def shown_time(one: Listed) -> tuple[int, int]:
    """The time as the page shows it: whole months, and days only in the last month."""
    months, days = one.time_left or (NO_MONTHS, 0)
    return months, days if months == 0 else 0


def closed(asked: Sequence[str], key: Key) -> str:
    return base64.urlsafe_b64encode(json.dumps([*asked, *key]).encode()).decode()


def opened(cursor: str | None, asked: Sequence[str]) -> Key | None:
    if cursor is None:
        return None
    try:
        found = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    except (ValueError, binascii.Error):
        found = None
    if (
        not isinstance(found, list)
        or found[: len(asked)] != asked
        or tuple(type(one) for one in found[len(asked) :]) != SORTS[asked[0]]
    ):
        raise ValidationFailed(errors=[("query:cursor", "is no cursor of this list")])
    return tuple(found[len(asked) :])
