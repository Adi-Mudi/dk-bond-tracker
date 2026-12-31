"""A part with one owner on its registry counts as made by two when a second person really does the maker's work.

The rows stand in docs/security/supply-chain.json, second_people: package, maker (the one owner), person, deeds. A deed is
a pull request that this person merged or a release that this person published, with its day and its page on GitHub. Writing
code alone is no deed, and a robot is no person. The newest deed is at most 12 months old. check_supply_chain.py reads the
rows in every change; once a day it also asks GitHub whether each deed is true.
"""

import datetime
import re

DEEDS = {
    "merged": re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/([1-9]\d*)"),
    "published": re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/releases/tag/([\w.+-]+)"),
}
LONGEST = datetime.timedelta(days=365)
ROBOT = re.compile(r"\[bot\]$|(^|-)bot$", re.IGNORECASE)


def day_of(text):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def wrong_deed(deed, today):
    """What is wrong with one deed, or nothing."""
    what, page, on = deed.get("what"), str(deed.get("page")), day_of(deed.get("on"))
    if what not in DEEDS:
        return f'"{what}" is no deed of a maker; only {" or ".join(DEEDS)} counts'
    if not DEEDS[what].fullmatch(page):
        return f"{page} is no page of GitHub that shows what this person {what}"
    if on is None or on > today:
        return f"{deed.get('on')} is no day that has been"
    return None


def wrong_row(row, today):
    package, maker, person = (row.get(name) for name in ("package", "maker", "person"))
    if not (package and maker and person):
        return ["the row names no package, no maker or no second person"]
    if person.lower() == maker.lower():
        return [f"{person} is the owner, not a second person"]
    if ROBOT.search(person):
        return [f"{person} is a robot"]
    deeds = row.get("deeds") or []
    found = [wrong for deed in deeds if (wrong := wrong_deed(deed, today))]
    if found or not deeds:
        return found or [f"no deed of {person} is named"]
    newest = max(day_of(deed["on"]) for deed in deeds)
    if newest < today - LONGEST:
        return [
            f"the last deed of {person} is of {newest}, more than 12 months ago: name a newer one or replace the part"
        ]
    return []


def judged(rows, used, today):
    """(package, what is wrong) of every row; an empty list says that the second person counts."""
    names = [str(row.get("package")).lower() for row in rows]
    for name, row in zip(names, rows, strict=True):
        wrong = wrong_row(row, today)
        if not wrong and name not in used:
            wrong = ["is used no more: take its row out"]
        if not wrong and names.count(name) > 1:
            wrong = ["has two rows"]
        yield name, wrong


def gaps(rows, used, today):
    return [f"second person of {name}: {one}" for name, wrong in judged(rows, used, today) for one in wrong]


def counted(rows, used, today):
    """The packages that have two makers by their deeds."""
    return {name for name, wrong in judged(rows, used, today) if not wrong}


def untrue(rows, ask):
    """Each deed that GitHub does not know like this. ask gives the answer of GitHub's API for an address, or None."""
    out = []
    for row in rows:
        for deed in row["deeds"]:
            project, number = DEEDS[deed["what"]].fullmatch(deed["page"]).groups()
            merged = deed["what"] == "merged"
            told = ask(f"repos/{project}/pulls/{number}" if merged else f"repos/{project}/releases/tags/{number}") or {}
            who = told.get("merged_by" if merged else "author") or {}
            day = str(told.get("merged_at" if merged else "published_at"))[:10]
            said = (str(who.get("login")).lower(), who.get("type"), day)
            if said != (row["person"].lower(), "User", deed["on"]):
                out.append(
                    f"second person of {row['package']}: {deed['page']} was not {deed['what']} by {row['person']}"
                    f" on {deed['on']}; GitHub says {who.get('login') or 'nobody'}, {day}"
                )
    return out
