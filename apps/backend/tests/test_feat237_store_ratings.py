"""The ratings of all agencies through a whole Fetch and the database (FEAT-237 AC-5)."""

import pytest
from stored import Phone, bond_a, d, rated, says

AA, AA_MINUS = "AA", "AA-"


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def named(phone, *ratings):
    return phone.fetch(bond_a("indiabondinfo"), *ratings)


def on_the_form(found):
    return sorted((one.agency, one.rating) for one in found.story.ratings)


def old_app_row(phone, agency, row="9"):
    phone.run(
        "INSERT INTO instrument_rating (id, bond_instrument_id, rating_agency, statement_kind, grade, sent_grade,"
        " first_seen_at, last_seen_at) SELECT ?, id, ?, 'valid', 'AA', 'AA', 1, 1 FROM bond_instrument",
        row * 26,
        agency,
    )


def test_FEAT237_AC5_TC13_the_shown_rating_of_each_agency(phone):
    named(phone, says("nse", rated(AA, "crisil", d(1)), rated(AA, "care", d(10, 11))))
    found = named(
        phone,
        says("nse", rated("AA+", "icra", d(5)), rated("A+", "care", d(12))),
        says("bse", rated("A", "crisil", d(1, 1, 2024))),
    )
    assert on_the_form(found) == [("care", "A+"), ("crisil", AA), ("icra", "AA+")]
    assert len(phone.ratings()) == 5
    history = "SELECT changed_field, old_value, new_value FROM instrument_change"
    assert phone.rows(history) == [("credit_rating", "AA", "A+")], "only the shown grade has a history (CR-046)"


def test_FEAT237_AC5_TC14_a_withdrawn_rating_goes_and_does_not_come_back(phone):
    named(phone, says("nse", rated(AA, "icra", d(1)), rated(AA_MINUS, "crisil", d(1))))
    end = says("icra", ended_ratings=(rated(None, "icra", d(5)),))
    for others in ((end, says("bse", rated(AA, "icra", d(1)))), (says("bse", rated(AA, "icra", d(1))),)):
        found = named(phone, *others)
        assert (found.rating.agency, found.story.ratings) == ("crisil", ())
    assert [row[:2] for row in phone.ratings()] == [("icra", AA), ("crisil", AA_MINUS), ("icra", AA)]


def test_FEAT237_AC5_TC15_the_weaker_of_one_day_and_two_unnamed_agencies(phone):
    found = named(
        phone,
        says("care", rated(AA, "care", d(5))),
        says("nse", rated(AA_MINUS, "care", d(5))),
        says("indiabonds", rated("A", "other", d(5))),
        says("bondcentral", rated("BBB", "other", d(5))),
    )
    assert on_the_form(found) == [("care", AA_MINUS), ("other", "A"), ("other", "BBB")]


def test_FEAT237_AC5_TC37_the_unnamed_agency_of_the_old_app(phone):
    named(phone)
    old_app_row(phone, "other")
    assert named(phone).rating.grade == AA
    for _ in range(2):
        found = named(
            phone,
            says("indiabonds", rated("A", "other", d(5)), rated("A-", "other", d(5))),
            says("bondcentral", rated("BBB", "other", d(5))),
        )
        assert on_the_form(found) == [("other", "A-"), ("other", "BBB")]
    with pytest.raises(Exception, match="UNIQUE"):
        old_app_row(phone, "other", "7")


@pytest.mark.parametrize("on", [d(12), None], ids=["with a day", "without a day"])
@pytest.mark.parametrize("letters", ["AA+", AA_MINUS])
def test_FEAT237_AC5_TC13_a_website_replaces_the_rating_of_the_old_app(phone, on, letters):
    named(phone)
    old_app_row(phone, "care")
    for _ in range(2):
        found = named(phone, says("nse", rated(letters, "care", on)))
        assert (found.rating.grade, found.given_by["rating"], found.story.ratings) == (letters, "nse", ())


def test_FEAT237_edge16_TC15_ten_earlier_ratings_never_show(phone):
    earlier = tuple(rated("A", "care", d(1, month)) for month in range(1, 11))
    found = named(phone, says("nse", rated(AA, "care", d(1, 5)), earlier_ratings=earlier))
    assert (found.rating.grade, found.story.ratings) == (AA, ())
    assert phone.rows("SELECT count(*) FROM instrument_rating WHERE statement_kind = 'earlier'") == [(10,)]
