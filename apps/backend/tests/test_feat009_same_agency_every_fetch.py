"""The phone test found both: another agency from one Fetch to the next (issue 525), and one agency under four
spellings (issue 536). Asked as the app asks: the running engine, two Fetches, its own database."""

import datetime as dt
import itertools

import pytest
from backend.src.features.sync.gateways.rating_rows import Said, rating_row
from backend.src.features.sync.rules import SourceFailed
from stored import d, whole_bond

SPELLINGS = {  # as the websites wrote it in the saved answers, and the short one
    "grip": "Infomerics",
    "bondcentral": "Infomerics Valuation and Rating Pvt. Ltd",
    "nse": "Infomerics Valuation and Ratings Private Limited",
    "indiabondinfo": "INFOMERICS VALUATION AND RATING LIMITED",
}


def rated(name, grade, on=None):
    return rating_row(Said(grade, name, on=on))[1]


def box(answer):
    """What the form shows: the two boxes, and the line that names every agency."""
    body = answer.json
    line = [(one["agency"], one["agencyName"], one["rating"], one["ratedOn"]) for one in body["agencyRatings"]]
    return body["rating"], body["agency"], body["agencyName"], line


CRISIL, ICRA = d(24, 7), d(18, 12)
STATE_BANK = {  # INE062A08413 on 2026-12-26, then the two other ways it can be
    "the newest one stays": (("AA+", CRISIL), ("AA+", ICRA), ("AA+", "icra")),
    "the weakest one stays": (("AA", CRISIL), ("AA+", ICRA), ("AA", "crisil")),
    "the newest one is the silent one": (("AA+", ICRA), ("AA+", CRISIL), ("AA+", "crisil")),
}


@pytest.mark.parametrize("silent", ["indiabonds", "nse"])
@pytest.mark.parametrize(
    "failure", [SourceFailed("blocked"), SourceFailed("timeout"), None], ids=["blocked", "late", "empty"]
)
@pytest.mark.parametrize("case", STATE_BANK)
def test_FEAT009_XC39_TC157_the_agency_stays_when_a_website_is_silent(engine, case, failure, silent):
    (crisil, on), (icra, day), want = STATE_BANK[case]
    answers = {
        "indiabonds": whole_bond("indiabonds", rated("CRISIL Ratings", crisil, on)),
        "nse": whole_bond("nse", rated("ICRA Limited", icra, day)),
    }
    first = box(engine.fetch(*answers.values()))
    assert (first[0], first[1], len(first[3])) == (*want, 2)
    for _ in range(2):  # silent, and silent again: it is left alone for a day
        engine.phone.now += dt.timedelta(minutes=5)
        engine.answers[silent] = failure
        assert box(engine.fetch()) == first


@pytest.mark.parametrize("late", ["indiabonds", "nse"])
def test_FEAT009_XC39_TC157_the_first_answer_does_not_choose_the_agency(engine, late):
    """One website only at the first Fetch, both at the second: the same as both at once."""
    answers = {
        "indiabonds": whole_bond("indiabonds", rated("CRISIL Ratings", "AA+", CRISIL)),
        "nse": whole_bond("nse", rated("ICRA Limited", "AA+", ICRA)),
    }
    engine.fetch(*(one for code, one in answers.items() if code != late))
    engine.phone.now += dt.timedelta(minutes=5)
    rating, agency, _, line = box(engine.fetch(*answers.values()))
    assert (rating, agency, [one[0] for one in line]) == ("AA+", "icra", ["icra", "crisil"])


def test_FEAT237_AC6_TC84_four_spellings_are_one_agency_and_stand_once(engine):
    """Beside CRISIL, because the line of all agencies comes only with a second one."""
    said = [whole_bond(site, rated(name, "A", d(1))) for site, name in SPELLINGS.items()]
    found = box(engine.fetch(*said, whole_bond("indiabonds", rated("CRISIL", "AA", d(1)))))
    day = d(1).isoformat()
    assert found == ("A", "other", "infomerics", [("other", "infomerics", "A", day), ("crisil", None, "AA", day)])


@pytest.mark.parametrize(("valid", "ended"), list(itertools.permutations(SPELLINGS, 2)))
def test_FEAT237_AC6_TC84_a_withdrawal_under_one_spelling_ends_every_other_one(engine, valid, ended):
    shown = whole_bond(valid, rated(SPELLINGS[valid], "A", d(1)))
    assert box(engine.fetch(shown))[:3] == ("A", "other", "infomerics")
    engine.phone.now += dt.timedelta(days=1)
    over = whole_bond(ended, ended_ratings=(rated(SPELLINGS[ended], "A", d(2)),))
    for _ in range(2):  # in the Fetch that hears of it, and after it with that website silent
        assert box(engine.fetch(shown, over)) == (None, None, None, [])
        engine.phone.now += dt.timedelta(minutes=5)
        engine.answers[ended] = SourceFailed("timeout")
        assert box(engine.fetch()) == (None, None, None, [])


def test_FEAT237_AC6_TC84_the_withdrawal_ends_no_other_agency(engine):
    """Both have no code of their own, so both are "other": only the name tells them apart."""
    names = rated("Brickwork Ratings", "AA", d(1)), rated(SPELLINGS["grip"], "A", d(1))
    over = whole_bond("nse", ended_ratings=(rated(SPELLINGS["nse"], "A", d(2)),))
    engine.phone.now += dt.timedelta(days=3)
    assert box(engine.fetch(whole_bond("grip", *names), over))[:3] == ("AA", "other", "brickwork")
