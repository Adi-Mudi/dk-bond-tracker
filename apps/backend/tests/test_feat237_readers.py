"""What each website says about a rating, from its saved answers: nothing is dropped (FEAT-237 §11)."""

import datetime as dt
import json

import pytest
from backend.src.features.sync.gateways import FOLDER
from backend.src.features.sync.gateways.cdsl.read import read_ratings as read_cdsl
from backend.src.features.sync.gateways.config import load
from backend.src.features.sync.gateways.ezbond.read import read_rating as read_ezbond
from backend.src.features.sync.gateways.goldenpi.read import read as read_goldenpi
from backend.src.features.sync.gateways.grip.read import read_ratings as read_grip
from backend.src.features.sync.gateways.icra.read import read as read_icra
from backend.src.features.sync.gateways.indiabondinfo.read import read_earlier, read_ratings
from backend.src.features.sync.gateways.rating_rows import Said, rating_row
from backend.src.features.sync.gateways.tables import named_rows
from backend.src.features.sync.grades import weakness
from backend.src.features.sync.rules import Rating, SourceFacts, Subject
from sources import SAMPLES, ask, reply
from stored import first_fetch
from test_feat009_nse_ratings import RATINGS
from test_feat009_nse_ratings import website as nse
from test_feat009_sellers import facts_of
from test_feat237_agencies import SHRIRAM
from test_feat237_agencies import website as agency_website

TODAY = dt.date(2026, 12, 26)
ISIN = "INE002A07809"


def d(day, month, year=2026):
    return dt.date(year, month, day)


def shown(facts):
    found = first_fetch(facts.isin, [facts], TODAY).rating
    return found and (found.agency, found.grade)


def info(sample):
    pages = {
        "ratings": json.loads((SAMPLES / f"indiabondinfo/{sample}__credit-ratings.json").read_text(encoding="utf-8"))[
            "body"
        ]
    }
    config = load(FOLDER / "indiabondinfo")
    ratings, ended = read_ratings(pages, config)
    return SourceFacts(
        "indiabondinfo",
        isin=ISIN,
        ratings=ratings,
        ended_ratings=ended,
        earlier_ratings=read_earlier(pages, config),
    )


INFOMERICS = "infomerics valuation and rating pvt. ltd"


@pytest.mark.parametrize(
    ("bond", "before", "after", "ratings"),
    [
        (
            ("ezbond", "low_rating", "INE04UP07162"),
            ("other", "BBB"),
            ("other", "BBB"),
            [Rating("BBB", "other", None, d(18, 2), INFOMERICS, "Active", None, "BBB")],
        ),
        (
            ("goldenpi", "monthly", "INE08XP07522"),
            ("acuite", "BBB+"),
            ("acuite", "BBB+"),
            [Rating("BBB+", "acuite", None, d(6, 7), text="BBB+")],
        ),
        (
            ("goldenpi", "yearly", "INE774D07UG8"),
            ("indiaRatings", "AAA"),
            ("indiaRatings", "AAA"),
            [Rating("AAA", "indiaRatings", None, d(9, 10, 2024), text="AAA")],
        ),
        (
            ("grip", "low_rating", "INE04UP07162"),
            ("other", "BBB"),
            ("other", "BBB"),
            [Rating("BBB", "other", "Stable", None, "infomerics", text="IVR BBB/Stable")],
        ),
        (
            ("grip", "two_agencies", "INE153A08113"),
            ("indiaRatings", "AAA"),
            ("care", "AAA(CE)"),
            [
                Rating("AAA(CE)", "indiaRatings", "No Outlook", text="IND AAA(CE)/No Outlook"),
                Rating("AAA(CE)", "care", "Stable", text="CARE AAA(CE)/Stable"),
            ],
        ),
        (
            ("indiabonds", "low_rating", "INE04UP07162"),
            ("other", "C"),
            ("other", "C"),
            None,
        ),
        (
            ("indiabonds", "on_sale", "INE348L07415"),
            ("care", "AA-"),
            ("care", "AA-"),
            [Rating("AA-", "care", "Stable", d(10, 12), watch="Under Watch", text="AA-")],
        ),
    ],
)
def test_FEAT237_AC5_TC91_a_seller_hands_on_all_it_says(bond, before, after, ratings):
    facts = facts_of(*bond)
    assert shown(facts) == after
    assert weakness(after[1]) >= weakness(before[1])
    if ratings is None:
        assert [(one.grade, one.name, one.watch) for one in facts.ratings] == [("C", INFOMERICS, "No Watch")]
    else:
        assert list(dict.fromkeys(facts.ratings)) == ratings


