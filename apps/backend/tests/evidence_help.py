"""Short words for the tests of the rating sentences (FEAT-237 §11)."""

import datetime as dt

from backend.src.features.sync import evidence, joining, repository
from backend.src.features.sync.rules import Rating, SourceFacts
from stored import INDIA, ISIN

COLUMNS = (
    "s.source_code, r.rating_agency, r.agency_name, r.statement_kind, r.grade, r.sent_grade, r.outlook,"
    " r.rating_action, r.rating_watch, r.rated_on, r.first_seen_at, r.last_seen_at"
)
START = dt.datetime(2026, 1, 5, 12, tzinfo=INDIA)
LISTS = {"valid": "ratings", "earlier": "earlier_ratings", "ended": "ended_ratings"}


def j(day):
    return dt.date(2026, 1, day)


def ms(days):
    return int((START + dt.timedelta(days=days)).timestamp() * 1000)


def care(grade, on=None, **more):
    return Rating(grade, "care", rated_on=on, **({"text": grade} | more))


def other(name, grade, on=None):
    return Rating(grade, "other", rated_on=on, name=name, text=grade)


def end(on=None, agency="care", name=None):
    return Rating(None, agency, rated_on=on, name=name)


def answer(source, *valid, ended=(), earlier=(), **facts):
    return SourceFacts(source, ISIN, ratings=valid, ended_ratings=tuple(ended), earlier_ratings=tuple(earlier), **facts)


def look(*fetches, stored=(), every_days=3):
    """The answers of the form after each Fetch, without a database; each Fetch is a list of answers."""
    before, found = joining.Stored(SourceFacts("stored", ISIN), {}, ratings=tuple(stored)), []
    for n, answers in enumerate(fetches):
        now = ms(n * every_days)
        joined = joining.join(before, answers, dt.date(2026, 1, 5) + dt.timedelta(n * every_days), now)
        before = joining.Stored(joined.facts, joined.sources, joined.unrated, True, joined.heard.rows)
        found.append(joined.answer)
    return found


def headline(*fetches, every_days=3):
    """The rating of the form after the last Fetch of `look`, as stored: no story and no other facts."""
    rows = ()
    for n, answers in enumerate(fetches):
        rows = evidence.hear(rows, answers, ms(n * every_days)).rows
    ratings = evidence.shown(rows, dt.date(2026, 1, 5) + dt.timedelta((len(fetches) - 1) * every_days))
    return ratings[0].rating if ratings else None


def grade(answer_of_form):
    return answer_of_form.rating.grade if answer_of_form.rating else None


def shown(*fetches, stored=()):
    """Each agency with the grade that shows after the last Fetch, by its raw name."""
    before = tuple(stored)
    for n, answers in enumerate(fetches):
        before = evidence.hear(before, answers, ms(n)).rows
    return [
        (one.rating.name, one.source, one.rating.grade)
        for one in evidence.shown(before, dt.date(2026, 1, 5) + dt.timedelta(len(fetches)))
    ]


def old_app(rating):
    return evidence.Sentence(None, "valid", rating, 1, 1)


def table(phone):
    return phone.rows(
        f"SELECT {COLUMNS} FROM instrument_rating r LEFT JOIN data_source s ON s.id = r.data_source_id"  # noqa: S608 - names of this file
        " ORDER BY r.rowid"
    )


def said_at(phone, stamp):
    """What each website said in the Fetch of this time, rebuilt from the table (the main promise of FEAT-237 §11)."""
    found = {}
    for source, *sentence, first, last in table(phone):
        if source and first <= stamp <= last:
            found.setdefault(source, set()).add(tuple(sentence))
    return found


def as_said(one):
    """The sentences of an answer in the order of COLUMNS."""
    return {
        (r.agency, r.name, kind, r.grade, r.text, r.outlook, r.action, r.watch, repository.as_column(r.rated_on))
        for kind, name in LISTS.items()
        for r in getattr(one, name)
    }
