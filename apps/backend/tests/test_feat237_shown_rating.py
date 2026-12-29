"""The rating of the form, worked out from the stored sentences (FEAT-237 §11, AC-5; FEAT-009 XC-31 (7), XC-42)."""

import datetime as dt
import random
from dataclasses import replace

import pytest
from backend.src.features.sync import evidence
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.grades import weakness
from backend.src.features.sync.joining import Stored, join
from backend.src.features.sync.rules import Rating, SourceFacts
from backend.src.features.watchlist.rules import risk_of
from backend.src.features.watchlist.schemas import lookup_body
from backend.src.features.watchlist.service import Lookup
from evidence_help import answer, care, end, grade, headline, j, look, ms, old_app, other, shown
from stored import ISIN

FUTURE = dt.date(2026, 6, 1)


def says(source, *ratings, ended=(), **more):
    return answer(source, *ratings, ended=ended, **more)


def crisil(letters, on=None):
    return Rating(letters, "crisil", None, on, text=letters)


# The rows of the page: what is newer, what is weaker, what an end covers
@pytest.mark.parametrize(
    ("fetches", "want"),
    [
        ([[says("nse", care("AA", j(1))), says("bse", care("AA+", j(2)))]], "AA+"),
        ([[says("nse", care("AA", j(1))), says("bse", care("A+", j(1)))]], "A+"),
        ([[says("nse", care("AA")), says("bse", care("A+"))]], "A+"),
        ([[says("nse", care("AA", j(1))), says("bse", care("AA(CE)", j(1)))]], "AA(CE)"),
        ([[says("nse", care("AA(SO)", j(1))), says("bse", care("AA", j(1)))]], "AA(SO)"),
        ([[says("nse", care("AA(SO)", j(1))), says("bse", care("AA(CE)", j(1)))]], "AA(CE)"),
        ([[says("nse", care("AA", j(1))), says("bse", care("A+"))]], "AA"),
        ([[says("nse", care("AA", j(1)))], [says("nse", care("AA+"))]], "AA+"),
        ([[says("nse", ended=[end(j(5))])], [says("bse", care("AA", j(2)))]], None),
        ([[says("nse", care("A+", j(5)))], [says("bse", ended=[end()])]], None),
        ([[says("bse", care("AA"))], [says("nse", ended=[end(j(5))])]], None),
        ([[says("nse", care("A+")), says("bse", care("A+"))], [says("nse", care("AA"))]], "A+"),
        ([[says("nse", care("AA-"))], [says("nse", care("AA+")), says("bse", care("AA"))]], "AA"),
        ([[says("nse", ended=[end(j(5))])], [says("bse", care("AA", j(6)))]], "AA"),
        ([[says("nse", ended=[end(j(5))])], [says("bse", care("AA", j(5)))]], None),
        ([[says("nse", ended=[end(j(4))])], [says("bse", care("AA+", j(4))), says("care", care("AAA"))]], "AAA"),
    ],
    ids=[
        "newer day",
        "weaker on one day",
        "weaker without days",
        "CE before plain",
        "SO before plain",
        "CE before SO",
        "a day before none",
        "its own newer answer",
        "kind 1: ended before",
        "kind 2: ended later without a day",
        "kind 3: the rating without a day",
        "kind 4: the careful side",
        "kind 5: nobody says it any more",
        "rated again after the end",
        "ended on the same day",
        "kind 1 beside a rating without a day",
    ],
)
def test_FEAT237_AC6_TC82_the_rating_that_shows(fetches, want):
    assert grade(look(*fetches)[-1]) == want


# An end without a day: it heals and does not flap (the eight rows of the trial)
AA3 = care("AA", j(3))
SAID = [says("nse", AA3), says("bse", AA3)]
OVER = [says("bse", ended=[end()])]
AGAIN = [says("nse", AA3)]


