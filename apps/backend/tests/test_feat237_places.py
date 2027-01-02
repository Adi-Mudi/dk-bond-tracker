"""A saved fact does not jump when its website is silent (issue 699, rule 2; seen at INE062A08413, issue 537).

Only a website of the same or an earlier place replaces it; a later one fills an empty fact. A warning keeps the place the
merge gives it: any website may warn, and only the website that warned takes it back. The rating has its own rule."""

import datetime as dt
import json
from decimal import Decimal

import pytest
from backend.src.features.sync.rules import SourceFailed
from stored import Phone, bond_a, d, rated, says, whole_bond

SILENT = SourceFailed("timeout")
FIRST, LATER = "indiabondinfo", "nsdl"
ONE_OF_EACH = {  # a fact, the word of the first website, the word of a later one, and a new word of the first one
    "company": ("Example Finance Limited", "Example Capital Limited", "Example Money Limited"),
    "bond_name": ("A", "B", "C"),
    "series": ("I", "II", "III"),
    "exchange": ("NSE", "BSE", "MSE"),
    "issuer_type": ("ncd", "corporate_bond", "sdi"),
    "coupon_percent": (Decimal("9.50"), Decimal("9.60"), Decimal("9.70")),
    "face_value_minor": (10_000_000, 100_000, 1_000_000),
    "payout_cycle": ("monthly", "annual", "quarterly"),
    "start_on": (d(1, 1, 2022), d(2, 1, 2022), d(3, 1, 2022)),
    "maturity_on": (d(19, 1, 2032), d(20, 1, 2032), d(21, 1, 2032)),
    "listing_status": ("listed", "unlisted", "unlisted"),
    "credit_day": (19, 20, 21),
}


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def sources(phone):
    return json.loads(phone.rows("SELECT field_sources FROM bond_instrument")[0][0])


def changes(phone):
    return phone.rows("SELECT changed_field, old_value, new_value FROM instrument_change ORDER BY changed_at, 1")


def test_FEAT237_XC16_TC111_the_bond_of_issue_537_keeps_its_issuer_type(phone):
    """India Bond Info says NCD, NSDL and Grip say Corporate bond; India Bond Info is silent once."""
    others = [says(name, issuer_type="corporate_bond", face_value_minor=10_000_000) for name in ("nsdl", "grip")]
    shown = []
    for silent in (False, True, False, True):
        if silent:
            found = phone.fetch(*others, indiabondinfo=SILENT)
        else:
            found = phone.fetch(bond_a(issuer_type="ncd"), *others)
        shown.append((found.facts.issuer_type, found.given_by["issuer_type"], "issuer_type" in found.older))
    assert shown == [("ncd", "indiabondinfo", False), ("ncd", "indiabondinfo", True)] * 2
    assert changes(phone) == []


@pytest.mark.parametrize("fact", ONE_OF_EACH)
def test_FEAT237_XC16_TC111_no_fact_jumps_when_its_first_website_is_silent(phone, fact):
    first, later, _ = ONE_OF_EACH[fact]
    phone.fetch(says(FIRST, **{fact: first}), says(LATER, **{fact: later}))
    before = phone.content("issuer_company"), sources(phone)
    found = phone.fetch(says(LATER, **{fact: later}), indiabondinfo=SILENT)
    assert (getattr(found.facts, fact), found.given_by[fact]) == (first, FIRST)
    assert (phone.content("issuer_company"), sources(phone), changes(phone)) == (*before, [])


@pytest.mark.parametrize("fact", ONE_OF_EACH)
def test_FEAT237_XC16_TC112_an_empty_fact_is_filled_and_then_the_earlier_website_takes_it(phone, fact):
    first, later, _ = ONE_OF_EACH[fact]
    phone.fetch(says("bse", bond_name="A") if fact != "bond_name" else says("bse", series="I"))
    found = phone.fetch(says(LATER, **{fact: later}), indiabondinfo=SILENT)
    assert (getattr(found.facts, fact), found.given_by[fact]) == (later, LATER)
    found = phone.fetch(says(FIRST, **{fact: first}), says(LATER, **{fact: later}))
    assert (getattr(found.facts, fact), found.given_by[fact]) == (first, FIRST)


@pytest.mark.parametrize("fact", ONE_OF_EACH)
def test_FEAT237_XC16_TC112_a_new_word_of_the_first_website_is_taken_at_once(phone, fact):
    first, later, new = ONE_OF_EACH[fact]
    phone.fetch(says(FIRST, **{fact: first}), says(LATER, **{fact: later}))
    found = phone.fetch(says(FIRST, **{fact: new}), says(LATER, **{fact: later}))
    assert (getattr(found.facts, fact), found.given_by[fact], found.stale) == (new, FIRST, False)
    assert len(changes(phone)) == (fact != "company" or 1)


