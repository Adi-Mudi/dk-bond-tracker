import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.features.sync.rules import Rating, SourceFacts
from backend.src.features.watchlist.schemas import lookup_body
from backend.src.features.watchlist.service import Lookup
from stored import first_fetch

ISIN = "INE002A07809"
TODAY = dt.date(2026, 12, 25)
NEW, YEAR_OLD, TOO_OLD = dt.date(2026, 9, 1), dt.date(2025, 8, 13), dt.date(2024, 12, 24)


def said(source, agency, grade, on=NEW):
    return SourceFacts(source, isin=ISIN, ratings=(Rating(grade, agency, None, on),))


def shown(*answers):
    found = first_fetch(ISIN, answers, TODAY)
    return [(one.agency, one.rating) for one in found.story.ratings]


def differ(*answers):
    return first_fetch(ISIN, answers, TODAY).story.differ


def test_FEAT009_XC41_TC162_two_different_ratings_of_one_day_the_lowest_first():
    first, second = said("bondcentral", "crisil", "AA"), said("care", "care", "A+")
    assert shown(first, second) == [("care", "A+"), ("crisil", "AA")]
    assert differ(first, second)
    assert first_fetch(ISIN, [first, second], TODAY).rating.grade == "A+"


def test_FEAT009_XC41_TC162_an_agency_that_agrees_is_named_too():
    answers = said("bondcentral", "crisil", "AA"), said("care", "care", "A+"), said("icra", "icra", "AA", YEAR_OLD)
    assert shown(*answers) == [("care", "A+"), ("crisil", "AA"), ("icra", "AA")]


def test_FEAT009_XC41_TC162_a_low_grade_is_shown_first_and_the_good_one_named():
    assert shown(said("bondcentral", "crisil", "AA"), said("care", "care", "D")) == [("care", "D"), ("crisil", "AA")]


@pytest.mark.parametrize(
    "second",
    [
        said("care", "care", "AA"),
        said("care", "care", "AA(CE)"),
        said("nse", "crisil", "A+", YEAR_OLD),
        said("care", "care", "A+", TOO_OLD),
        said("ezbond", "care", "A+", TOO_OLD),
        SourceFacts("nsdl", isin=ISIN),
        SourceFacts("care", ratings=(Rating("A+", "care", None, NEW),)),
    ],
)
def test_FEAT009_XC41_TC163_no_false_alarm(second):
    first = said("bondcentral", "crisil", "AA")
    assert not differ(first, second)
    others = [(one.agency, one.grade) for one in second.ratings if one.agency != "crisil" and second.isin]
    assert shown(first, second) == ([("crisil", "AA"), *others] if others and second.ratings[0].rated_on != NEW else
                                    [*sorted(others), ("crisil", "AA")] if others else [])  # fmt: skip


@pytest.mark.parametrize("seller", ["grip", "ezbond", "goldenpi"])
def test_FEAT009_XC41_TC163_a_rating_of_a_seller_without_a_day_counts_as_new(seller):
    low, good = said(seller, "care", "A+", None), said(seller, "care", "AAA", None)
    first = said("bondcentral", "crisil", "AA")
    assert shown(first, low) == [("crisil", "AA"), ("care", "A+")] and differ(first, low)
    assert shown(first, good) == [("crisil", "AA"), ("care", "AAA")] and differ(first, good)


def test_FEAT009_XC41_TC163_the_newest_rating_of_the_other_agency_counts():
    old, new = said("nse", "care", "A+", YEAR_OLD), said("care", "care", "AA")
    answers = said("bondcentral", "crisil", "AA"), old, new
    assert shown(*answers) == [("care", "AA"), ("crisil", "AA")]
    assert not differ(*answers)


def test_FEAT009_XC41_TC163_exactly_two_years_still_count():
    two_years = said("care", "care", "A+", TODAY - dt.timedelta(days=730))
    first = said("bondcentral", "crisil", "AA")
    assert shown(first, two_years) == [("crisil", "AA"), ("care", "A+")]
    assert differ(first, two_years)
    assert not differ(first, said("care", "care", "A+", TODAY - dt.timedelta(days=731)))


