"""Facts that tell how a bond can cost money: early end, who is paid last (FEAT-249), and deep discount (FE-D-44)."""

import datetime as dt
import re
from collections.abc import Iterable
from typing import Literal

from backend.src.shared.texts import text

Rank = Literal["senior", "subordinated", "perpetual"]
RISKS = ("can_end_early", "call_days", "payment_rank", "deep_discount")
RANKS: tuple[Rank, ...] = ("senior", "subordinated", "perpetual")
MOST_DAYS = 10
EMPTY = re.compile(r"[\s.:-]*(?:n\.?\s?a\.?|null|none|nil)?[\s.:-]*", re.IGNORECASE)
NO = re.compile(r"no|without call(?: option)?", re.IGNORECASE)
WRITTEN = re.compile(r"\b(?:\d{1,2}[-/ ](?:\d{1,2}|[A-Za-z]{3,9})[-/ ]\d{4}|\d{4}-\d{2}-\d{2})\b")


def rank(*said: object) -> Rank | None:
    """Who is paid first when the company fails, by the words of a website; the riskiest word counts."""
    words = " ".join((text(one) or "").lower() for one in said)
    if "perpetual" in words:
        return "perpetual"
    if re.search(r"(?<!un)(?<!non-)(?<!non )(?<!not )subordinat", words):
        return "subordinated"
    return "senior" if "senior" in words or "subordinat" in words else None


def deep_discount(*said: object) -> bool | None:
    """Only the words of a website count; a small coupon alone says nothing."""
    return any(re.search(r"deep[\s-]*discount", text(one) or "", re.IGNORECASE) for one in said) or None


def may_end_early(*said: object) -> bool | None:
    """Whether a website names a call option; "N.A." and an empty box say nothing."""
    words = [found for one in said if (found := text(one)) and not EMPTY.fullmatch(found)]
    if not words:
        return None
    return not all(NO.fullmatch(one) for one in words)


def written_days(*said: object) -> list[str]:
    return [found for one in said for found in WRITTEN.findall(text(one) or "")]


def coming(days: Iterable[dt.date], today: dt.date) -> tuple[dt.date, ...] | None:
    """The next days on which the company may pay back."""
    return tuple(sorted({one for one in days if one >= today}))[:MOST_DAYS] or None