@pytest.mark.parametrize(
    ("fetches", "want"),
    [
        ([SAID, OVER], ["AA", None]),
        ([SAID, [*OVER, *AGAIN]], ["AA", "AA"]),
        ([SAID, OVER, AGAIN], ["AA", None, "AA"]),
        ([SAID, OVER, AGAIN, OVER, OVER], ["AA", None, "AA", "AA", "AA"]),
        ([SAID, OVER, SAID, OVER], ["AA", None, "AA", None]),
        ([[says("nse", AA3), says("bse", care("AA"))], [says("nse", ended=[end(j(4))])]], ["AA", None]),
        (
            [
                [says("nse", AA3), says("bse", care("AA"))],
                [says("nse", ended=[end(j(4))])],
                [says("bse", care("AA"))],
            ],
            ["AA", None, "AA"],
        ),
        ([[says("nse", care("AA"), ended=[end()])], [says("nse", ended=[end()])]], [None, None]),
    ],
    ids=["later", "in one Fetch", "healed", "no flapping", "a new end", "with a day", "healed too", "its own word"],
)
def test_FEAT237_AC6_TC83_an_end_without_a_day_heals_and_does_not_flap(fetches, want):
    assert [grade(one) for one in look(*fetches)] == want


# Unnamed agencies over several websites (the twelve cases of the trial)
def bwr(letters, on=None):
    return other("brickwork", letters, on)


def over(name, on=None):
    return end(on, "other", name)


@pytest.mark.parametrize(
    ("fetches", "stored", "want"),
    [
        ([[says("nse", bwr("AA")), says("bse", bwr("A+"))]], None, [("brickwork", "bse", "A+")]),
        ([[says("nse", bwr("A+", j(1))), says("bse", bwr("AA", j(4)))]], None, [("brickwork", "bse", "AA")]),
        ([[says("nse", bwr("AA", j(1)))], [says("bse", ended=[over("brickwork", j(4))])]], None, []),
        ([[says("nse", bwr("AA"))], [says("bse", ended=[over("brickwork")])]], None, []),
        (
            [[says("nse", bwr("AA"))], [says("bse", ended=[over("brickwork")])], [says("nse", bwr("AA"))]],
            None,
            [("brickwork", "nse", "AA")],
        ),
        ([[says("nse", bwr("AA"))], [says("bse", ended=[over("infomerics")])]], None, [("brickwork", "nse", "AA")]),
        (
            [[says("nse", other(None, "AA")), says("bse", other(None, "A+"))]],
            None,
            [(None, "bse", "A+"), (None, "nse", "AA")],
        ),
        ([[says("nse", other(None, "AA"))], [says("bse", ended=[over(None)])]], None, [(None, "nse", "AA")]),
        ([], bwr("AA"), [("brickwork", None, "AA")]),
        ([[says("bse", ended=[over("brickwork")])]], bwr("AA"), []),
        ([[says("bse", other("infomerics", "A+"))]], bwr("AA"), [("infomerics", "bse", "A+")]),
        ([[says("nse", bwr("AA", j(1))), says("bse", bwr("A+"))]], None, [("brickwork", "nse", "AA")]),
    ],
    ids=[
        "one name, the weaker",
        "the newer day",
        "an end with a day",
        "an end without a day",
        "said again",
        "the end of another name",
        "no name, two websites",
        "an end without a name",
        "old app alone",
        "old app, ended",
        "old app, another agency",
        "a day before none",
    ],
)
def test_FEAT237_AC6_TC84_unnamed_agencies_over_several_websites(fetches, stored, want):
    assert shown(*fetches, stored=[old_app(stored)] if stored else []) == want


