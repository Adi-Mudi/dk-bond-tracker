"""A part with one owner on its registry counts as made by two when a second person really does the maker's work.

The rows stand in docs/security/supply-chain.json, second_people: package; maker, the one owner on PyPI; maker_at_github,
the name of the same human there, and same_human, how somebody saw that; project, its place on GitHub; person; deeds. A deed
is a pull request of somebody else that this person merged, or a release that this person published, with its day and its
page in the project. Writing code alone is no deed, and a robot is no person. The newest deed is at most 12 months old.
check_supply_chain.py reads the rows in every change; once a day it also asks PyPI and GitHub whether they are true.
"""

import datetime
import re

DEEDS = {
    "merged": re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/([1-9]\d*)"),
    "published": re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/releases/tag/([\w.+-]+)"),
}
LONGEST = datetime.timedelta(days=365)
ROBOT = re.compile(r"\[bot\]$|(^|-)bot$|^(dependabot|github-actions|renovate|copilot)\b", re.IGNORECASE)
PROJECT = re.compile(r"https?://(?:www\.)?github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?(?:[/#?]|$)")
NAMES = ("package", "maker", "maker_at_github", "same_human", "project", "person")


def day_of(text):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def wrong_deed(deed, project, today):
    """What is wrong with one deed, or nothing."""
    what, page, on = deed.get("what"), str(deed.get("page")), day_of(deed.get("on"))
    if what not in DEEDS:
        return f'"{what}" is no deed of a maker; only {" or ".join(DEEDS)} counts'
    if not DEEDS[what].fullmatch(page):
        return f"{page} is no page of GitHub that shows what this person {what}"
    if DEEDS[what].fullmatch(page)[1].lower() != project.lower():
        return f"{page} is a deed in another project than {project}"
    if on is None or on > today:
        return f"{deed.get('on')} is no day that has been"
    return None


def wrong_row(row, today):
    names = [row.get(name) for name in NAMES]
    if not all(isinstance(name, str) and name and name == name.strip() for name in names):
        return [f"the row needs {', '.join(NAMES)}, each without a blank around it"]
    _, maker, at_github, _, project, person = names
    if person.lower() in (maker.lower(), at_github.lower()):
        return [f"{person} is the owner, not a second person"]
    if ROBOT.search(person):
        return [f"{person} is a robot"]
    deeds = row.get("deeds") or []
    found = [wrong for deed in deeds if (wrong := wrong_deed(deed, project, today))]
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


def untrue(rows, ask, registry):
    """What PyPI and GitHub do not know like this. Both give the answer for an address or a package, or None."""
    return [
        f"second person of {row['package']}: {one}"
        for row in rows
        for one in [
            *untrue_maker(row, ask, registry(row["package"]) or {}),
            *filter(None, (untrue_deed(row, deed, ask) for deed in row["deeds"])),
        ]
    ]


def untrue_maker(row, ask, known):
    ownership = known.get("ownership") or {}
    owners = {one["user"] for one in ownership.get("roles") or []}
    if owners != {row["maker"]}:
        yield f"PyPI names the owner {', '.join(sorted(owners)) or 'nobody'}, the row {row['maker']}"
    info = known.get("info") or {}
    pages = [*(info.get("project_urls") or {}).values(), info.get("home_page") or ""]
    named = {found[1] for page in pages if (found := PROJECT.match(page))}
    # A project that moved answers under its old name too, with its new one inside.
    now = (ask(f"repos/{row['project']}") or {}).get("full_name")
    if now is None or now not in {(ask(f"repos/{name}") or {}).get("full_name") for name in sorted(named)}:
        yield f"PyPI does not name the project {row['project']}, but {', '.join(sorted(named)) or 'none'}"


def untrue_deed(row, deed, ask):
    project, number = DEEDS[deed["what"]].fullmatch(deed["page"]).groups()
    merged = deed["what"] == "merged"
    told = ask(f"repos/{project}/pulls/{number}" if merged else f"repos/{project}/releases/tags/{number}") or {}
    who = told.get("merged_by" if merged else "author") or {}
    day = str(told.get("merged_at" if merged else "published_at"))[:10]
    person = row["person"].lower()
    if (str(who.get("login")).lower(), who.get("type"), day) != (person, "User", deed["on"]):
        return (
            f"{deed['page']} was not {deed['what']} by {row['person']} on {deed['on']};"
            f" GitHub says {who.get('login') or 'nobody'}, {day}"
        )
    if merged and str((told.get("user") or {}).get("login")).lower() in (person, "none"):
        return f"{deed['page']} is the own work of {row['person']}: only the work of somebody else counts"
    return None