def test_FEAT009_XC41_TC163_two_agencies_without_a_name_are_two_agencies():
    assert shown(said("bondcentral", "other", "C"), said("ezbond", "other", "BBB", dt.date(2026, 2, 18))) == [
        ("other", "C"),
        ("other", "BBB"),
    ]


@pytest.mark.parametrize("letters", ["BB+", "BB(CE)", "C", "D"])
def test_FEAT009_XC41_TC163_an_old_low_rating_stands_in_the_line_after_the_new_ones(letters):
    new, old = said("bondcentral", "crisil", "AAA"), said("care", "care", letters, TOO_OLD)
    third = said("icra", "icra", "A")
    for answers in ((new, old), (old, new)):
        assert shown(*answers) == [("crisil", "AAA"), ("care", letters)]
        assert first_fetch(ISIN, answers, TODAY).rating.agency == "crisil"
    assert shown(old, new, third) == [("icra", "A"), ("crisil", "AAA"), ("care", letters)]
    assert not differ(new, old)


def test_FEAT009_XC41_TC163_an_old_rating_is_named_with_its_day():
    new = said("bondcentral", "crisil", "AAA")
    assert shown(new, said("care", "care", "BBB-", TOO_OLD)) == [("crisil", "AAA"), ("care", "BBB-")]
    assert shown(new, said("care", "care", "BBB-", TOO_OLD), said("icra", "icra", "D", TOO_OLD)) == [
        ("crisil", "AAA"),
        ("icra", "D"),
        ("care", "BBB-"),
    ]


def test_FEAT009_XC41_TC163_an_old_low_rating_goes_only_when_a_later_one_of_its_agency_is_known():
    old = said("care", "care", "D", TOO_OLD)
    assert shown(old, said("nse", "care", "AAA")) == []
    assert shown(old, said("nse", "care", "AAA", None)) == [("care", "D"), ("care", "AAA")]
    both = (Rating("AAA", "other", None, NEW), Rating("D", "other", None, TOO_OLD))
    assert shown(SourceFacts("bse", isin=ISIN, ratings=both)) == [("other", "AAA"), ("other", "D")]


def test_FEAT009_XC41_TC163_only_old_ratings_are_named_the_lowest_first():
    first, second = said("nse", "crisil", "D", TOO_OLD), said("care", "care", "BB", TOO_OLD)
    assert shown(first, second, said("icra", "icra", "AA", TOO_OLD)) == [
        ("crisil", "D"),
        ("care", "BB"),
        ("icra", "AA"),
    ]


def test_FEAT009_XC41_TC163_no_rating_no_line():
    assert shown(SourceFacts("bondcentral", isin=ISIN, unrated=True)) == []


def test_FEAT009_XC41_TC162_the_answer_of_the_engine_holds_both_ratings():
    found = first_fetch(ISIN, [said("bondcentral", "crisil", "AA"), said("care", "care", "A+")], TODAY)
    body = lookup_body(Lookup(ISIN, found, fetched_at=dt.datetime(2026, 12, 25, tzinfo=dt.UTC)))
    assert (body["rating"], body["agency"]) == ("A+", "care")
    assert body["agencyRatings"] == [
        {"agency": "care", "agencyName": None, "rating": "A+", "ratedOn": "2026-09-01"}
        | {"source": "care", "saidOn": "2026-12-25"},
        {"agency": "crisil", "agencyName": None, "rating": "AA", "ratedOn": "2026-09-01"}
        | {"source": "bondcentral", "saidOn": "2026-12-25"},
    ]


def test_FEAT009_XC41_TC163_an_unnamed_agency_is_compared_with_a_named_one():
    assert shown(said("bondcentral", "crisil", "AA"), said("nse", "other", "BBB")) == [
        ("other", "BBB"),
        ("crisil", "AA"),
    ]


def test_FEAT009_XC41_TC163_an_older_rating_does_not_show_beside_a_new_one():
    old = said("bondcentral", "crisil", "AAA", TOO_OLD)
    new = said("nse", "care", "AA")
    assert shown(old, new) == [("care", "AA"), ("crisil", "AAA")]
    assert not differ(old, new)
    assert first_fetch(ISIN, [old, new], TODAY).rating.agency == "care"
