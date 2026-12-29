"""The cover facts of a secured bond: how much the pledged assets are worth, and the text about them (FEAT-240 §11)."""

import html
import re
import unicodedata
from decimal import Decimal

from backend.src.shared.texts import text

COVER = ("cover_percent", "cover_kind", "cover_text")
KINDS = {"principal": "principal", "principal+interest": "principalAndInterest"}
MOST_TEXT = 1000
MARK = re.compile(r"</?[a-zA-Z][^<>]*>|<!--.*?-->", re.DOTALL)
UNREADABLE = "\ufffd"


def cover_percent(value: object) -> Decimal | None:
    """The number of the website; one that is no number stays as "not a number", for the check to refuse it."""
    found = (text(value) or "").replace(",", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*%?", found)
    return Decimal(match[1]) if match else Decimal("NaN") if found else None


def cover_kind(value: object) -> str | None:
    """The word of the contract; an unknown word stays as it is, for the check to refuse it."""
    found = text(value)
    return KINDS.get("".join(found.lower().split()), found) if found else None


def cover_text(value: object) -> str | None:
    plain = MARK.sub(" ", html.unescape(MARK.sub(" ", str(value if value is not None else ""))))
    found = text("".join(" " if one == UNREADABLE or unicodedata.category(one)[0] == "C" else one for one in plain))
    if found is None or len(found) <= MOST_TEXT:
        return found
    room = found[: MOST_TEXT - 1]
    return (room.rpartition(" ")[0].rstrip() or room[:-1]) + " …"