@pytest.mark.parametrize("said", [care("A+", j(2)), care("A+")], ids=["with a day", "without a day"])
def test_FEAT237_AC6_TC85_the_rating_of_the_old_app_goes_when_a_website_names_its_agency(said):
    stored = [old_app(care("AAA"))]
    assert [grade(one) for one in look([says("nse", said)], [says("bse", unrated=True)], stored=stored)] == ["A+", "A+"]
    assert grade(look([says("nse", ended=[end()])], stored=stored)[0]) is None
    [found] = look([says("nse", Rating("AA", "crisil", text="AA"))], stored=stored)
    assert (found.rating.agency, [one.agency for one in found.story.ratings]) == ("crisil", ["crisil", "care"])
    assert found.older == ("rating",)


def test_FEAT237_AC6_TC85_a_day_that_has_not_come_counts_as_none_until_it_comes():
    late = care("AAA", FUTURE)
    [found] = look([says("nse", late), says("bse", care("AA", j(2)))])
    assert (found.rating.grade, found.rating.rated_on) == ("AA", j(2))
    assert look([says("nse", late)])[0].rating.rated_on is None
    assert grade(look([says("nse", late), says("bse", care("AA", j(2)))], every_days=3)[-1]) == "AA"
    fetches = [[says("nse", late), says("bse", care("AA", j(2)))]] * 2
    assert [grade(one) for one in look(*fetches, every_days=200)] == ["AA", "AAA"]


def test_FEAT237_AC6_TC85_the_day_of_golden_pi_never_chooses():
    [found] = look([says("goldenpi", care("AAA", j(4))), says("nse", care("AA", j(1)))])
    assert found.rating.grade == "AA"
    [found] = look([says("nse", crisil("AA", j(1))), says("goldenpi", care("A", j(4)))])
    assert [(one.rating, one.rated_on) for one in found.story.ratings] == [("AA", j(1)), ("A", None)]


def test_FEAT237_AC6_TC85_a_short_term_grade_plays_no_part():
    short = care(None, j(4), text="CARE A1+")
    assert look([says("nse", short)])[0].rating is None
    assert grade(look([says("nse", short, care("AA", j(2)))])[0]) == "AA"
    assert [grade(one) for one in look([says("nse", care("AA", j(2)))], [says("nse", short)])] == ["AA", "AA"]


# The order of the form, the confirmed rating and the older facts
def test_FEAT237_AC3_TC86_a_silent_website_changes_neither_the_rating_nor_the_order():
    first = [says("indiabondinfo", crisil("AA", j(1))), says("nse", care("AA-", j(1)))]
    then = [says("nse", care("AA-", j(1)))]
    found = look(first, then)
    assert [(one.rating.agency, one.given_by["rating"], one.older) for one in found] == [
        ("care", "nse", ()),
        ("care", "nse", ("rating",)),
    ]
    assert [[one.agency for one in form.story.ratings] for form in found] == [["care", "crisil"]] * 2


@pytest.mark.parametrize(
    ("again", "older"),
    [
        (care("AA", j(3)), ()),
        (care("AA", j(4)), ()),
        (care("AA"), ()),
        (care("AA", j(2)), ("rating",)),
        (care("AA", FUTURE), ()),
    ],
    ids=["the same", "newer", "no day", "an older day", "a day that has not come"],
)
def test_FEAT237_AC3_TC86_which_word_confirms_a_rating(again, older):
    found = look([says("nse", care("AA", j(3)))], [says("bse", again)])[1]
    assert (found.rating.grade, found.older) == ("AA", older)


def test_FEAT237_AC3_TC86_the_same_grade_of_another_agency_confirms_nothing():
    assert look([says("nse", care("AA"))], [says("bse", crisil("AA"))])[1].older == ("rating",)
    assert look([says("nse", bwr("AA"))], [says("bse", other("infomerics", "AA"))])[1].older == ("rating",)


def test_FEAT237_AC3_TC87_a_shown_unrated_is_older_when_no_website_says_it():
    found = look([says("bse", unrated=True)], [says("bse")], [says("bse", unrated=False)])
    assert [(one.unrated, one.older) for one in found] == [(True, ()), (True, ("rating",)), (None, ())]


