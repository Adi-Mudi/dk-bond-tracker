import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog")]

from backend.src.features.sync.gateways import FOLDER
from backend.src.features.sync.gateways.bondcentral import read as bondcentral
from backend.src.features.sync.gateways.care import read as care
from backend.src.features.sync.gateways.config import load
from backend.src.features.sync.gateways.grip import read as grip
from backend.src.features.sync.gateways.indiabondinfo import read as indiabondinfo
from backend.src.features.sync.gateways.indiabonds import read as indiabonds
from backend.src.features.sync.gateways.rating_rows import Said, rating_of_rows, rating_row, split_ended
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject, agency, grade
from sources import ask
from stored import first_fetch
from test_feat237_agencies import SHRIRAM, website

ISIN = "INE002A07809"
TODAY = dt.date(2026, 12, 25)
OLD, NEW = dt.date(2025, 3, 1), dt.date(2026, 6, 1)
SAMPLE = ROOT / "apps/backend/tests/fixtures/indiabondinfo/zero__credit-ratings.json"
WORDS = ["Withdrawn", "SUSPENDED", "Rating Withdrawal", "Discontinued", "WD"]


def info(*rows):
    pages = {"ratings": {"instrumentRateFlag": "Rated", "currentRatings": list(rows)}}
    return indiabondinfo.read_ratings(pages, load(FOLDER / "indiabondinfo"))


def info_row(letters, on, name="CRISIL Ratings", action="Reaffirm", view="Stable"):
    return {
        "creditRatingAgencyName": name,
        "currentRating": letters,
        "outlook": view,
        "ratingAction": action,
        "ratingChangeDate": on,
    }


def central(*rows):
    names = ("cra_rating", "credit_rating_agency_name", "ratings_outlook", "date_of_credit_rating")
    return bondcentral.read_ratings(
        {"ratings": [dict(zip(names, row, strict=True)) for row in rows]}, load(FOLDER / "bondcentral")
    )


def shown_of(ratings, ended):
    return first_fetch(ISIN, [said("bondcentral", ratings, ended)], TODAY).rating


def said(source, grades=(), ended=()):
    return SourceFacts(source, isin=ISIN, ratings=tuple(grades), ended_ratings=tuple(ended))


@pytest.mark.parametrize("word", WORDS)
@pytest.mark.parametrize("form", ["CRISIL AA+ ({})", "CARE AA+; Stable; {}", "[ICRA]AA+ (Stable); {}", "IND AA+ - {}"])
def test_FEAT009_XC42_TC170_a_rating_that_has_ended_gives_no_letters(form, word):
    assert grade(form.format(word)) is None
    assert grade(form.format("Reaffirmed")) == "AA+"


@pytest.mark.parametrize("word", WORDS)
def test_FEAT009_XC42_TC170_grip_shows_only_the_rating_that_still_holds(word):
    found, ended = grip.read_ratings(f"CRISIL AA+ ({word}) · CARE A (Stable)")
    assert [(one.agency, one.grade) for one in found] == [("care", "A")]
    assert [(one.agency, one.grade) for one in ended] == [("crisil", "AA+")]


@pytest.mark.parametrize("change", [{"action": "Suspended"}, {"view": "Withdrawn"}, {"letters": "AA+ (Withdrawn)"}])
def test_FEAT009_XC42_TC170_india_bond_info_ends_the_older_rating_too(change):
    last = info_row(**{"letters": "AA+", "on": "01-06-2026", **change})
    ratings, ended = info(last, info_row("AA+", "01-03-2025"), info_row("A", "01-03-2025", "CARE Ratings"))
    assert [(one.agency, one.grade) for one in ratings] == [("crisil", "AA+"), ("care", "A")]
    assert [(one.agency, one.rated_on) for one in ended] == [("crisil", NEW)]
    assert shown_of(ratings, ended).agency == "care"


def test_FEAT009_XC42_TC170_the_real_answer_with_a_withdrawn_rating():
    ratings, ended = indiabondinfo.read_ratings(
        {"ratings": json.loads(SAMPLE.read_text(encoding="utf-8"))["body"]}, load(FOLDER / "indiabondinfo")
    )
    assert "A-(CE)" in [one.grade for one in ratings]
    assert "BB+(CE)" not in [one.grade for one in ratings]
    assert len(ended) == 1


