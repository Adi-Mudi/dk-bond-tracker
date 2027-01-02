"""The first list after a start asks every bond "is it in Danger?". A bond whose rating never changed is told without the
whole calculation, and the answer is always the one of the whole calculation (FEAT-236 XC-10, AF-09)."""

import datetime as dt
import random

import pytest
from backend.src.features.sync import rating_story
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.rating_story import in_danger, worked_out_danger
from backend.src.features.sync.rules import Rating
from stored import INDIA, d

TODAY = dt.date(2026, 12, 29)
SEED, BONDS = 236, 6_000
AGENCIES = (("care", None), ("crisil", None), ("other", None), ("other", "Brickwork"))
WEBSITES = (None, "nse", "care", "goldenpi")
# Few grades for one bond, so that many histories have only one; (CE) and (SO) are the same grade in another spelling.
SPELLINGS = (
    ("AA",),
    ("AA", "AA(CE)"),
    ("A(SO)", "A"),
    ("AA", "AA-"),
    ("AAA", "AA", "AA"),
    ("BBB-", "D"),
    (None,),
    ("A", None),
)
ACTIONS = (None, None, None, None, None, "Reaffirmed", "Downgraded", "Rating downgrade")


def at(day):
    return int(dt.datetime.combine(day, dt.time(9), INDIA).timestamp() * 1000)


def said(grade, on, agency="care", *, site="nse", kind="valid", **more):
    return Sentence(site, kind, Rating(grade, agency, rated_on=on, **more), at(d(20)), at(d(20)))


@pytest.fixture
def worked_out(monkeypatch):
    """Every agency whose moves are read from the beginning."""
    asked, read = [], rating_story.read_moves
    monkeypatch.setattr(rating_story, "read_moves", lambda rows: asked.append(rows) or read(rows))
    return asked


def invented(chance):
    grades, days = chance.choice(SPELLINGS), [TODAY - dt.timedelta(chance.randrange(900)) for _ in range(3)]
    rows = []
    for _ in range(chance.choice((1, 2, 3, 4, 6, 9, 20, 21, 30))):
        first = chance.choice(days)  # often the same day
        agency, name = chance.choice(AGENCIES[: chance.choice((1, 1, 4))])
        kind, on = chance.choice(("valid", "valid", "earlier", "ended")), chance.choice((None, first, *days))
        rating = Rating(
            chance.choice(grades), agency, None, on, name, chance.choice(ACTIONS[: chance.choice((6, 6, 8))])
        )
        last = min(TODAY, first + dt.timedelta(chance.randrange(200)))
        rows.append(Sentence(chance.choice(WEBSITES), kind, rating, at(first), at(last)))
    return rows


def test_FEAT236_XC10_TC54_the_quick_answer_is_the_one_of_the_whole_calculation(worked_out):
    chance, quick, danger = random.Random(SEED), 0, 0  # noqa: S311 - invented ratings, no secret
    for number in range(BONDS):
        rows = invented(chance)
        worked_out.clear()
        answer = in_danger(rows, TODAY)
        quick += not worked_out
        danger += answer
        assert answer == worked_out_danger(rows, TODAY), f"seed {SEED}, bond {number}: {rows}"
    assert min(quick - BONDS / 4, danger, BONDS - quick, BONDS - danger) > BONDS / 10, f"seed {SEED}: {quick} {danger}"


@pytest.mark.parametrize(
    ("rows", "danger"),
    [
        ([said("AA", d(1, 1), kind="earlier"), said("AA", d(1, 11)), said("AA(CE)", d(1, 11), site="care")], False),
        ([said("AA", d(1, 1), kind="earlier"), said("AA", d(1, 11)), said(None, d(1, 12), kind="ended")], False),
        ([said("AA", d(1, 11), agency) for agency in ("care", "icra", "crisil")], False),
        ([said("AA", d(1, 11), "care"), said("A", d(1, 11), "icra")], False),
        ([said(None, d(1, 11))], False),
        ([said("AA", d(1, 11), "other", name=f"Agency {number}") for number in range(30)], False),
        # one grade only, and still a fall: the agency itself writes "downgraded"
        ([said("AA", d(1, 11), action="Downgraded")], True),
    ],
    ids=["said again", "withdrawn", "agencies agree", "agencies differ", "no rating", "30 agencies", "the word"],
)
def test_FEAT236_XC10_TC55_a_rating_that_never_changed_is_not_worked_out(worked_out, rows, danger):
    assert in_danger(rows, TODAY) is danger
    assert bool(worked_out) is danger