# A danger is never hidden (Main, 2026-12-26; FEAT-009 XC-31 (7) and XC-42 (5))
@pytest.mark.parametrize(
    ("answers", "want"),
    [
        ([says("nse", care("AA", j(4))), says("care", care("D"))], "D"),
        ([says("nse", care("AA", j(4))), says("care", care("BB+"))], "BB+"),
        ([says("nse", care("AA", j(4))), says("care", care("BBB-"))], "AA"),
        ([says("nse", care("AA", j(4)), care("D"))], "AA"),
        ([says("nse", care("AA", j(4))), says("care", care("D", j(2)))], "AA"),
        ([says("nse", care("C", j(4))), says("care", care("BB"))], "C"),
        ([says("indiabondinfo", crisil("AA", j(4))), says("nse", care("D", j(1))), says("care", care("D"))], "D"),
        ([says("nse", bwr("AA", j(4))), says("bse", bwr("D"))], "D"),
    ],
    ids=[
        "D without a day",
        "BB+ is low",
        "BBB- is not",
        "the later rating of its own website",
        "D of an older day",
        "the weaker of two low ones",
        "the same grade of an older day",
        "an unnamed agency with its name",
    ],
)
def test_FEAT237_AC6_TC88_a_low_rating_without_a_day_is_not_beaten(answers, want):
    assert grade(look(answers)[0]) == want


@pytest.mark.parametrize(
    ("ratings", "want"),
    [
        ([("D", j(1)), ("AAA", j(4))], "D"),
        ([("D", None), ("AAA", j(4))], "D"),
        ([("BB", j(4)), ("D", j(1))], "D"),
        ([("BB", j(1)), ("D", j(4))], "D"),
        ([("D", j(3)), ("CC", None)], "D"),
        ([("D", None), ("CC", j(3))], "D"),
        ([("D", None), ("CC", None)], "D"),
        ([("A", j(1)), ("AAA", j(4))], "AAA"),
    ],
    ids=[
        "the older one is low",
        "low without a day",
        "two low ones, the older is weaker",
        "two low ones, the newer is weaker",
        "two low ones, the weaker has a day",
        "two low ones, the weaker has no day",
        "two low ones without a day",
        "none is low",
    ],
)
@pytest.mark.parametrize("isin", [ISIN, "IN000000X01"])
def test_FEAT237_AC6_TC88_two_ratings_without_a_name_may_be_two_agencies(ratings, want, isin):
    for order in (ratings, ratings[::-1]):
        said = says("bse", *(other(None, *one) for one in order))
        assert shown([said]) == [(None, "bse", want)]
        facts = join(Stored(SourceFacts("stored", isin), {}), [replace(said, isin=isin)], j(5), ms(0)).answer
        assert facts.rating.grade == want
        assert risk_of(facts, None).level == ("high" if want == "D" else "none")
        body = lookup_body(
            Lookup(ISIN, look([said, says("nse", care("AA", j(4)))])[0], fetched_at=dt.datetime.now(dt.UTC))
        )
        assert {(one["agency"], one["rating"]) for one in body["agencyRatings"]} == {("other", want), ("care", "AA")}


@pytest.mark.parametrize(
    ("low", "raised"),
    [
        (care("D"), care("AA", j(4))),
        (care("D", j(1)), care("AA", j(4))),
        (care("D"), care("AA")),
        (other(None, "D", j(1)), other(None, "AA", j(4))),
        (bwr("D"), bwr("AA", j(4))),
    ],
    ids=["no day, then a day", "two days", "no days", "no name", "an unnamed agency with its name"],
)
def test_FEAT237_AC6_TC88_a_true_raise_from_the_same_website_ends_the_low_grade(low, raised):
    assert [grade(one) for one in look([says("bse", low)], [says("bse", raised)])] == ["D", "AA"]


