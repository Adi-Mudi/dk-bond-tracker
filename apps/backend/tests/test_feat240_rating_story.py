"""The messages under Rating: signals, history, list and watch (FEAT-240 XC-21 to XC-28)."""

import datetime as dt
import json
import random
import sys
import time
from dataclasses import replace

import pytest
from backend.src.features.sync import rating_story
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.gateways.rating_rows import Said, rating_row
from backend.src.features.sync.rules import Rating
from backend.src.features.watchlist.schemas import rating_messages
from sources import SAMPLES
from stored import INDIA, Phone, bond_a, rated, says

TODAY = dt.date(2026, 12, 26)
START = dt.date(2019, 10, 1)
SEEN = int(dt.datetime(2026, 12, 20, 12, tzinfo=INDIA).timestamp() * 1000)
DAY_MS = 86_400_000
HISTORIES = json.loads((SAMPLES / "rating_histories.json").read_text(encoding="utf-8"))


def m(month, year, day=1):
    return dt.date(year, month, day)


def said(grade, on=None, agency="care", *, site="nse", seen=0, **more):
    at, kind = SEEN + seen * DAY_MS, more.pop("kind", "valid")
    return Sentence(site, kind, Rating(grade, agency, rated_on=on, text=grade, **more), at, at)


def past(agency, *steps, **more):
    """The dated ratings of one agency from one website: the last one is valid, the others are earlier ones."""
    kinds = ["earlier"] * (len(steps) - 1) + ["valid"]
    return [said(grade, on, agency, kind=kind, **more) for (grade, on), kind in zip(steps, kinds, strict=True)]


def tell(*rows, start=START, today=TODAY):
    return rating_story.tell(rows, start, today)


def box(story):
    return [
        (one.agency, one.word, one.before, one.to, one.on, one.first and (one.first.rating, one.first.on))
        for one in story.signals
    ]


def window(story, n=0):
    return [(one.rating, one.on, one.step) for one in story.history[n].changes]


AA_PLUS, AA, AA_MINUS = ("AA+", m(10, 2019)), ("AA", m(10, 2020)), ("AA-", m(3, 2022))
ROW_1 = past("care", AA_PLUS, AA, AA_MINUS, ("AA", m(1, 2026)))
ROW_2 = past("care", AA_PLUS, AA, ("AA-", m(10, 2026)))


@pytest.mark.parametrize(
    ("rows", "want"),
    [
        (ROW_1, ("belowFirst", "AA-", "AA", m(1, 2026), AA_PLUS)),
        (ROW_2, ("lowered", "AA", "AA-", m(10, 2026), AA_PLUS)),
        (
            past("care", ("AA", m(10, 2019)), ("AA+", m(10, 2020)), ("AA", m(10, 2026))),
            ("lowered", "AA+", "AA", m(10, 2026), ("AA", m(10, 2019))),
        ),
        (
            past("care", ("AA", m(10, 2019)), ("AA-", m(10, 2020)), ("AA", m(1, 2026))),
            ("raised", "AA-", "AA", m(1, 2026), ("AA", m(10, 2019))),
        ),
        (
            past("care", ("AA", m(10, 2019)), ("AA-", m(10, 2020)), ("AA", m(3, 2023)), ("AA+", m(1, 2026))),
            ("raised", "AA", "AA+", m(1, 2026), ("AA", m(10, 2019))),
        ),
        (
            past("care", ("AA", m(10, 2019)), ("AA-", m(10, 2020)), ("AA", m(2, 2023)), ("AA-", m(10, 2026))),
            ("lowered", "AA", "AA-", m(10, 2026), ("AA", m(10, 2019))),
        ),
        ([said("AA"), said("AA-", seen=3)], ("lowered", "AA", "AA-", None, ("AA", None))),
        ([said("A", m(10, 2018), action="Downgrade")], ("lowered", None, "A", m(10, 2018), None)),
    ],
    ids=["row 1", "row 2", "row 3", "row 4", "row 5", "row 6", "row 9", "row 10"],
)
def test_FEAT240_XC21_TC83_the_box_of_each_row(rows, want):
    assert box(tell(*rows)) == [("care", *want)]


def test_FEAT240_XC21_TC71_two_agencies_the_newest_change_first():
    icra = past("icra", AA_PLUS, AA_MINUS, ("AA", m(1, 2026)))
    assert [(one[0], one[1]) for one in box(tell(*icra, *ROW_2))] == [("care", "lowered"), ("icra", "belowFirst")]
    assert [(one[0], one[1]) for one in box(tell(*icra, *ROW_1))] == [("care", "belowFirst"), ("icra", "belowFirst")]


