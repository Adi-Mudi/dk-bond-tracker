"""One name for an agency without a code: its websites write it long, short or as three letters (FEAT-237, DBC-41)."""

import re

LETTERS = {"bwr": "brickwork", "ivr": "infomerics"}  # the letters before a grade, sent in place of the name
GENERAL = {
    *("rating", "ratings", "valuation", "valuations", "research", "india", "and", "&"),
    *("private", "pvt", "limited", "ltd", "company", "co"),
}


def one_name(name: str | None) -> str | None:
    """The words that only this agency has, in small letters; a name of general words only stays as it is.

    The database keeps the name as the website sent it: here two names are compared, and the short one is shown."""
    if name is None:
        return None
    words = [LETTERS.get(word, word) for word in re.findall(r"[^\s.,()]+", name.lower())]
    return " ".join(dict.fromkeys(word for word in words if word not in GENERAL)) or name
