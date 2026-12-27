"""One agency has many names: long, short, old spellings. It stays one agency on every page (walk 15, F4)."""

import datetime as dt
from dataclasses import replace

import pytest
from backend.src.features.sync.gateways.rating_rows import Said, rating_row
from backend.src.features.sync.rules import Rating
from stored import ISIN, d, whole_bond

LONG = "Brickwork Ratings India Private Limited"
NAMES = {
    "crisil": ["CRISIL", "Crisil Ratings", "CRISIL RATINGS LIMITED", "CRISIL Limited", "Crisil Ratings Ltd."],
    "icra": ["ICRA", "ICRA Limited", "ICRA LTD", "[ICRA]"],
    "care": ["CARE", "CARE Ratings", "CARE RATINGS LIMITED", "CareEdge Ratings", "CareEdge"],
    "acuite": ["Acuite", "Acuité", "ACUITE RATINGS & RESEARCH LIMITED", "Acuité Ratings and Research Limited"],
    "indiaRatings": [
        "IND",
        "Ind-Ra",
        "India Ratings",
        "India Ratings & Research",
        "INDIA RATINGS AND RESEARCH PVT LTD",
    ],
}
UNCODED = {
    "brickwork": [LONG, "BRICKWORK RATINGS INDIA PVT. LTD.", "Brickwork Ratings", "Brickwork", "BWR", "Brickwork BWR"],
    "infomerics": [
        "Infomerics Valuation and Rating Pvt. Ltd",
        "INFOMERICS VALUATION AND RATINGS PRIVATE LIMITED",
        "Infomerics Valuation and Rating Limited",
        "Infomerics Ratings",
        "Infomerics",
        "IVR",
    ],
    "new agency": ["New Agency", "New Agency Ratings Limited", "NEW AGENCY RATINGS PVT LTD"],
}


def named(name, grade, on=None):
    return rating_row(Said(grade, name, on=on))[1]


def look(engine, *answers):
    return engine.fetch(*answers).json


@pytest.mark.parametrize(("code", "name"), [(code, name) for code, names in NAMES.items() for name in names])
def test_FEAT237_AC6_TC84_every_known_name_of_an_agency_gives_its_code(code, name):
    found = named(name, "AA")
    assert (found.agency, found.name) == (code, None)


@pytest.mark.parametrize(("short", "name"), [(short, name) for short, names in UNCODED.items() for name in names])
def test_FEAT237_AC6_TC84_every_name_of_an_agency_without_a_code_is_one_agency(engine, short, name):
    body = look(
        engine,
        whole_bond(
            "nse", named(LONG if short == "brickwork" else short, "AA+", d(1)), Rating("AA", "crisil", text="AA")
        ),
        whole_bond("grip", named(name, "AA+")),
    )
    rows = [(one["agency"], one["agencyName"], one["ratedOn"]) for one in body["agencyRatings"]]
    assert sorted(rows, key=str) == [("crisil", None, None), ("other", short, d(1).isoformat())]


def test_FEAT237_AC6_TC84_a_worse_grade_under_another_name_is_never_lost(engine):
    body = look(engine, whole_bond("nse", named(LONG, "AA+", d(1))), whole_bond("grip", named("Brickwork", "BB")))
    assert (body["rating"], body["agency"], body["agencyName"]) == ("BB", "other", "brickwork")
    assert engine.save(risk=None).json["refusal"]["waitSeconds"] == 30


def test_FEAT237_AC6_TC84_two_agencies_with_other_names_stay_two(engine):
    body = look(engine, whole_bond("nse", named("Brickwork", "AA", d(1)), named("Infomerics", "AA", d(1))))
    assert {one["agencyName"] for one in body["agencyRatings"]} == {"brickwork", "infomerics"}


def test_FEAT237_AC6_TC84_a_withdrawal_under_the_long_name_ends_the_short_one(engine):
    look(engine, whole_bond("grip", named("Brickwork", "AA")))
    engine.phone.now += dt.timedelta(days=1)
    body = look(engine, whole_bond("nse", ended_ratings=(named(LONG, "AA", d(2)),)))
    assert body["rating"] is None


def test_FEAT006_AC1_TC1_one_alert_when_the_name_changes(engine):
    lowered = [named(LONG, "A", d(1))], (named(LONG, "AA", d(1, 1)),)
    engine.saved(whole_bond("nse", *lowered[0], earlier_ratings=lowered[1]))
    engine.phone.run("UPDATE alert SET agency_name = 'brickwork ratings india private limited'")
    engine.websites(
        whole_bond("nse", named("Brickwork", "A", d(1)), earlier_ratings=(named("Brickwork", "AA", d(1, 1)),))
    )
    engine.phone.service(engine.answers).look_up(ISIN, "refreshIcon")
    assert engine.phone.rows("SELECT count(*), sum(ended_at IS NULL) FROM alert") == [(1, 1)]


NSE_ROWS = (("BWR AA +", d(1, 12, 2023)), ("BWR AA +", d(13, 3, 2024)), ("BWR AA+", d(19, 8, 2026)))


def test_FEAT237_AC5_TC108_the_real_rows_of_nse_have_their_grade():
    assert [named(LONG, text, on).grade for text, on in NSE_ROWS] == ["AA+"] * 3


def test_FEAT006_AC1_TC1_a_newer_grade_with_a_blank_shows_and_alerts_once(engine):
    old, new = named(LONG, "BWR AA+", d(1, 1)), named(LONG, "BWR A +", d(1, 11))
    engine.saved(whole_bond("nse", old))
    for _ in range(2):
        engine.phone.now += dt.timedelta(minutes=1)
        body = look(engine, whole_bond("nse", new, earlier_ratings=(old,)))
        assert body["rating"] == "A+"
    assert engine.phone.rows("SELECT old_grade, new_grade FROM alert") == [("AA+", "A+")]


@pytest.mark.parametrize(("known_before_the_save", "alerts"), [(True, 0), (False, 1)])
def test_FEAT006_AC1_TC2_a_row_stored_without_a_grade_is_no_news(engine, known_before_the_save, alerts):
    """An older reader stored "BWR A +" without a grade. The next Sync reads it: the grade shows, no late alert."""
    old, new = named(LONG, "BWR AA+", d(1, 1)), named(LONG, "BWR A +", d(1, 11))
    unread = whole_bond("nse", replace(new, grade=None), earlier_ratings=(old,))
    engine.saved(unread if known_before_the_save else whole_bond("nse", old))
    for _ in range(2):
        engine.phone.now += dt.timedelta(minutes=1)
        assert look(engine, whole_bond("nse", new, earlier_ratings=(old,)))["rating"] == "A+"
    assert engine.phone.rows("SELECT count(*) FROM alert") == [(alerts,)]
    assert engine.bonds().json["items"][0]["status"] == "Danger"
