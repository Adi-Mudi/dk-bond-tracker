"""What a silent website may not lose: the name that all bonds of an issuer share, a warning on a page that cannot be
read, and the facts of a rating agency that nobody asked (FEAT-237 XC-18, task 699)."""

import datetime as dt
import json
from decimal import Decimal

import pytest
import test_feat237_cdsl as cdsl
import web_double
from backend.src.features.sync import joining
from backend.src.features.sync.rules import SourceFacts, SourceFailed, Subject
from backend.src.shared.errors import UpstreamFailed
from backend.src.shared.ids import new_id
from sources import ask
from stored import ISIN, Phone, d, says
from test_feat009_bondcentral import SAME_BONDS
from test_feat009_indiabondinfo import website as india_bond_info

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


# (2) a website whose page with the warnings cannot be read


def unreadable(file, page):
    return page if file == "summary.html" else "<html>search</html>"


def test_FEAT237_XC18_TC139_cdsl_says_when_its_page_with_the_warnings_is_missing():
    short, _ = ask(cdsl.NAME, cdsl.BOND, cdsl.website(unreadable))
    full, _ = ask(cdsl.NAME, cdsl.BOND, cdsl.website())
    assert (short.coupon_percent, short.partly, full.partly) == (Decimal("8.82"), True, False)


def test_FEAT237_XC18_TC139_india_bond_info_without_its_page_of_the_bond_too():
    bond, saved = Subject(SAME_BONDS["quarterly"][0]), india_bond_info("quarterly")

    def without_the_bond(request):
        found = saved(request)
        missing = web_double.Response(400, text="No Record Found")
        return missing if b'"instrumentsVo"' in found.content else found

    assert [ask("indiabondinfo", bond, one)[0].partly for one in (saved, without_the_bond)] == [False, True]


@pytest.mark.parametrize(
    ("name", "warning", "other"),
    [("secured", False, True), ("can_end_early", True, False)],
)
def test_FEAT237_XC18_TC139_a_page_that_cannot_be_read_takes_no_warning_back(phone, name, warning, other):
    phone.fetch(says("indiabondinfo", **{name: warning}))
    taken_back = says("indiabondinfo", **{name: other})
    found = phone.fetch(taken_back, says("cdsl", partly=True, coupon_percent=Decimal(8)))
    assert (getattr(found.facts, name), found.facts.coupon_percent) == (warning, Decimal(8))
    assert getattr(phone.fetch(taken_back, says("cdsl")).facts, name) is other


def test_FEAT237_XC18_TC139_a_date_read_from_a_short_page_does_not_end_a_bond_without_an_end(phone):
    phone.fetch(says("cdsl", no_end_date=True))
    dated = {"maturity_on": d(19, 1, 2031)}
    assert phone.fetch(says("cdsl", partly=True, **dated)).facts.no_end_date
    assert phone.fetch(says("cdsl", **dated)).facts.maturity_on == d(19, 1, 2031)


def test_FEAT237_XC18_TC139_every_other_fact_of_the_short_page_is_used(phone):
    phone.fetch(says("cdsl", coupon_percent=Decimal(9), payout_cycle="monthly"))
    found = phone.fetch(says("cdsl", partly=True, coupon_percent=Decimal(8)), says("bse", payout_cycle="annual"))
    assert (found.facts.coupon_percent, found.facts.payout_cycle, found.older) == (Decimal(8), "annual", ())


# (3) a rating agency is asked only when a website names the company


def test_FEAT237_XC18_TC140_the_facts_of_an_agency_that_was_not_asked_stay(phone):
    phone.fetch(called("nsdl", ALPHA), says("crisil", coupon_percent=Decimal(9)))
    found = phone.fetch(says("bse", coupon_percent=Decimal(8)))
    assert (found.facts.coupon_percent, found.given_by["coupon_percent"]) == (Decimal(9), "crisil")
    assert phone.history("coupon_percent") == []
    last = (
        "SELECT run_outcome, sources_failed, error_code, error_detail FROM fetch_run ORDER BY started_at DESC LIMIT 1"
    )
    assert phone.rows(last) == [("succeeded", 0, None, None)]
    asked = "SELECT count(*) FROM source_snapshot s JOIN data_source d ON d.id = s.data_source_id WHERE d.source_code = 'crisil'"
    assert phone.rows(asked) == [(1,)], "only the first Fetch asked it"
    found = phone.fetch(called("nsdl", ALPHA), says("bse", coupon_percent=Decimal(8)))
    assert found.facts.coupon_percent == Decimal(8), "asked, and it does not know the bond"


def test_FEAT237_XC18_TC140_an_agency_that_was_not_asked_changes_no_error(phone):
    assert phone.fetch() is None
    with pytest.raises(UpstreamFailed):
        phone.fetch(nsdl=FAILS)
    assert phone.rows("SELECT run_outcome, error_code FROM fetch_run ORDER BY started_at") == [
        ("succeeded", None),
        ("failed", "fetchFailed"),
    ]


# (4) and (5) two rules that had no test


@pytest.mark.parametrize("source", ["", "oldApp"])
def test_FEAT237_XC18_TC141_a_warning_of_the_old_app_is_replaced_by_what_a_website_says(source):
    warned = {"secured": False, "can_end_early": True, "payment_rank": "perpetual", "no_end_date": True}
    sources = dict.fromkeys(("secured", "can_end_early", "payment_rank", "maturity_on"), source)
    stored = joining.Stored(SourceFacts("stored", ISIN, **warned), sources, fetched=True)
    said = {"secured": True, "can_end_early": False, "payment_rank": "senior", "maturity_on": d(19, 1, 2031)}
    found = joining.join(stored, [says("nsdl", **said)], d(20), 1)
    assert {name: getattr(found.facts, name) for name in said} == said
    assert (found.facts.no_end_date, set(found.sources.values())) == (None, {"nsdl"})


def test_FEAT237_XC18_TC142_a_website_moves_its_own_call_day_later(phone):
    def call(website, year):
        return says(website, can_end_early=True, call_days=(d(1, 6, year),))

    phone.fetch(says("cdsl", can_end_early=True))
    assert phone.fetch(call("nsdl", 2028), cdsl=FAILS).facts.call_days == (d(1, 6, 2028),)
    found = phone.fetch(call("nsdl", 2030), cdsl=FAILS)
    assert (found.facts.call_days, found.given_by["call_days"]) == ((d(1, 6, 2030),), "nsdl")
    assert found.given_by["can_end_early"] == "cdsl"
