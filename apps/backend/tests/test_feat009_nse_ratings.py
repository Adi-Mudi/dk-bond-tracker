import datetime as dt
import json
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject, grade
from backend.src.shared import logging as log
from sources import SAMPLES, ask, reply
from stored import first_fetch

NAME = "nse"
FILE = (SAMPLES / NAME / "bonds_sample.csv").read_text(encoding="utf-8")
REPORTS = json.loads((SAMPLES / NAME / "reports.json").read_text(encoding="utf-8"))
RATINGS = json.loads((SAMPLES / NAME / "ratings.json").read_text(encoding="utf-8"))
IN_FILE, RATED = "INE053F09EO6", "INE691I08255"
ROW = RATINGS[RATED][0]
TODAY = dt.date(2026, 12, 25)
SHOWN = {
    "INE589A07045": [("icra", "AAA", "2026-02-24"), ("indiaRatings", "AAA", "2026-03-25")],
    "INE530B08235": [("crisil", "AA", "2026-12-07"), ("indiaRatings", "AA", "2026-11-12")],
    "INE691I08255": [("care", "AA+", "2023-09-28"), ("icra", "AA+", "2022-08-08")],
    "INE245A08042": [("care", "AA", "2023-06-29")],
    "INE476A08092": [],
    "INE476A08050": [],
    "INE0L6807260": [("care", "A-", "2026-10-28")],
    "INE2T2Q07279": [("indiaRatings", "AA(CE)", "2026-12-18")],
    "INE0ONG01011": [("crisil", "AAA", "2026-12-22")],
    "INE062A08413": [("icra", "AA+", "2026-12-18"), ("crisil", "AA+", "2026-07-24")],
    "INE916Y07123": [("acuite", "A-", "2026-12-18")],
}


def website(ratings, file=FILE, reports=REPORTS):
    def answer(request):
        if request.url.path == "/api/corporate-credit-rating":
            return ratings if isinstance(ratings, web_double.Response) else reply(ratings)
        if request.url.host == "www.nseindia.in":
            return reports if isinstance(reports, web_double.Response) else reply(reports)
        return web_double.Response(200, content=file.encode(), headers={"Content-Type": "text/csv"})

    return answer


def row(**change):
    return {**ROW, "ISIN": IN_FILE, **change}


@pytest.fixture
def events(monkeypatch):
    found = []
    monkeypatch.setattr(log, "event", lambda name, **fields: found.append((name, fields)))
    return found


@pytest.mark.parametrize("isin", SHOWN)
def test_FEAT009_XC39_TC154_the_newest_rating_of_each_agency_is_read(isin):
    facts, site = ask(NAME, Subject(isin), website(RATINGS[isin]))
    assert [(one.agency, one.grade, str(one.rated_on)) for one in facts.ratings if one.grade] == SHOWN[isin]
    assert facts.company == RATINGS[isin][0]["CompanyName"]
    assert facts.unrated is None
    assert site.calls[-1].url.params["isin"] == isin


def test_FEAT009_XC39_TC154_the_rating_joins_the_facts_of_the_daily_file():
    facts, _ = ask(NAME, Subject(IN_FILE), website([row()]))
    assert (facts.coupon_percent, facts.credit_day) == (Decimal("10.04"), 15)
    assert facts.ratings == (
        Rating("AA+", "care", "Stable", dt.date(2023, 9, 28), action=ROW["RatingAction"], text=ROW["CreditRating"]),
    )


def test_FEAT009_XC39_TC155_a_newer_rating_of_the_same_agency_wins_over_the_list():
    facts, _ = ask(NAME, Subject(RATED), website(RATINGS[RATED]))
    newer = SourceFacts("care", isin=RATED, ratings=(Rating("BBB", "care", None, dt.date(2026, 1, 1)),))
    assert first_fetch(RATED, [facts, newer], TODAY).rating == newer.ratings[0]


def test_FEAT009_XC39_TC155_the_lowest_agency_shows():
    good = SourceFacts("bondcentral", isin=IN_FILE, ratings=(Rating("AA", "crisil", None, dt.date(2026, 1, 1)),))
    same, _ = ask(NAME, Subject(IN_FILE), website([row(CreditRating="CARE AAA", DateofCR="01-06-2026")]))
    danger, _ = ask(NAME, Subject(IN_FILE), website([row(CreditRating="CARE D", DateofCR="01-06-2026")]))
    assert first_fetch(IN_FILE, [good, same], TODAY).rating.grade == "AA"
    assert first_fetch(IN_FILE, [good, danger], TODAY).rating.grade == "D"


