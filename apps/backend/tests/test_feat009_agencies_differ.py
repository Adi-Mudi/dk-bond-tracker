import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.features.sync.rules import Rating, SourceFacts, merge
from backend.src.features.watchlist.schemas import lookup_body
from backend.src.features.watchlist.service import Lookup

ISIN = "INE002A07809"
TODAY = dt.date(2026, 12, 25)
NEW, YEAR_OLD, TOO_OLD = dt.date(2026, 9, 1), dt.date(2025, 8, 13), dt.date(2024, 12, 24)


def said(source, agency, grade, on=NEW):
    return SourceFacts(source, isin=ISIN, ratings=(Rating(grade, agency, None, on),))


def shown(*answers):
    found = merge(ISIN, answers, TODAY)
    return [(one.agency, one.grade) for one in found.differing]


def test_FEAT009_XC41_TC162_two_different_ratings_are_named_the_shown_one_first():
    first, second = said("bondcentral", "crisil", "AA"), said("care", "care", "A+")
    assert shown(first, second) == [("crisil", "AA"), ("care", "A+")]
    assert merge(ISIN, [first, second], TODAY).rating.grade == "AA"


def test_FEAT009_XC41_TC162_an_agency_that_agrees_is_named_too():
    answers = said("bondcentral", "crisil", "AA"), said("care", "care", "A+"), said("icra", "icra", "AA", YEAR_OLD)
    assert shown(*answers) == [("crisil", "AA"), ("care", "A+"), ("icra", "AA")]


def test_FEAT009_XC41_TC162_a_low_grade_is_shown_first_and_the_good_one_named():
    assert shown(said("bondcentral", "crisil", "AA"), said("care", "care", "D")) == [("care", "D"), ("crisil", "AA")]


@pytest.mark.parametrize(
    "second",
    [
        said("care", "care", "AA"),
        said("care", "care", "AA(CE)"),
        said("nse", "crisil", "A+", YEAR_OLD),
        said("care", "care", "A+", TOO_OLD),
        said("grip", "care", "A+", None),
        said("ezbond", "care", "A+", TOO_OLD),
        said("goldenpi", "care", "A+", None),
        SourceFacts("nsdl", isin=ISIN),
        SourceFacts("care", ratings=(Rating("A+", "care", None, NEW),)),
    ],
)
def test_FEAT009_XC41_TC163_no_false_alarm(second):
    assert shown(said("bondcentral", "crisil", "AA"), second) == []


def test_FEAT009_XC41_TC163_the_newest_rating_of_the_other_agency_counts():
    old, new = said("nse", "care", "A+", YEAR_OLD), said("care", "care", "AA")
    assert shown(said("bondcentral", "crisil", "AA"), old, new) == []


def test_FEAT009_XC41_TC163_exactly_two_years_still_count():
    two_years = said("care", "care", "A+", TODAY - dt.timedelta(days=730))
    assert shown(said("bondcentral", "crisil", "AA"), two_years) == [("crisil", "AA"), ("care", "A+")]


def test_FEAT009_XC41_TC163_two_agencies_without_a_name_are_not_compared():
    assert shown(said("bondcentral", "other", "C"), said("ezbond", "other", "BBB", dt.date(2026, 2, 18))) == []


def test_FEAT009_XC41_TC163_no_rating_no_line():
    assert shown(SourceFacts("bondcentral", isin=ISIN, unrated=True)) == []


def test_FEAT009_XC41_TC162_the_answer_of_the_engine_holds_both_ratings():
    found = merge(ISIN, [said("bondcentral", "crisil", "AA"), said("care", "care", "A+")], TODAY)
    body = lookup_body(Lookup(ISIN, found, fetched_at=dt.datetime(2026, 12, 25, tzinfo=dt.UTC)))
    assert (body["rating"], body["agency"]) == ("AA", "crisil")
    assert body["agencyRatings"] == [{"agency": "crisil", "rating": "AA"}, {"agency": "care", "rating": "A+"}]


def test_FEAT009_XC41_TC163_an_unnamed_agency_is_compared_with_a_named_one():
    assert shown(said("bondcentral", "crisil", "AA"), said("nse", "other", "BBB")) == [
        ("crisil", "AA"),
        ("other", "BBB"),
    ]


def test_FEAT009_XC41_TC163_an_old_shown_rating_is_named_beside_a_new_one():
    old = said("bondcentral", "crisil", "AAA", TOO_OLD)
    assert shown(old, said("nse", "care", "AA")) == [("crisil", "AAA"), ("care", "AA")]