def test_FEAT240_XC21_TC73_on_one_day_the_lowest_rating_first_and_without_a_day_last():
    low = past("icra", ("A", m(10, 2019)), ("BBB", m(10, 2026)))
    undated = [said("AA", agency="crisil"), said("BB", agency="crisil", seen=3)]
    assert [one[0] for one in box(tell(*undated, *ROW_2, *low))] == ["icra", "care", "crisil"]


@pytest.mark.parametrize("case", HISTORIES, ids=[f"{n} {case['name']}" for n, case in enumerate(HISTORIES)])
def test_FEAT240_XC25_TC83_the_cases_of_the_evidence(case):
    rows = [
        Sentence(
            site or None,
            kind,
            Rating(grade, "care", None, dt.date.fromisoformat(on) if on else None, None, "Downgrade" if down else None),
            first,
            last,
        )
        for site, kind, grade, on, first, last, down in case["rows"]
    ]
    story = tell(*rows, start=None)
    [one] = story.signals or [None]
    word, before, to = case["want"]
    if word is None:
        assert one is None
        return
    names = {"below": "belowFirst"}
    assert (one.word, one.before, one.to) == (names.get(word, word), before, to)
    if one.word == "lowered":
        assert "lowered" in [step for grade, _, step in window(story) if grade == to]
    mixed = random.Random(83).sample(rows, len(rows))  # noqa: S311 - an order for a test, no secret
    assert tell(*mixed, start=None) == story


def test_FEAT240_XC25_TC84_the_same_answers_twice_and_a_late_repeat_bring_nothing_new():
    rows = [said("AA", seen=0), said("AA-", seen=3), said("AA", site="bse", seen=0), said("AA-", site="bse", seen=8)]
    first, again = tell(*rows[:3]), tell(*rows)
    assert box(first) == box(again) == [("care", "lowered", "AA", "AA-", None, ("AA", None))]
    assert window(again) == [("AA-", None, "lowered"), ("AA", None, "firstKnown")]
    twice = [replace(one, last_seen=one.last_seen + DAY_MS) if one.first_seen > SEEN else one for one in rows]
    assert tell(*twice) == again
    assert [one[:2] for one in box(tell(*rows, *past("icra", ("A", m(1, 2020)), ("AA", m(12, 2026)))))] == [
        ("icra", "raised"),
        ("care", "lowered"),
    ]


@pytest.fixture
def uncounted():
    """The 20 ms are the limit of the program: a coverage run counts each line and would be measured with it."""
    counting = sys.gettrace()
    sys.settrace(None)
    try:
        yield
    finally:
        sys.settrace(counting)


@pytest.mark.usefixtures("uncounted")
def test_FEAT240_XC25_TC85_two_hundred_sentences_take_no_time():
    grades = ["AAA", "AA+", "AA", "AA-", "A+"]
    rows = [
        said(grades[n % 5], dt.date(2010, 1, 1) + dt.timedelta(n * 25), site=site, kind="earlier")
        for n in range(50)
        for site in ("nse", "bse")
    ]
    rows += [said(grades[n % 3], site=site, seen=n) for n in range(50) for site in ("nse", "bse")]
    assert len(rows) == 200
    needed = []
    for _ in range(9):
        began = time.perf_counter()
        tell(*rows)
        needed.append(time.perf_counter() - began)
    assert min(needed) < 0.02


# First rating or first known
@pytest.mark.parametrize(
    ("on", "start", "near"),
    [
        (START, START, True),
        (START - dt.timedelta(30), START, True),
        (dt.date(2019, 12, 30), START, True),
        (dt.date(2019, 12, 31), START, False),
        (START, None, False),
        (None, START, False),
    ],
)
def test_FEAT240_XC27_TC91_the_first_90_days(on, start, near):
    rows = [said("AA+", on), said("AA", m(10, 2026) if on else None, seen=3)]
    story = tell(*rows, start=start)
    assert story.signals[0].first.near_the_start is near
    assert window(story)[-1] == ("AA+", on, "firstRating" if near else "firstKnown")


def test_FEAT240_XC27_TC90_the_word_new_proves_nothing():
    story = tell(said("AA", m(10, 2021), action="New"))
    assert window(story) == [("AA", m(10, 2021), "firstKnown")]