def test_FEAT237_AC5_TC91_india_bond_info_hands_on_its_102_earlier_ratings():
    samples = ["at_maturity", "half_yearly", "monthly", "perpetual", "quarterly", "twelve_times", "yearly", "zero"]
    found = {sample: info(sample) for sample in samples}
    assert sum(len(one.earlier_ratings) for one in found.values()) == 102
    assert [shown(one) for one in found.values()] == [
        ("other", "AA+"),
        ("care", "AAA"),
        ("indiaRatings", "AAA"),
        ("care", "AAA"),
        ("care", "AAA"),
        ("other", "A-"),
        ("care", "BB+(CE)"),
        ("other", "A-(CE)"),
    ]
    down = [one for facts in found.values() for one in facts.earlier_ratings if one.action == "Downgrade"]
    assert len(down) == 4
    assert Rating("BB+(CE)", "care", "Stable", d(27, 2, 2025), None, "Downgrade", "No Watch", "BB+(CE)") in down
    end = found["zero"].ended_ratings[0]
    assert (end.name, end.grade, end.action) == ("brickwork ratings india private limited", "BB+(CE)", "Withdrawn")
    assert found["zero"].ratings[0].name == INFOMERICS


def test_FEAT237_AC5_TC91_a_page_without_the_new_fields_keeps_its_rating():
    row = {
        "creditRatingAgencyName": "CARE Ratings",
        "currentRating": "AA",
        "outlook": "Stable",
        "ratingAction": "-",
        "ratingChangeDate": "01-06-2026",
    }
    pages, config = {"ratings": {"currentRatings": [row]}}, load(FOLDER / "indiabondinfo")
    assert read_ratings(pages, config)[0] == (Rating("AA", "care", "Stable", d(1, 6), text="AA"),)
    assert (read_earlier(pages, config), read_earlier({"ratings": None}, config)) == ((), ())
    table = "<table><tr><td>Rating</td></tr><tr><td>AA</td></tr></table>"
    assert list(named_rows(table, {"rating": "rating"}, {"status": "rating status"})) == [
        {"rating": "AA", "status": ""}
    ]


@pytest.mark.parametrize(
    ("sample", "name", "after"),
    [
        ("at_maturity", "brickwork ratings india private limited", ("other", "AA+")),
        ("monthly", INFOMERICS, ("other", "A-")),
        ("yearly", None, ("icra", "BBB-(CE)")),
        ("unlisted_unrated", None, None),
    ],
)
def test_FEAT237_AC5_TC91_bond_central_names_the_agency(sample, name, after):
    saved = json.loads((SAMPLES / f"bondcentral/{sample}__security.json").read_text(encoding="utf-8"))
    isin = saved["data"][0]["isin"]
    facts, _ = ask("bondcentral", Subject(isin), lambda request: reply(saved))
    assert (shown(facts), facts.unrated) == (after, after is None)
    assert [one.name for one in facts.ratings] == ([name] if after else [])


def test_FEAT237_AC5_TC91_cdsl_gives_four_earlier_ratings_and_shows_none():
    page = (SAMPLES / "cdsl/details.html").read_text(encoding="utf-8")
    found = read_cdsl(page, load(FOLDER / "cdsl"))
    assert [(one.agency, one.name, one.grade, one.outlook, one.rated_on) for one in found] == [
        ("other", "fitch ratings india private ltd.", "AAA", None, d(28, 3, 2018)),
        ("icra", None, "AAA", None, d(6, 5, 2013)),
        ("crisil", None, "AAA", None, d(25, 3, 2013)),
        ("care", None, "AAA", "Stable", d(16, 5, 2023)),
    ]
    assert shown(SourceFacts("cdsl", isin=ISIN, earlier_ratings=found)) is None


def test_FEAT237_AC5_TC91_nse_hands_on_a_short_term_grade_and_keeps_the_long_term_one():
    isin = "INE916Y01027"
    facts, _ = ask("nse", Subject(isin), nse(RATINGS[isin]))
    assert shown(facts) == ("other", "BBB+")
    assert [(one.agency, one.grade, one.text) for one in facts.ratings] == [
        ("acuite", "A-", "Acuite A-"),
        ("other", "BBB+", "IVR BBB+"),
        ("care", "BBB+", "CARE BBB+"),
        ("acuite", None, "Acuite A2+"),
        ("care", None, "CARE A3+"),
    ]
    assert facts.ratings[1].name == "infomerics valuation and ratings private limited"
    assert len(facts.ratings) + len(facts.earlier_ratings) == len(RATINGS[isin])


def test_FEAT237_AC5_TC91_nse_keeps_what_stood_before_an_end():
    isin = "INE476A08050"
    facts, _ = ask("nse", Subject(isin), nse(RATINGS[isin]))
    assert shown(facts) is None
    assert [(one.agency, one.grade, one.rated_on) for one in facts.ended_ratings] == [
        ("crisil", None, d(15, 12)),
        ("icra", "AAA", d(8, 9)),
        ("indiaRatings", None, d(4, 9)),
    ]
    assert [(one.agency, one.grade, one.text) for one in facts.ratings] == [("indiaRatings", None, "nAAA")]
    assert [(one.agency, one.grade) for one in facts.earlier_ratings] == [("icra", "AAA")] * 4