@pytest.mark.parametrize(("letters", "view"), [("AA+ (Suspended)", "Stable"), ("AA+", "Withdrawn")])
def test_FEAT009_XC42_TC170_bond_central_ends_the_rating(letters, view):
    ratings, ended = central(
        (letters, "CRISIL Limited", view, "2026-06-01"),
        ("A", "CRISIL Limited", "Stable", "2025-03-01"),
        ("BBB", "Infomerics", "Stable", "2026-06-01"),
    )
    assert [(one.agency, one.grade) for one in ratings] == [("crisil", "A"), ("other", "BBB")]
    assert [one.agency for one in ended] == ["crisil"]
    assert shown_of(ratings, ended).grade == "BBB"


def test_FEAT009_XC42_TC170_a_new_rating_after_the_end_counts():
    ratings, _ = central(
        ("Withdrawn", "CRISIL Limited", "", "2025-03-01"), ("A", "CRISIL Limited", "Stable", "2026-06-01")
    )
    assert [one.grade for one in ratings] == ["A"]


def test_FEAT009_XC42_TC171_an_end_on_one_website_ends_the_older_rating_of_the_others():
    old = said("indiabondinfo", [Rating("AAA", "crisil", None, OLD)])
    over = said("nse", ended=[Rating("", "crisil", None, NEW)])
    found = first_fetch(ISIN, [old, over], TODAY)
    assert found.rating is None
    assert found.unrated is None
    other = said("bondcentral", [Rating("A", "care", None, OLD)])
    found = first_fetch(ISIN, [old, over, other], TODAY)
    assert (found.rating.agency, found.rating.grade, found.story.ratings) == ("care", "A", ())


@pytest.mark.parametrize(
    "still",
    [
        Rating("AAA", "crisil", None, NEW + dt.timedelta(days=1)),
        Rating("AAA", "care", None, OLD),
        Rating("AAA", "crisil", None, None),
    ],
)
def test_FEAT009_XC42_TC171_an_end_touches_no_newer_rating_and_no_other_agency(still):
    over = said("nse", ended=[Rating("", "crisil", None, NEW), Rating("", "other", None, NEW)])
    assert first_fetch(ISIN, [said("indiabondinfo", [still]), over], TODAY).rating == still


def test_FEAT009_XC42_TC171_the_agency_itself_says_that_its_rating_ended():
    holds, over = "Crisil AA/Stable", "Crisil AA (Withdrawn)"
    assert rating_row(Said(holds, "crisil", on=NEW)) == (False, Rating("AA", "crisil", "Stable", NEW, text=holds))
    assert rating_row(Said(over, "crisil", on=NEW)) == (True, Rating("AA", "crisil", None, NEW, text=over))
    assert rating_row(Said("-", "crisil", on=NEW)) is None


def test_FEAT009_XC42_TC172_india_bonds_never_gives_a_rating_to_another_agency():
    config = load(FOLDER / "indiabonds")
    label, view = config.field("rating_label"), config.field("outlook_label")
    second = f"<div id='2-cre-div'><div>{label}</div><div>AA+</div><div>(01 Jan 2026)</div><div>{view}</div><div>Stable</div></div>"
    page = (
        f"<select id='{config.field('agencies')}'><option>CRISIL</option><option>CARE</option></select>"
        "<div id='1-cre-div'><div>Rating Not Available</div></div>" + second
    )
    with pytest.raises(SourceFailed) as failure:
        indiabonds.read_ratings(indiabonds.read_blocks(page, config.table("elements")), config)
    assert failure.value.kind == "layout_changed"
    whole = page.replace("<div>Rating Not Available</div>", second.replace("AA+", "A").partition(">")[2][:-6])
    found, _ = indiabonds.read_ratings(indiabonds.read_blocks(whole, config.table("elements")), config)
    assert [(one.agency, one.grade) for one in found] == [("crisil", "A"), ("care", "AA+")]


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("IND", "indiaRatings"),
        ("IND PP-MLD", "indiaRatings"),
        ("Indus", "other"),
        ("First Ind Ratings", "other"),
        ("IND/CRISIL", "crisil"),
    ],
)
def test_FEAT009_XC42_TC172_the_short_name_of_india_ratings_is_known(name, code):
    assert agency(name) == code


@pytest.mark.parametrize(("letters", "view"), [("AA+", "Withdrawn"), ("AA+", "Suspended"), ("AA+ (WD)", "Stable")])
def test_FEAT009_XC42_TC170_india_bonds_ends_the_rating(letters, view):
    config = load(FOLDER / "indiabonds")
    words = (config.field("rating_label"), letters, "(01 Jun 2026)", config.field("outlook_label"), view)
    page = f"<select id='{config.field('agencies')}'><option>CRISIL</option></select><div id='1-cre-div'>" + "".join(
        f"<div>{word}</div>" for word in words
    )
    ratings, ended = indiabonds.read_ratings(indiabonds.read_blocks(page, config.table("elements")), config)
    assert ratings == ()
    assert [(one.agency, one.rated_on) for one in ended] == [("crisil", NEW)]