@pytest.mark.parametrize("started", [m(1, 2019), None])
def test_FEAT240_XC27_TC90_rows_7_and_8_are_red_with_the_first_known(started):
    for rows, word in ((ROW_1, "belowFirst"), (ROW_2, "lowered")):
        [one] = tell(*rows, start=started).signals
        assert (one.word, one.first.rating, one.first.on, one.first.near_the_start) == (word, *AA_PLUS, False)


def test_FEAT240_XC21_TC73_a_day_after_today_is_no_day():
    tomorrow = TODAY + dt.timedelta(1)
    story = tell(*past("care", ("AA", m(10, 2019)), ("AA-", tomorrow)))
    assert box(story) == [("care", "lowered", "AA", "AA-", None, ("AA", m(10, 2019)))]
    assert window(story) == [("AA", m(10, 2019), "firstRating"), ("AA-", None, "lowered")]
    [old] = tell(*past("care", ("AA", m(10, 2017)), ("AA-", m(9, 2018)))).signals
    assert (old.word, old.on) == ("lowered", m(9, 2018))


def test_FEAT240_XC21_TC72_row_14_never_changed():
    story = tell(*past("care", ("AA", m(10, 2019)), ("AA", m(10, 2022)), ("AA", m(10, 2025))))
    assert (story.signals, len(window(story))) == ((), 1)


# The window
def test_FEAT240_XC28_TC92_every_change_the_newest_first():
    assert window(tell(*ROW_1)) == [
        ("AA", m(1, 2026), "raised"),
        ("AA-", m(3, 2022), "lowered"),
        ("AA", m(10, 2020), "lowered"),
        ("AA+", m(10, 2019), "firstRating"),
    ]


def test_FEAT240_XC28_TC93_said_again_and_withdrawn():
    again = past("care", ("AA", m(10, 2019)), ("AA", m(10, 2020)), ("AA", m(10, 2021)), ("AA", m(1, 2026)))
    assert window(tell(*again)) == [("AA", m(10, 2019), "firstRating")]
    over = said(None, m(6, 2023), "icra", kind="ended")
    story = tell(said("A", m(1, 2020), "icra"), over, *again)
    assert [one.agency for one in story.history] == ["care", "icra"]
    assert window(story, 1) == [(None, m(6, 2023), "withdrawn"), ("A", m(1, 2020), "firstKnown")]
    assert tell(over) == rating_story.RatingStory()


@pytest.mark.parametrize(
    ("after", "word", "signals"),
    [("AA", "ratedAgain", []), ("AA-", "lowered", ["lowered"]), ("AA+", "raised", ["raised"])],
)
def test_FEAT240_XC28_TC97_rated_again_after_the_end(after, word, signals):
    rows = [
        said("AA", m(10, 2019), "crisil", kind="earlier"),
        said(None, m(11, 2025), "crisil", kind="ended"),
        said(after, m(3, 2026), "crisil"),
    ]
    story = tell(*rows)
    assert window(story) == [
        (after, m(3, 2026), word),
        (None, m(11, 2025), "withdrawn"),
        ("AA", m(10, 2019), "firstRating"),
    ]
    assert [one.word for one in story.signals] == signals


@pytest.mark.parametrize("word", ["Withdrawn", "Suspended", "Discontinued"])
def test_FEAT240_XC28_TC96_one_word_for_all_three_ends(word):
    over, rating = rating_row(Said(word, "CRISIL", on=m(11, 2026)))
    assert over
    ended = Sentence("nse", "ended", rating, SEEN, SEEN)
    story = tell(said("AA", m(10, 2019), "crisil", kind="earlier"), ended, *ROW_1)
    assert [one.agency for one in story.history] == ["care", "crisil"]
    assert window(story, 1)[0] == (None, m(11, 2026), "withdrawn")


def test_FEAT240_XC28_TC97_red_stays_and_green_goes_after_a_withdrawal():
    over = said(None, None, kind="ended", seen=5)
    red = tell(*ROW_2, over)
    assert [one.word for one in red.signals] == ["lowered"]
    assert window(red)[-1] == (None, None, "withdrawn")
    assert (red.ratings, window(red)[0]) == ((), ("AA-", m(10, 2026), "lowered"))
    raised = past("care", ("AA", m(10, 2019)), ("AA+", m(1, 2026)))
    assert [one.word for one in tell(*raised).signals] == ["raised"]
    assert tell(*raised, over).signals == ()