def test_FEAT009_XC39_TC155_the_list_alone_gives_the_rating():
    facts, _ = ask(NAME, Subject(RATED), website(RATINGS[RATED]))
    found = first_fetch(RATED, [facts], TODAY)
    assert (found.rating.grade, found.rating.agency, found.given_by["rating"]) == ("AA+", "care", "nse")
    assert found.unrated is False


@pytest.mark.parametrize("column", ["CreditRating", "RatingAction", "Outlook"])
def test_FEAT009_XC39_TC156_a_withdrawn_rating_is_never_shown(column):
    ended = row(DateofCR="01-01-2026", **{column: "Withdrawn"})
    facts, _ = ask(NAME, Subject(IN_FILE), website([row(), ended]))
    assert facts.ratings == ()
    again = row(DateofCR="01-02-2026", CreditRating="CARE A")
    facts, _ = ask(NAME, Subject(IN_FILE), website([ended, again, row()]))
    assert [one.grade for one in facts.ratings] == ["A"]


def test_FEAT009_XC39_TC156_on_one_day_the_weaker_rating_counts():
    facts, _ = ask(NAME, Subject(IN_FILE), website([row(), row(CreditRating="CARE BB"), row()]))
    assert [one.grade for one in facts.ratings] == ["BB"]


def test_FEAT009_XC39_TC156_two_unnamed_agencies_stay_apart():
    two = [
        row(NameOfCRAgency="Infomerics", CreditRating="IVR A"),
        row(NameOfCRAgency="Brickwork", CreditRating="BWR B"),
    ]
    facts, _ = ask(NAME, Subject(IN_FILE), website(two))
    assert [(one.agency, one.grade) for one in facts.ratings] == [("other", "A"), ("other", "B")]


def test_FEAT009_XC39_TC156_a_row_of_another_bond_is_left_out():
    facts, _ = ask(NAME, Subject(IN_FILE), website([row(), row(ISIN=RATED, CreditRating="CARE D")]))
    assert [one.grade for one in facts.ratings] == ["AA+"]
    assert ask(NAME, Subject("INE000A00006"), website(RATINGS[RATED]))[0] is None


@pytest.mark.parametrize(
    ("ratings", "event"),
    [
        (reply({}, status=503), "source_blocked"),
        (reply({"rows": []}), "source_drift"),
        (reply([{key: value for key, value in row().items() if key != "CreditRating"}]), "source_drift"),
        (web_double.Response(200, content=b"<html>new page</html>", headers={"Content-Type": "text/html"}), None),
    ],
)
def test_FEAT009_XC39_TC157_a_broken_rating_list_keeps_the_other_facts_and_is_named(events, ratings, event):
    facts, _ = ask(NAME, Subject(IN_FILE), website(ratings))
    assert (facts.coupon_percent, facts.ratings) == (Decimal("10.04"), ())
    named = [name for name, fields in events if fields.get("source") == NAME and name.startswith("source_")]
    assert named
    assert event is None or event in named


def test_FEAT009_XC39_TC157_a_silent_rating_list_never_means_that_the_bond_is_unknown():
    with pytest.raises(SourceFailed):
        ask(NAME, Subject("INE000A00006"), website(reply({}, status=503)))


@pytest.mark.parametrize(
    "broken", [{"file": "a,b\n1,2\n"}, {"reports": {}}, {"reports": []}, {"reports": reply({}, status=503)}]
)
def test_FEAT009_XC39_TC157_a_broken_daily_file_keeps_the_rating_and_is_named(events, broken):
    facts, _ = ask(NAME, Subject(RATED), website(RATINGS[RATED], **broken))
    assert facts.ratings[0].grade == "AA+"
    assert [name for name, fields in events if fields.get("source") == NAME and name.startswith("source_")]
    with pytest.raises(SourceFailed):
        ask(NAME, Subject(IN_FILE), website([], **broken))


@pytest.mark.parametrize("words", ["CARE PP MLD A-", "CARE PP-MLD A-", "PP MLD A-"])
def test_FEAT009_XC39_TC154_a_market_linked_rating_is_read(words):
    assert grade(words) == "A-"


def test_FEAT009_XC39_TC154_the_company_of_the_rating_list_joins_the_daily_file():
    facts = ask(NAME, Subject(IN_FILE), website([row(CompanyName="Joined Limited")]))[0]
    assert (facts.company, facts.isin) == ("Joined Limited", IN_FILE)
    assert facts.coupon_percent is not None