def test_FEAT237_XC16_TC112_the_same_later_website_may_correct_itself(phone):
    phone.fetch(says(LATER, coupon_percent=Decimal("9.50")))
    found = phone.fetch(says(LATER, coupon_percent=Decimal("9.60")), says("bse"))
    assert found.facts.coupon_percent == Decimal("9.60")


def test_FEAT237_XC16_TC113_a_later_website_that_says_the_same_confirms_and_does_not_take_over(phone):
    """Not old data, for somebody said it today; and still the fact of the first website, with its own day."""
    phone.fetch(bond_a(), says(LATER, coupon_percent=Decimal("9.50")))
    found = phone.fetch(
        bond_a(LATER, coupon_percent=Decimal("9.50")), says("bse", coupon_percent=Decimal("9.60")), indiabondinfo=SILENT
    )
    assert (found.older, found.given_by["coupon_percent"]) == ((), FIRST)
    assert found.said_on["coupon_percent"] <= phone.now.date()
    found = phone.fetch(bond_a(LATER, coupon_percent=Decimal("9.60")), indiabondinfo=SILENT)
    assert (found.facts.coupon_percent, found.older) == (Decimal("9.50"), ("coupon_percent",))


@pytest.mark.parametrize("gone", ["gone", "oldApp", "owner", ""])
def test_FEAT237_XC16_TC114_a_website_out_of_use_holds_no_fact(phone, gone):
    phone.fetch(bond_a())
    phone.run("UPDATE bond_instrument SET field_sources = ?", json.dumps({"coupon_percent": gone} if gone else {}))
    found = phone.fetch(says("goldenpi", coupon_percent=Decimal("9.60")))
    assert (found.facts.coupon_percent, found.given_by["coupon_percent"]) == (Decimal("9.60"), "goldenpi")


WARNINGS = {  # the calm word and the warning, as the merge orders them
    "secured": (True, False),
    "can_end_early": (False, True),
    "payment_rank": ("senior", "subordinated"),
    "deep_discount": (None, True),
}


@pytest.mark.parametrize("fact", WARNINGS)
def test_FEAT237_XC16_TC115_a_warning_of_a_later_website_comes_through(phone, fact):
    calm, warning = WARNINGS[fact]
    phone.fetch(says(FIRST, **{fact: calm}), says("bse"))
    found = phone.fetch(says("goldenpi", **{fact: warning}), indiabondinfo=SILENT)
    assert (getattr(found.facts, fact), found.given_by[fact]) == (warning, "goldenpi")


@pytest.mark.parametrize("fact", WARNINGS)
def test_FEAT237_XC16_TC115_a_warning_stays_while_the_website_that_gave_it_is_silent(phone, fact):
    """Also when an earlier website says the opposite: otherwise the sign would come and go with the silence."""
    calm, warning = WARNINGS[fact]
    phone.fetch(says(FIRST, **{fact: calm}), says("goldenpi", **{fact: warning}))
    for silent in (SILENT, None, says("goldenpi")):
        found = phone.fetch(says(FIRST, **{fact: calm}), goldenpi=silent)
        assert (getattr(found.facts, fact), found.given_by[fact]) == (warning, "goldenpi")
    assert changes(phone) == []


@pytest.mark.parametrize("fact", ["secured", "can_end_early", "payment_rank"])
def test_FEAT237_XC16_TC115_a_later_website_never_takes_a_warning_back(phone, fact):
    calm, warning = WARNINGS[fact]
    phone.fetch(says(FIRST, **{fact: warning}), says(LATER, **{fact: calm}))
    found = phone.fetch(says(LATER, **{fact: calm}), indiabondinfo=SILENT)
    assert (getattr(found.facts, fact), found.given_by[fact]) == (warning, FIRST)
    assert changes(phone) == []


def test_FEAT237_XC16_TC115_a_deep_discount_once_said_is_never_taken_back(phone):
    """A website says it or says nothing, so nothing takes it back: not its own website and no other one."""
    phone.fetch(says(FIRST), says("goldenpi", deep_discount=True))
    for answers in ([says("goldenpi")], [says(FIRST), says("goldenpi")], [says("nsdl", deep_discount=True)]):
        found = phone.fetch(*answers)
        assert found.facts.deep_discount is True