def test_FEAT240_XC28_TC94_many_changes_and_many_agencies():
    def steps(count):
        first = dt.date(2010, 1, 1)
        return past("care", *((("AA", "AA-")[n % 2], first + dt.timedelta(n * 30)) for n in range(count)))

    assert len(window(tell(*steps(40)))) == 40
    long = window(tell(*steps(101)))
    assert (len(long), long[-1][:2], long[-2][1]) == (
        100,
        ("AA", dt.date(2010, 1, 1)),
        dt.date(2010, 1, 1) + dt.timedelta(60),
    )
    many = [said("AA", m(1, 2026, 1 + n), "other", name=f"agency {n:02}") for n in range(22)]
    story = tell(*many, said("D", m(1, 2025), "care"))
    assert (len(story.ratings), len(story.history)) == (20, 20)
    assert ("care", "D") in [(one.agency, one.rating) for one in story.ratings]


def latest(story, n=0):
    one = story.history[n].latest
    return one and (one.rating, one.on)


def test_FEAT240_XC28_TC109_the_latest_day_stands_beside_the_changes():
    same = tell(*past("care", ("AA", m(10, 2019)), ("AA", m(10, 2022)), ("AA", m(10, 2025))))
    assert (window(same), latest(same)) == ([("AA", m(10, 2019), "firstRating")], ("AA", m(10, 2025)))
    assert latest(tell(*ROW_1)) == ("AA", m(1, 2026))
    assert latest(tell(said("AA(CE)", m(1, 2026)))) == ("AA(CE)", m(1, 2026))


def test_FEAT240_XC28_TC110_no_latest_without_a_day_or_after_the_end():
    assert latest(tell(said("AA"))) is None
    assert latest(tell(said("AA", TODAY + dt.timedelta(1)))) is None
    over = said(None, m(6, 2023), "icra", kind="ended")
    story = tell(said("A", m(1, 2020), "icra"), over, said("AA", m(1, 2026)))
    assert (latest(story, 0), latest(story, 1)) == (("AA", m(1, 2026)), None)


def test_FEAT240_XC28_TC111_the_latest_is_the_rating_of_the_list():
    story = tell(*ROW_1, said("AAA", m(6, 2025), "icra"), said("AA+", m(3, 2026), "crisil"))
    listed = {one.agency: (one.rating, one.rated_on) for one in story.ratings}
    assert {one.agency: (one.latest.rating, one.latest.on) for one in story.history} == listed


# The endings
def test_FEAT240_XC29_TC100_extra_support_is_no_change():
    story = tell(*past("care", ("AA", m(10, 2024)), ("AA(CE)", m(3, 2026))))
    assert (story.signals, window(story)) == ((), [("AA", m(10, 2024), "firstKnown")])
    same_day = said("AA", m(3, 2026)), said("AA(CE)", m(3, 2026), site="bse"), said("AAA", m(1, 2026), "icra")
    assert [one.rating for one in tell(*same_day).ratings] == ["AA(CE)", "AAA"]
    [one] = tell(*past("care", ("AAA(CE)", m(10, 2024)), ("AA(CE)", m(3, 2026)))).signals
    assert (one.before, one.to) == ("AAA(CE)", "AA(CE)")


# The list
def test_FEAT240_XC23_TC79_the_list_and_when_the_agencies_differ():
    two_years = TODAY - dt.timedelta(730)
    for on, differ in ((two_years, True), (two_years - dt.timedelta(1), False), (None, True)):
        story = tell(said("AA", m(5, 2026)), said("A+", on, "icra"))
        assert ([one.rating for one in story.ratings], story.differ) == (["AA", "A+"], differ)
    assert not tell(said("AA", m(5, 2026)), said("AA(CE)", m(5, 2026), "icra")).differ
    twelve = [said("AA", m(1, 2026), "other", name=f"agency {n:02}") for n in range(12)]
    assert [one.name for one in tell(*reversed(twelve)).ratings] == [f"agency {n:02}" for n in range(12)]
    assert tell(said("AA", m(5, 2026))).ratings == ()


def test_FEAT240_XC23_TC95_an_old_low_rating_of_the_same_agency_stays_in_the_list():
    story = tell(said("AAA"), said("D", m(1, 2024), site="bse"))
    assert [(one.agency, one.rating, one.rated_on) for one in story.ratings] == [
        ("care", "D", m(1, 2024)),
        ("care", "AAA", None),
    ]