@pytest.mark.parametrize("last", ["CARE AA+ (Withdrawn)", "Withdrawn"])
def test_FEAT009_XC42_TC170_care_ends_its_older_rating(last):
    config = load(FOLDER / "care")
    names = [config.field(name) for name in ("rating", "rated_on", "company")]
    rows = [(last, "2026-06-01", "A Limited"), ("CARE AA; Stable", "2025-03-01", "A Limited")]
    pages = {"companies": [dict(zip(names, row, strict=True)) for row in rows]}
    found = care.read(pages, Subject(ISIN), config)
    assert [one.grade for one in found.ratings] == ["AA"]
    assert shown_of(found.ratings, found.ended_ratings) is None
    assert [(one.agency, one.rated_on) for one in found.ended_ratings] == [("care", NEW)]


@pytest.mark.parametrize("rows", [["AA+ (Withdrawn)", "AA"], ["AA", "WD"], ["-", "Suspended"]])
def test_FEAT009_XC42_TC170_one_ended_row_of_the_bond_ends_its_rating(rows):
    found = rating_of_rows([{"rating": one} for one in rows], "crisil", NEW)
    assert shown_of(*found) is None
    assert [(one.agency, one.rated_on) for one in found[1]] == [("crisil", NEW)]


def test_FEAT009_XC42_TC170_the_row_with_letters_counts_when_none_has_ended():
    found = rating_of_rows([{"rating": "-"}, {"rating": "Crisil AA/Stable"}], "crisil", NEW)
    assert found == ((Rating("AA", "crisil", "Stable", NEW, text="Crisil AA/Stable"),), ())
    assert rating_of_rows([{"rating": "-"}], "crisil", NEW) == ((), ())


def test_FEAT009_XC42_TC171_an_end_of_the_same_day_ends_the_rating():
    same, over = Rating("AA", "crisil", None, NEW), Rating("", "crisil", None, NEW)
    assert split_ended([(True, over), None, (False, same)]) == ((same,), (over,))
    assert first_fetch(ISIN, [said("bondcentral", [same]), said("nse", ended=[over])], TODAY).rating is None


@pytest.mark.parametrize(
    "remark", ["Not Withdrawn", "No withdrawal", "non-withdrawn", "Not WD", "NotWithdrawn", "Non Withdrawn"]
)
def test_FEAT009_XC42_TC171_a_rating_that_is_not_withdrawn_stays(remark):
    assert grade(f"CRISIL AA+ ({remark})") == "AA+"


def test_FEAT009_XC42_TC171_a_website_with_an_ended_rating_never_says_unrated():
    over = SourceFacts("bondcentral", isin=ISIN, ended_ratings=(Rating("", "crisil", None, NEW),), unrated=True)
    assert first_fetch(ISIN, [over], TODAY).unrated is None
    other = SourceFacts("indiabondinfo", isin=ISIN, unrated=True)
    assert first_fetch(ISIN, [over, other], TODAY).unrated is None
    assert first_fetch(ISIN, [other], TODAY).unrated is True


@pytest.mark.parametrize("name", ["crisil", "indiaratings"])
@pytest.mark.parametrize("ratings", [("CRISIL AA+ (Withdrawn)", "CRISIL AA"), ("CRISIL AA", "WD")])
def test_FEAT009_XC42_TC170_one_ended_row_of_a_document_ends_the_rating(name, ratings):
    file = {"crisil": "document.html", "indiaratings": "release.json"}[name]
    head = ["ISIN", "Name", "Date of Allotment", "Coupon Rate (%)", "Maturity Date", "Rating"]
    rows = [head, *([SHRIRAM.isin, "NCD", "01-Jan-20", "9.50", "01-Jan-31", one] for one in ratings)]
    lines = ["".join(f"<td>{cell}</td>" for cell in row) for row in rows]
    table = "<table>" + "".join(f"<tr>{line}</tr>" for line in lines) + "</table>"
    page = table.encode() if name == "crisil" else json.dumps([{"annexure": table}]).encode()
    facts, _ = ask(name, SHRIRAM, website(name, lambda one, content: page if one == file else content))
    assert shown_of(facts.ratings, facts.ended_ratings) is None
    assert (len(facts.ratings), len(facts.ended_ratings)) == (1, 1)