def test_FEAT237_AC5_TC91_an_agency_hands_on_every_row_of_the_bond():
    head = ["ISIN", "Name", "Date of Allotment", "Coupon Rate (%)", "Maturity Date", "Rating"]
    said = ["CRISIL AA/Stable", "CRISIL A1+", "-"]
    rows = [head, *([SHRIRAM.isin, "NCD", "01-Jan-20", "9.50", "01-Jan-31", one] for one in said)]
    table = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    page = f"<table>{table}</table>".encode()
    facts, _ = ask("crisil", SHRIRAM, agency_website("crisil", lambda file, own: page if "html" in file else own))
    assert [(one.grade, one.text) for one in facts.ratings] == [("AA", said[0]), (None, said[1])]


def test_FEAT237_AC5_TC91_the_split_cell_of_india_ratings_stays_aaa():
    subject = Subject("INE721A08CW8", SHRIRAM.company)
    facts, _ = ask("indiaratings", subject, agency_website("indiaratings"))
    assert shown(facts) == ("indiaRatings", "AAA")


def test_FEAT237_AC5_TC91_icra_hands_on_an_end_and_an_unreadable_grade():
    config = load(FOLDER / "icra")
    rows = [
        ("NCD", "[ICRA]AA (Withdrawn)"),
        ("NCD", "[ICRA]A1+"),
        ("Unrated NCD", "[ICRA]A"),
        ("Fund based", "[ICRA]B"),
    ]
    heads = "".join(f"<td>{word}</td>" for word in config.table("columns").values())
    names = list(config.table("columns"))
    cells = [{"name": "Non Convertible Debenture" if name == "NCD" else name, "rating": one} for name, one in rows]
    lines = "".join("<tr>" + "".join(f"<td>{row.get(name, '')}</td>" for name in names) + "</tr>" for row in cells)
    pages = {"page": f"<table><tr>{heads}</tr>{lines}</table>", "company": {config.field("company"): "A Limited"}}
    facts = read_icra(pages, Subject(ISIN), config)
    assert [(one.grade, one.text) for one in facts.ended_ratings] == [("AA", "[ICRA]AA (Withdrawn)")]
    assert [(one.grade, one.text) for one in facts.ratings] == [(None, "[ICRA]A1+")]


@pytest.mark.parametrize(
    ("line", "disclosed", "ratings", "ended"),
    [
        ("Brickwork BWR AA (Stable)", "", [("other", "brickwork bwr", "AA")], []),
        ("", "BWR AA/Stable;IVR A1+", [("other", "bwr", "AA"), ("other", "ivr", None)], []),
        ("CARE AA (Stable)", "IVR A/Stable;CARE AA/Stable", [("other", "ivr", "A"), ("care", None, "AA")], []),
        ("CARE AA (Stable)", "CARE AA/Withdrawn", [], [("care", None, "AA")]),
        ("", "", [], []),
    ],
)
def test_FEAT237_AC5_TC91_the_two_lines_of_grip(line, disclosed, ratings, ended):
    found = read_grip(line, disclosed)
    assert [[(one.agency, one.name, one.grade) for one in kind] for kind in found] == [ratings, ended]


def test_FEAT237_AC5_TC91_a_label_after_an_empty_value_is_never_a_rating():
    config = load(FOLDER / "ezbond")
    labels = [config.field(name) for name in ("rating", "agency", "rated_on")]
    assert rating_row(read_ezbond([*labels, "18-02-2026"], 0, config)) is None
    ended = read_ezbond([labels[0], "AA", "Withdrawn", labels[1], "CARE", labels[2], "18-02-2026"], 0, config)
    assert rating_row(ended) == (True, Rating("AA", "care", None, d(18, 2), None, "Withdrawn", None, "AA"))
    config = load(FOLDER / "goldenpi")
    names = [config.field(name) for name in ("agency", "rating", "security", "payout")]
    page = "".join(f"<p>{one}</p>" for one in [f"A Limited | {ISIN} | Coupon 9%", *names, "Monthly"])
    facts = read_goldenpi({"bond": page}, Subject(ISIN), config)
    assert (facts.ratings, facts.ended_ratings) == ((), ())


@pytest.mark.parametrize(
    ("said", "want"),
    [
        (Said("AA"), (False, Rating("AA", "other", text="AA"))),
        (Said("nAAA", "CARE Ratings"), (False, Rating(None, "care", text="nAAA"))),
        (Said("", "CARE Ratings", action="Withdrawn"), (True, Rating(None, "care", action="Withdrawn"))),
        (Said("N.A.", "CARE Ratings"), None),
        (Said(None), None),
    ],
)
def test_FEAT237_AC5_TC91_a_row_with_a_sent_grade_or_an_end_is_handed_on(said, want):
    assert rating_row(said) == want