def test_FEAT240_XC23_TC78_the_unnamed_rating_of_the_old_app_goes_with_the_first_one_of_a_website():
    old = replace(said("AA", agency="other"), source=None)
    assert [one.agency for one in tell(old).history] == ["other"]
    assert [one.agency for one in tell(old, said("A", m(1, 2026))).history] == ["care"]


# The early warning
@pytest.mark.parametrize(
    ("words", "warns"),
    [
        ("Under rating watch with negative implications", True),
        ("Negative", True),
        ("Under rating watch with positive implications", False),
        ("Under rating watch with developing implications", False),
        ("Under Watch", False),
        ("No Watch", False),
        ("Not Applicable", False),
        ("Non-negative", False),
        (None, False),
    ],
)
def test_FEAT240_XC22_TC74_TC75_only_a_negative_watch_warns(words, warns):
    story = tell(said("AA", m(5, 2026), watch=words))
    assert story.watches == ((("care", None),) if warns else ())


def test_FEAT240_XC22_TC75_TC76_only_the_valid_rating_of_the_newest_day_counts():
    negative = said("AA", m(5, 2026), watch="Negative")
    assert tell(negative, said("AA", m(5, 2026), site="bse", watch="No Watch")).watches == (("care", None),)
    assert tell(negative, said("AA", m(5, 2026, 2), site="bse", watch="No Watch")).watches == ()
    assert tell(replace(negative, kind="earlier"), said("AA", m(6, 2026))).watches == ()
    assert tell(negative, said(None, m(6, 2026), kind="ended")).watches == ()


@pytest.mark.parametrize(
    ("sent", "outlook", "watch"),
    [
        (Said("AA", "CARE", "Rating Watch with Negative Implications"), None, "Rating Watch with Negative Implications"),
        (Said("AA", "CARE", "Under Watch", watch="Negative"), None, "Negative; Under Watch"),
        (Said("AA", "CARE", "Stable", watch="Negative"), "Stable", "Negative"),
        (Said("CARE AA (Rating Watch with Negative Implications)", "CARE"), None, "Rating Watch with Negative Implications"),
        (Said("CARE AA; Negative", "CARE"), "Negative", None),
    ],
)  # fmt: skip
def test_FEAT240_XC22_TC74_a_watch_never_stands_in_the_outlook(sent, outlook, watch):
    _, rating = rating_row(sent)
    assert (rating.outlook, rating.watch) == (outlook, watch)


# The answer
def test_FEAT240_XC24_TC80_the_answer_of_a_whole_fetch(tmp_path, monkeypatch):
    phone = Phone(tmp_path, monkeypatch)
    crisil = rated("AA+", "crisil", m(6, 2025))
    found = phone.fetch(
        bond_a(start_on=START),
        says(
            "nse",
            rated("AA-", "care", m(10, 2026), watch="Negative"),
            crisil,
            rated("AA", "other", None, name="infomerics"),
            earlier_ratings=(rated("AA+", "care", m(10, 2019)), rated("AA", "crisil", m(10, 2019))),
        ),
    )
    body = rating_messages(found.story)
    nobody, told = {"agencyName": None}, {"source": "nse", "saidOn": "2026-12-20"}
    assert body["agencyRatings"] == [
        {"agency": "care", **nobody, "rating": "AA-", "ratedOn": "2026-10-01", **told},
        {"agency": "crisil", **nobody, "rating": "AA+", "ratedOn": "2025-06-01", **told},
        {"agency": "other", "agencyName": "infomerics", "rating": "AA", "ratedOn": None, **told},
    ]
    assert body["agenciesDiffer"] is True
    assert body["negativeWatches"] == [{"agency": "care", **nobody}]
    assert [(one["agency"], one["signal"], one["from"], one["to"], one["on"]) for one in body["ratingSignals"]] == [
        ("care", "lowered", "AA+", "AA-", "2026-10-01"),
        ("crisil", "raised", "AA", "AA+", "2025-06-01"),
    ]
    assert body["ratingSignals"][0]["first"] == {"rating": "AA+", "on": "2019-10-01", "isFirstRating": True}
    assert [one["agency"] for one in body["ratingHistory"]] == ["care", "crisil", "other"]
    assert body["ratingHistory"][2]["changes"] == [{"rating": "AA", "on": None, "change": "firstKnown"}]
    assert body["ratingHistory"][0]["latest"] == {"rating": "AA-", "on": "2026-10-01"}
    assert body["ratingHistory"][2]["latest"] is None
