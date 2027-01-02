"""What a silent website may not lose: the name that all bonds of an issuer share, a warning on a page that cannot be
read, and the facts of a rating agency that nobody asked (FEAT-237 XC-18, task 699)."""

import datetime as dt
import json
from decimal import Decimal

import pytest
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.ids import new_id
from stored import ISIN, Phone, d, says

SECOND = "INE000X07011"  # another bond of the same issuer
ALPHA, BETA = "Alpha Limited", "Beta Limited"
NEXT_DAY = dt.timedelta(hours=13)  # a bond that was only looked up stays 24 hours
FAILS = SourceFailed("timeout")


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def name_of(phone, isin):
    """The name the bond shows, its website and the day on which that one last said it."""
    row = "SELECT c.company_name, b.field_sources, b.field_days FROM bond_instrument b"
    row += " JOIN issuer_company c ON c.id = b.issuer_company_id WHERE b.isin = ?"
    name, sources, days = phone.rows(row, isin)[0]
    return name, json.loads(sources).get("company_name"), json.loads(days).get("company_name")


def called(website, name, isin=ISIN):
    return says(website, company=name, isin=isin)


def second(phone, name=BETA, **others):
    return phone.fetch(called("nsdl", name, SECOND), isin=SECOND, **others)


# (1) one name for all bonds of an issuer


@pytest.mark.parametrize("saved", [False, True], ids=["new", "saved already with NSDL"])
@pytest.mark.parametrize("kind", ["timeout", "blocked", "layout_changed"])
def test_FEAT237_XC18_TC138_the_shared_name_stays_while_a_website_of_any_bond_is_silent(phone, saved, kind):
    if saved:
        second(phone, ALPHA)
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    found = second(phone, cdsl=SourceFailed(kind))
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (ALPHA, "cdsl", d(20))
    assert "company" in found.older
    assert name_of(phone, ISIN) == name_of(phone, SECOND) == (ALPHA, "cdsl", "2026-12-20")
    assert phone.history("company_name") == []


def test_FEAT237_XC18_TC138_the_shared_name_changes_with_its_website_on_every_bond(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    assert second(phone).facts.company == BETA, "CDSL does not know the second bond: it is not silent"
    assert name_of(phone, ISIN) == name_of(phone, SECOND) == (BETA, "nsdl", "2026-12-21")
    phone.fetch(called("bse", "Gamma Limited"), cdsl=FAILS)
    assert name_of(phone, SECOND)[:2] == ("Gamma Limited", "bse"), "CDSL no longer gives the name that is shown"


def test_FEAT237_XC18_TC138_a_name_that_is_only_written_another_way_moves_no_website(phone):
    phone.fetch(called("cdsl", ALPHA))
    second(phone, "ALPHA LTD")
    assert name_of(phone, ISIN)[:2] == (ALPHA, "cdsl")
    assert name_of(phone, SECOND)[:2] == (ALPHA, "nsdl")


def test_FEAT237_XC18_TC138_a_website_that_says_the_shared_name_today_stays_its_website(phone):
    phone.fetch(called("cdsl", ALPHA))
    second(phone, ALPHA)
    phone.now += NEXT_DAY
    found = second(phone, ALPHA, cdsl=FAILS)
    assert (found.given_by["company"], found.said_on["company"], found.older) == ("nsdl", d(21), ())
    found = phone.fetch(called("bse", BETA, SECOND), called("nsdl", ALPHA, SECOND), isin=SECOND, cdsl=FAILS)
    assert found.facts.company == ALPHA, "one that says it does not take the place of the silent one"
    assert name_of(phone, ISIN) == (ALPHA, "cdsl", "2026-12-20")


def test_FEAT237_XC18_TC138_a_bond_without_a_name_of_its_own_shows_who_gave_the_shared_one(phone):
    phone.fetch(called("cdsl", ALPHA))
    found = phone.fetch(says("bse", isin=SECOND, coupon_percent=Decimal(9)), isin=SECOND)
    assert (found.facts.company, found.given_by["company"], found.said_on["company"]) == (ALPHA, "cdsl", d(20))


def test_FEAT237_XC18_TC138_of_two_silent_websites_each_bond_keeps_its_own(phone):
    phone.fetch(called("cdsl", ALPHA))
    phone.now += NEXT_DAY
    second(phone, ALPHA)
    silent = {"cdsl": FAILS, "nsdl": FAILS}
    assert phone.fetch(called("bse", BETA), **silent).given_by["company"] == "cdsl"
    assert phone.fetch(called("bse", BETA, SECOND), isin=SECOND, **silent).given_by["company"] == "nsdl"


def test_FEAT237_XC18_TC138_a_silent_website_keeps_only_the_name_of_its_own_issuer(phone):
    phone.fetch(called("cdsl", "Other Limited", "INE111Y01234"), isin="INE111Y01234")
    phone.fetch(called("bse", ALPHA))
    assert second(phone, cdsl=FAILS).facts.company == BETA


def test_FEAT237_XC18_TC138_a_bond_of_another_issuer_and_an_empty_one_are_left_alone(phone):
    other, empty = "INE111Y01234", "INE000X05015"
    phone.fetch(called("cdsl", "Other Limited", other), isin=other)
    phone.fetch(called("cdsl", ALPHA))
    phone.run(
        "INSERT INTO bond_instrument (id, isin, issuer_company_id, created_at, updated_at)"
        " SELECT ?, ?, issuer_company_id, last_fetched_at, last_fetched_at FROM bond_instrument WHERE isin = ?",
        new_id(1),
        empty,
        ISIN,
    )
    second(phone)
    assert name_of(phone, other)[:2] == ("Other Limited", "cdsl")
    assert phone.rows("SELECT field_sources, field_days FROM bond_instrument WHERE isin = ?", empty) == [(None, None)]