def test_FEAT237_XC16_TC115_an_earlier_call_day_of_a_later_website_waits_behind_the_saved_one(phone):
    """The saved day stays with its website, and so does the day on which it was said, which the Details show."""
    phone.fetch(says(FIRST, can_end_early=True, call_days=(d(1, 6, 2029),)))
    first = phone.now.date()
    phone.now += dt.timedelta(days=2)
    found = phone.fetch(says(LATER, can_end_early=True, call_days=(d(1, 3, 2028),)), indiabondinfo=SILENT)
    assert found.facts.call_days == (d(1, 6, 2029),)
    for fact in ("can_end_early", "call_days"):
        assert (found.given_by[fact], found.said_on[fact]) == (FIRST, first)


def test_FEAT237_XC16_TC115_a_saved_call_day_that_has_passed_holds_no_place(phone):
    """Then the coming day of a later website shows in the same Fetch, also when the first website says the old day again."""
    passed, coming = (d(21),), (d(1, 3, 2028),)
    for again in ({"indiabondinfo": SILENT}, {"indiabondinfo": says(FIRST, can_end_early=True, call_days=passed)}):
        phone.run("DELETE FROM source_snapshot")
        phone.run("DELETE FROM bond_instrument")
        phone.now = phone.now.replace(day=20)
        phone.fetch(says(FIRST, can_end_early=True, call_days=passed))
        phone.now = phone.now.replace(day=22)
        found = phone.fetch(says(LATER, can_end_early=True, call_days=coming), **again)
        assert (found.facts.can_end_early, found.facts.call_days, found.given_by["call_days"]) == (True, coming, LATER)


def test_FEAT237_XC16_TC115_a_call_day_of_today_has_not_passed(phone):
    phone.fetch(says(FIRST, can_end_early=True, call_days=(d(21),)))
    phone.now = phone.now.replace(day=21)
    found = phone.fetch(says(LATER, can_end_early=True, call_days=(d(1, 3, 2028),)), indiabondinfo=SILENT)
    assert found.facts.call_days == (d(21),)


def test_FEAT237_XC16_TC115_the_details_show_the_older_date_of_the_saved_call_day(engine):
    """No mark on the form: the date in the Details is enough (decided on 2027-01-02)."""
    engine.fetch(whole_bond(FIRST, rated("AA", "care", d(1)), can_end_early=True, call_days=(d(1, 6, 2029),)))
    bond = engine.saved()["id"]
    engine.phone.now = engine.phone.now.replace(day=22)
    later = whole_bond(LATER, rated("AA", "care", d(1)), can_end_early=True, call_days=(d(1, 3, 2028),))
    for facts in (engine.fetch(later).json, engine.detail(bond).json["facts"]):
        assert facts["earlyEnd"] == {"from": "2029-06-01"}
        assert (facts["factSources"]["earlyEnd"], facts["factDays"]["earlyEnd"]) == (FIRST, "2026-12-20")
        assert "earlyEnd" not in facts["olderFacts"]


@pytest.mark.parametrize("fact", ["secured", "can_end_early", "payment_rank"])
def test_FEAT237_XC16_TC115_only_the_website_that_warned_takes_its_warning_back(phone, fact):
    calm, warning = WARNINGS[fact]
    phone.fetch(says(FIRST, **{fact: calm}), says("goldenpi", **{fact: warning}))
    found = phone.fetch(says(FIRST, **{fact: calm}), says("goldenpi", **{fact: calm}))
    assert (getattr(found.facts, fact), found.given_by[fact]) == (calm, FIRST)


def test_FEAT237_XC16_TC116_the_cover_stays_together(phone):
    """The percent of one website never stands beside the kind or the words of another one."""
    whole = {"secured": True, "cover_percent": Decimal(110), "cover_kind": "principalAndInterest"}
    other = {"secured": True, "cover_percent": Decimal(90), "cover_kind": "principal", "cover_text": "Land"}
    phone.fetch(says(FIRST, **whole), says(LATER, **other))
    found = phone.fetch(says(LATER, **other), indiabondinfo=SILENT).facts
    assert (found.cover_percent, found.cover_kind, found.cover_text) == (Decimal(110), "principalAndInterest", None)
    phone.fetch(says(FIRST, secured=True))
    found = phone.fetch(says(FIRST, secured=True, cover_text="Loans"), says(LATER, **other)).facts
    assert (found.cover_percent, found.cover_kind, found.cover_text) == (None, None, "Loans")