def test_FEAT237_AC6_TC88_an_end_stops_unrated_until_the_website_says_something_else():
    over_and_unrated = [says("nse", ended=[end()]), says("bse", unrated=True)]
    found = look(over_and_unrated, [says("bse", unrated=True)])
    assert [(one.rating, one.unrated) for one in found] == [(None, None), (None, None)]
    short = care(None, text="CARE A1+")
    assert look(over_and_unrated, [says("nse", short), says("bse", unrated=True)])[1].unrated is True


@pytest.mark.parametrize(
    ("answers", "want"),
    [
        ([says("nse", crisil("AA", j(4))), says("bse", care("BB")), says("care", care("D", j(1)))], "D"),
        ([says("nse", crisil("AA", j(4)), care("C")), says("bse", care("D", j(1)))], "D"),
        ([says("nse", crisil("AA", j(4)), care("C"), care("D", j(1)))], "D"),
        ([says("nse", care("C", j(4))), says("bse", crisil("BB", j(1))), says("care", care("D"))], "D"),
        ([says("nse", crisil("BB", j(4))), says("care", care("D"))], "D"),
        ([says("bondcentral", care("BB+", j(1)), crisil("A", j(4))), says("bse", care("C", j(1)))], "C"),
        ([says("bse", crisil("AA", j(3)), other(None, "BBB-", j(4)), other(None, "BB+", j(1)))], "BB+"),
        ([says("bondcentral", crisil("A", j(1))), says("care", care("AAA", j(4)))], "A"),
    ],
    ids=[
        "BB without a day beside an old D",
        "C without a day beside an old D",
        "two low ones of one website are no raise",
        "D without a day keeps the day of the C",
        "a better low one of another agency",
        "a low one keeps the place of its agency",
        "no name, a newer better one",
        "a newer better one of another agency",
    ],
)
def test_FEAT237_AC6_TC92_a_worse_rating_never_makes_the_bond_look_safer(answers, want):
    assert grade(look(answers)[0]) == want


def on(year, month=1, day=1):
    return dt.date(year, month, day)


@pytest.mark.parametrize(
    ("first", "silent", "added", "want"),
    [
        (
            [says("bondcentral", care("BB", j(1)), other(None, "BBB-", j(4))), says("grip", bwr("CCC", j(3)))],
            [],
            says("bse", other("infomerics", "C", j(1))),
            ("CCC", "C"),
        ),
        (
            [says("indiabondinfo", care("AA"), crisil("AAA", j(4)))],
            [],
            says("care", other("infomerics", "B+", j(1))),
            ("AA", "B+"),
        ),
        (
            [
                says("nsdl", other(None, "AAA", j(4)), bwr("AA-", on(2025, 12, 31))),
                says("cdsl", crisil("A"), crisil("BBB+", on(2025, 12, 31))),
                says("nse", bwr("A")),
            ],
            [],
            says("grip", crisil("BB+", on(2025, 12, 31))),
            ("BBB+", "BB+"),
        ),
        ([says("nse", care("A")), says("bse", crisil("AA"))], [], says("care", care("BBB", on(2020))), ("A", "A")),
        ([says("nse", care("BB")), says("bse", crisil("AA"))], [], says("care", care("D", on(2020))), ("BB", "BB")),
        (
            [says("nse", care("AAA", on(2019))), says("bse", crisil("BBB", on(2019)))],
            [],
            says("care", care("BBB-")),
            ("BBB", "BBB-"),
        ),
    ],
    ids=[
        "E48: an official website is silent",
        "E48: the first agency keeps its AA",
        "E48: one agency on another website",
        "an old rating beside one without a day",
        "an old D beside a BB without a day",
        "only old ratings, then one without a day",
    ],
)
def test_FEAT237_AC6_TC92_a_worse_rating_of_a_later_fetch_never_helps(first, silent, added, want):
    assert (grade(look(first, silent)[-1]), grade(look(first, [added])[-1])) == want


