import datetime as dt
import re

CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
EMPTY = {"", "-", "--", "na", "n.a", "n.a.", "n/a", "nil", "null", "none", "not applicable"}
MOST = 100
INDIA = dt.timezone(dt.timedelta(hours=5, minutes=30))  # a day in every text is the day there
COMPLETE = "Please complete this bond"
CAME_IN = " came in as a Watchlist entry: "  # after the ISIN: the import writes that alert, drop_bond finds it again


def text(value: object) -> str | None:
    found = " ".join(str(value if value is not None else "").replace("\xa0", " ").split()).strip("\"' ")
    return None if found.lower() in EMPTY else found


def typed(value: str) -> str:
    """What the owner typed, without blanks at its ends; a line break or another control sign counts as a blank."""
    return CONTROL.sub(" ", value).strip()


def raw_name(value: object) -> str | None:
    """The name of an agency without a code, as it is stored and compared: small letters, at most 100."""
    return (text(value) or "").lower()[:MOST].strip() or None
