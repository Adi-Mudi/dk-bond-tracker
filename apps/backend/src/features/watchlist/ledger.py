"""The rows of the ledger: one card for each company, the dangerous first, page by page (FEAT-022 to 024, 044, 045)."""

import base64
import binascii
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.src.features.watchlist.rules import STATUSES
from backend.src.features.watchlist.service import Watched
from backend.src.shared.errors import ValidationFailed

LIMIT = 100
NO_DAY = "9999-12-31"
Key = tuple[str, ...]


@dataclass(frozen=True)
class Page:
    rows: tuple[Watched, ...]
    cursor: str | None
    found: int
    entries: int
    lowered: int
    holdings: int


def shown_company(one: Watched) -> str:
    return one.entry.values["company_name"] or one.entry.isin


def page_of(entries: Sequence[Watched], holdings: int, query: Mapping[str, Any]) -> Page:
    """A page ends before a company that does not fit any more: its entries always stand on one page."""
    if query.get("view") != "watching":
        raise ValidationFailed(errors=[("query:view", "is watching until the Portfolio is built")])
    sort = query.get("sort", "status")
    fitting = [one for one in entries if fits(one, query)]
    cards = sorted(cards_of(fitting), key=lambda card: key_of(card, sort))
    after, limit = opened(query.get("cursor"), sort), query.get("limit", LIMIT)
    rows: list[Watched] = []
    cursor = None
    for card in cards:
        if after and key_of(card, sort) <= after:
            continue
        if rows and len(rows) + len(card) > limit:
            cursor = closed(
                key_of([one for one in rows if one.entry.company_key == rows[-1].entry.company_key], sort), sort
            )
            break
        rows += card
    lowered = {one.entry.isin for one in entries if one.status == "Danger"}
    return Page(tuple(rows), cursor, len(fitting), len(entries), len(lowered), holdings)


def fits(one: Watched, query: Mapping[str, Any]) -> bool:
    words = (query.get("q") or "").strip().casefold()
    status = query.get("status")
    names = (shown_company(one), one.entry.values["bond_name"] or "", one.entry.isin)
    return status in (None, one.status) and any(words in name.casefold() for name in names)


def cards_of(entries: Iterable[Watched]) -> list[list[Watched]]:
    cards: dict[str, list[Watched]] = {}
    for one in entries:
        cards.setdefault(one.entry.company_key, []).append(one)
    return list(cards.values())


def key_of(card: Sequence[Watched], sort: str) -> Key:
    first = min(card, key=lambda one: STATUSES.index(one.status))
    name = (shown_company(first).casefold(), first.entry.company_key)
    if sort == "name":
        return name
    if sort == "nextPayout":
        days = [one.payouts.coming.on.isoformat() for one in card if one.payouts.coming]
        return (min(days, default=NO_DAY), *name)
    return (str(STATUSES.index(first.status)), *name)


def closed(key: Key, sort: str) -> str:
    return base64.urlsafe_b64encode(json.dumps([sort, *key]).encode()).decode()


def opened(cursor: str | None, sort: str) -> Key | None:
    if cursor is None:
        return None
    try:
        found = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    except (ValueError, binascii.Error):
        found = None
    if not isinstance(found, list) or not all(isinstance(one, str) for one in found) or found[:1] != [sort]:
        raise ValidationFailed(errors=[("query:cursor", "is no cursor of this list")])
    return tuple(found[1:])