@pytest.mark.parametrize(
    ("answers", "want"),
    [
        ([says("indiabondinfo", crisil("AAA", j(4))), says("grip", care("AA", j(1)))], "care AA"),
        ([says("bse", crisil("AA", j(1))), says("nse", care("AA", j(3)))], "care AA"),
        ([says("bse", crisil("AA")), says("nse", care("AA", j(3)))], "care AA"),
        ([says("nse", care("AA(CE)", j(3))), says("bse", crisil("AA", j(3)))], "care AA(CE)"),
        ([says("nse", crisil("AA", j(3))), says("bse", care("AA", j(3)))], "care AA"),
        ([says("grip", care("D", on(2024, 1, 4))), says("bse", crisil("AAA", j(3)))], "crisil AAA"),
        ([says("grip", care("D", on(2024, 1, 6))), says("bse", crisil("AAA", j(3)))], "care D"),
        ([says("goldenpi", care("BBB", on(2020))), says("bse", crisil("AAA", j(3)))], "care BBB"),
        ([says("grip", care("A", on(2020))), says("bse", crisil("BBB", on(2019)))], "crisil BBB"),
    ],
    ids=[
        "the lowest, whichever website",
        "equal: the newest",
        "equal: a day before none",
        "equal: the spelling with CE",
        "equal: the name of the agency",
        "older than two years",
        "just inside two years",
        "without a day it counts as new",
        "only older ones: the lowest",
    ],
)
def test_FEAT237_AC6_TC94_the_headline_is_the_lowest_of_two_years(answers, want):
    for order in (answers, answers[::-1]):
        [found] = look(order)
        assert f"{found.rating.agency} {found.rating.grade}" == want


GRADES = ["AAA", "AA+", "AA", "A(CE)", "A", "BBB+", "BBB-", "BB+", "BB", "CCC", "C", "D"]
DAYS = [None, None, on(2019), on(2021), on(2024, 1, 3), j(1), j(3), j(5)]
WEBSITES = ["indiabondinfo", "bondcentral", "nsdl", "nse", "bse", "care", "grip", "goldenpi"]
NAMES = [("care", None), ("care", None), ("crisil", None), ("other", None), ("other", "brickwork")]


@pytest.mark.parametrize("seed", range(4))
def test_FEAT237_AC6_TC92_a_worse_rating_never_gives_a_better_headline_in_random_answers(seed):
    """One more rating in the last Fetch, for every grade and order. A website that speaks says its old ratings again:
    another word in place of the old one is a change and no addition. Each 20th case also takes the whole way of a Fetch."""
    pick = random.Random(237 + seed)  # noqa: S311 - made-up answers, no secret

    def rating():
        who, name = pick.choice(NAMES)
        letters = pick.choice(GRADES)
        return Rating(letters, who, rated_on=pick.choice(DAYS), name=name, text=letters)

    def one_fetch():
        found = {name: [rating() for _ in range(pick.choice([1, 1, 2]))] for name in pick.sample(WEBSITES, 3)}
        ends = {name: [end(pick.choice(DAYS), *pick.choice(NAMES))] for name in found if pick.random() < 0.1}
        return found, ends

    def spoken(said, ends):
        return [says(name, *ratings, ended=ends.get(name, ())) for name, ratings in said.items()]

    tried = 0
    while tried < 3000:
        fetches = [one_fetch() for _ in range(pick.choice([1, 2, 3]))]
        before = [spoken(*one) for one in fetches[:-1]]
        said, ends = fetches[-1]
        website, worse = pick.choice(WEBSITES), rating()
        for earlier, _ in fetches[:-1]:
            if website in earlier:
                said[website] = [*said.get(website, []), *earlier[website]]
        now = headline(*before, spoken(said, ends))
        if now is None or weakness(worse.grade) <= weakness(now.grade):
            continue
        tried += 1
        more = [*said.items()]
        pick.shuffle(more)
        last = spoken(dict(more) | {website: [*said.get(website, []), worse]}, ends)
        after = headline(*before, last)
        if tried % 20 == 0:
            whole = [look(*before, one)[-1].rating for one in (spoken(said, ends), last)]
            grades = [[(one.agency, one.grade) for one in pair] for pair in (whole, (now, after))]
            assert grades[0] == grades[1], (before, said, ends, website, worse)
        assert weakness(after.grade) >= weakness(now.grade), (before, said, ends, website, worse, now, after)