def test_FEAT237_XC16_TC116_an_empty_cover_is_filled_by_a_later_website(phone):
    phone.fetch(says(FIRST, secured=True))
    cover = {"cover_percent": Decimal(60), "cover_kind": "principal"}
    found = phone.fetch(says(LATER, secured=True, **cover), indiabondinfo=SILENT)
    assert (found.facts.cover_percent, found.given_by["cover_percent"]) == (Decimal(60), LATER)


def test_FEAT237_XC16_TC116_a_credit_day_never_comes_from_another_payment_cycle(phone):
    phone.fetch(says(FIRST, payout_cycle="monthly"))
    found = phone.fetch(
        says(LATER, payout_cycle="annual", credit_day=15), says("bse", credit_day=7), indiabondinfo=SILENT
    )
    assert (found.facts.payout_cycle, found.facts.credit_day, found.given_by["credit_day"]) == ("monthly", 7, "bse")


def test_FEAT237_XC16_TC116_a_credit_day_of_another_cycle_alone_fills_nothing(phone):
    phone.fetch(says(FIRST, payout_cycle="monthly"))
    found = phone.fetch(says(LATER, payout_cycle="annual", credit_day=15), indiabondinfo=SILENT)
    assert (found.facts.payout_cycle, found.facts.credit_day) == ("monthly", None)


@pytest.mark.parametrize(
    ("same", "other", "shown"),
    [
        ({"credit_day": 15}, {"credit_day": 7}, (15, FIRST)),
        ({}, {}, (None, FIRST)),
        ({}, {"credit_day": 7}, (None, FIRST)),
        ({}, {"payout_cycle": "annual", "credit_day": 7}, (None, FIRST)),
    ],
    ids=["its own day", "no day", "a day without a cycle", "a day of the same cycle"],
)
def test_FEAT237_XC16_TC116_a_new_payment_cycle_brings_its_own_credit_day(phone, same, other, shown):
    """No old day stays beside a new cycle, and no day of another website is put beside it in that Fetch."""
    phone.fetch(says(FIRST, payout_cycle="monthly", credit_day=19))
    found = phone.fetch(says(FIRST, payout_cycle="annual", **same), says(LATER, **other))
    assert (found.facts.payout_cycle, found.facts.credit_day) == ("annual", shown[0])
    assert json.loads(phone.rows("SELECT field_sources FROM bond_instrument")[0][0])["credit_day"] == shown[1]
    assert "credit_day" not in found.older
    assert ("credit_day", "19", shown[0] and str(shown[0])) in changes(phone)


def test_FEAT237_XC16_TC116_a_credit_day_of_an_earlier_website_does_not_stay_beside_a_new_cycle(phone):
    """The saved day came from a website that names no cycle and is silent today."""
    phone.fetch(says(FIRST, credit_day=19), says(LATER, payout_cycle="monthly"))
    found = phone.fetch(says("bondcentral", payout_cycle="annual", credit_day=15), indiabondinfo=SILENT)
    assert (found.facts.payout_cycle, found.facts.credit_day) == ("annual", 15)
    assert (found.given_by["credit_day"], found.said_on["credit_day"]) == ("bondcentral", phone.now.date())


def test_FEAT237_XC16_TC116_the_same_payment_cycle_keeps_the_saved_credit_day(phone):
    phone.fetch(says(FIRST, payout_cycle="monthly", credit_day=19))
    found = phone.fetch(says(FIRST, payout_cycle="monthly"))
    assert (found.facts.credit_day, found.older) == (19, ("credit_day",))


def test_FEAT237_XC16_TC116_no_end_date_and_a_date_are_one_fact(phone):
    phone.fetch(says(FIRST, no_end_date=True))
    found = phone.fetch(says(LATER, maturity_on=d(19, 1, 2032)), indiabondinfo=SILENT)
    assert (found.facts.no_end_date, found.facts.maturity_on, changes(phone)) == (True, None, [])


def test_FEAT237_XC16_TC117_another_bond_of_the_company_does_not_change_its_name(phone):
    phone.fetch(bond_a())
    second = says(LATER, isin="INE000X07014", company="Example Capital Limited")
    found = phone.fetch(second, isin="INE000X07014", indiabondinfo=SILENT)
    assert found.facts.company == "Example Finance Limited"
    assert phone.rows("SELECT company_name FROM issuer_company") == [("Example Finance Limited",)]


def test_FEAT237_XC16_TC117_the_rating_keeps_its_own_rule(phone):
    phone.fetch(bond_a(FIRST, rated("AA", "crisil", d(1))))
    found = phone.fetch(bond_a("goldenpi"), says("care", rated("D", "care", d(18))), indiabondinfo=SILENT)
    assert (found.rating.grade, found.given_by["rating"]) == ("D", "care")
