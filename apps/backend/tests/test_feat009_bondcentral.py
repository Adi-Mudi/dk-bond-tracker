import copy
import datetime as dt
import json
from decimal import Decimal

import pytest
import web_double
from backend.src.features.sync.gateways.client import APPROVED_HOSTS
from backend.src.features.sync.rules import Rating, SourceFacts, SourceFailed, Subject
from sources import SAMPLES, ask, engine, reply
from stored import first_fetch
from test_feat009_indiabondinfo import BONDS as SAME_BONDS
from test_feat009_indiabondinfo import website as india_bond_info

NAME = "bondcentral"
TODAY = dt.date(2026, 12, 25)
BONDS = {
    "half_yearly": ("INE053F09EO6", "10.04", "halfYearly", 15, "2027-06-07", 100_000_000, True, "listed", "AAA"),
    "yearly": ("INE091D11147", "0.4", "annual", 15, "2027-10-15", 100_000_000, False, "listed", "BBB-(CE)"),
    "quarterly": ("INE354H07130", "9", "quarterly", 31, "2027-03-31", 50_000_000, True, "listed", "AAA"),
    "monthly": ("INE04HY07344", "12", "monthly", 16, "2028-10-16", 10_000_000, True, "listed", "A-"),
    "at_maturity": ("INE530B08110", "0", "atMaturity", None, "2028-06-24", 100_000, False, "listed", "AA+"),
    "unlisted_unrated": ("INE002Z08143", "0", "atMaturity", None, "2028-09-30", 10_000, False, "unlisted", None),
    "matured": ("INE836B07881", "10.25", "monthly", 22, "2026-08-21", 10_000_000, True, "listed", "A"),
}


def saved(bond):
    return json.loads((SAMPLES / NAME / f"{bond}__security.json").read_text(encoding="utf-8"))


def look_up(bond, change=None):
    body = copy.deepcopy(saved(bond))
    if change:
        change(body["data"][0])
    return ask(NAME, Subject(BONDS[bond][0]), lambda request: reply(body))


@pytest.mark.parametrize("bond", BONDS)
def test_FEAT009_XC38_TC150_every_kind_of_bond_is_read(bond):
    isin, rate, pays, credit_day, ends, face, secured, listing, rating = BONDS[bond]
    facts, site = look_up(bond)
    assert (facts.isin, facts.source, facts.coupon_percent) == (isin, NAME, Decimal(rate))
    assert (facts.payout_cycle, facts.credit_day) == (pays, credit_day)
    assert facts.maturity_on == dt.date.fromisoformat(ends)
    assert (facts.face_value_minor, facts.secured, facts.listing_status) == (face, secured, listing)
    assert (facts.ratings[0].grade if facts.ratings else None) == rating
    assert facts.unrated is (rating is None)
    assert [call.url.params["isin"] for call in site.calls] == [isin]


@pytest.mark.parametrize("bond", ["half_yearly", "yearly", "quarterly", "at_maturity", "unlisted_unrated"])
def test_FEAT009_XC38_TC151_it_says_the_same_as_india_bond_info(bond):
    isin = SAME_BONDS[bond][0]
    first, _ = ask("indiabondinfo", Subject(isin), india_bond_info(bond))
    backup, _ = look_up(bond)
    for name in ("company", "coupon_percent", "payout_cycle", "credit_day", "maturity_on", "face_value_minor"):
        assert getattr(backup, name) == getattr(first, name), name
    assert (backup.secured, backup.unrated) == (first.secured, first.unrated)
    known = {(one.agency, one.grade, one.rated_on) for one in first.ratings}
    assert {(one.agency, one.grade, one.rated_on) for one in backup.ratings} <= known


def test_FEAT009_XC38_TC152_without_india_bond_info_the_danger_still_shows():
    backup, _ = look_up("unlisted_unrated")
    found = first_fetch("INE002Z08143", [backup], TODAY)
    assert (found.unrated, found.rating, found.facts.secured) == (True, None, False)
    assert found.given_by["secured"] == NAME


def test_FEAT009_XC38_TC153_an_unknown_bond_is_not_found():
    facts, _ = ask(NAME, Subject("INE000A00006"), lambda request: reply(saved("not_found"), 404))
    assert facts is None
    facts, _ = ask(NAME, Subject("INE000A00006"), lambda request: reply({"data": []}))
    assert facts is None


def test_FEAT009_XC38_TC153_a_fault_of_the_website_is_a_failure_and_not_an_empty_answer():
    with pytest.raises(SourceFailed) as failed:
        ask(NAME, Subject("INE721A07NU1"), lambda request: web_double.Response(500, text="Internal Server Error"))
    assert failed.value.kind == "server_error"


@pytest.mark.parametrize(
    "change",
    [
        lambda row: row["data"].pop("rated_unrated"),
        lambda row: row["data"].pop("ratings"),
        lambda row: row["data"].update(ratings="AAA"),
        lambda row: row["data"].update(issuer=None),
        lambda row: row["data"].update(isin="INE999X99999"),
        lambda row: row.update(data=None),
    ],
)
def test_FEAT009_XC38_TC153_a_changed_page_is_a_failure(change):
    with pytest.raises(SourceFailed) as failed:
        look_up("half_yearly", change)
    assert failed.value.kind == "layout_changed"


def test_FEAT009_XC38_TC153_a_bond_that_is_called_unrated_but_has_a_rating_is_rated():
    facts, _ = look_up("half_yearly", lambda row: row["data"].update(rated_unrated="Unrated"))
    assert (facts.unrated, facts.ratings[0].grade) == (False, "AAA")


def test_FEAT009_XC38_the_engine_tells_its_real_name():
    _, site = look_up("half_yearly")
    assert site.calls[0].headers["User-Agent"] == "DK Bond Alert (Android app)"
    assert site.calls[0].url.host in APPROVED_HOSTS
    assert engine(NAME).config.priority == 2


def test_FEAT009_XC38_TC153_an_agency_without_letters_is_no_rating():
    facts, _ = look_up("half_yearly", lambda row: row["data"]["ratings"][0].update(cra_rating=None))
    assert (facts.ratings, facts.unrated) == ((), False)


def test_FEAT009_XC38_TC152_with_equal_grades_the_newest_agency_shows():
    backup, _ = look_up("half_yearly")
    newer = Rating("AAA", "icra", None, dt.date(2026, 12, 1))
    other = SourceFacts(source="icra", isin="INE053F09EO6", company=backup.company, ratings=(newer,))
    found = first_fetch("INE053F09EO6", [backup, other], TODAY)
    assert (found.rating.agency, found.rating.rated_on) == ("icra", dt.date(2026, 12, 1))