@pytest.mark.parametrize("word", ["outlook", "action", "watch", "text"])
def test_FEAT237_AC6_TC94_two_rows_that_differ_in_one_word_have_one_order(word):
    one, two = (Sentence("nse", "valid", replace(care("A+", j(1)), **{word: said}), 1, 1) for said in ("a", "b"))
    assert evidence.shown((one, two), j(9)) == evidence.shown((two, one), j(9))


def test_FEAT237_AC6_TC94_the_order_of_the_websites_changes_nothing():
    pick = random.Random(94)  # noqa: S311 - made-up answers, no secret
    for _ in range(1500):
        answers = [
            says(name, *(Rating(pick.choice(GRADES), who, rated_on=pick.choice(DAYS), name=more, text="x")
                         for who, more in pick.sample(NAMES, 2)))
            for name in pick.sample(WEBSITES, 4)
        ]  # fmt: skip
        mixed = pick.sample(answers, 4)
        one, two = look(answers)[0], look(mixed)[0]
        assert (one.rating, one.story, one.given_by) == (two.rating, two.story, two.given_by)
        silent = look(answers, mixed[:1])[1]
        assert (silent.rating, silent.given_by["rating"]) == (one.rating, one.given_by["rating"])


def named(*fetches):
    found = look(*fetches)[-1]
    body = lookup_body(Lookup(ISIN, found, fetched_at=dt.datetime(2026, 1, 5, tzinfo=dt.UTC)))
    return [(one["agency"], one["rating"], one["agencyName"]) for one in body["agencyRatings"]]


@pytest.mark.parametrize(
    ("fetches", "want"),
    [
        (
            [[says("nse", other("infomerics", "A", j(1)), other("brickwork", "BBB", j(1)))]],
            [("other", "BBB", "brickwork"), ("other", "A", "infomerics")],
        ),
        (
            [[says("nse", care("AA", j(1))), says("bse", other(None, "A", j(1)))]],
            [("other", "A", None), ("care", "AA", None)],
        ),
        (
            [[says("nse", bwr("A", j(1)), care("AA", j(1))), says("bse", bwr("A", j(1)))]],
            [("other", "A", "brickwork"), ("care", "AA", None)],
        ),
        ([[says("nse", bwr("A", j(1)), care("AA", j(1))), says("bse", ended=[over("brickwork", j(2))])]], []),
        (
            [[says("nse", other(None, "A", j(1))), says("bse", other(None, "BBB", j(1)))]],
            [("other", "BBB", None), ("other", "A", None)],
        ),
    ],
    ids=["two names", "no name", "one name on two websites", "an end from another website", "two without a name"],
)
def test_FEAT237_AC6_TC93_the_answer_names_an_agency_without_a_code(fetches, want):
    assert named(*fetches) == want


def test_FEAT237_AC6_TC93_of_21_ratings_the_strongest_is_left_out_and_the_shown_one_never():
    many = [other(f"agency {n:02}", "AAA" if n == 7 else "AA" if n % 2 else "BBB", j(1)) for n in range(20)]
    found = named([says("bondcentral", crisil("AAA", j(1))), says("nse", *many)])
    assert (len(found), found[0]) == (20, ("other", "BBB", "agency 00"))
    assert [grade for _, grade, _ in found].count("AAA") == 1
    assert len([grade for _, grade, _ in found if grade == "BBB"]) == 10
