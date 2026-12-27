import datetime as dt
from decimal import Decimal

import pytest
import sources  # noqa: F401 - puts apps on the path
from backend.src.features.sync import limits
from backend.src.features.sync.gateways.config import load
from backend.src.features.sync.gateways.nse import read as nse
from backend.src.features.sync.rules import Rating, SourceFacts, endless, minor_units, percent
from sources import FOLDER

ISIN = "INE000X01234"


def d(day, month=12, year=2026):
    return dt.date(year, month, day)


def sent(**values):
    return SourceFacts(**({"source": "nse", "isin": ISIN} | values))


def refused(**values):
    facts, wrong = limits.checked(sent(**values))
    return [name for name in values if getattr(facts, name) != values[name]], [one.field for one in wrong]


@pytest.mark.parametrize(
    ("name", "good", "bad"),
    [
        ("coupon_percent", (Decimal(0), Decimal(100)), Decimal("100.0001")),
        ("credit_day", (1, 31), 32),
        ("credit_day", (1, 31), 0),
        ("face_value_minor", (0, 2**53 - 1), 2**53),
        ("face_value_minor", (0, 1), -1),
        ("issuer_type", ("ncd", "government"), "shares"),
        ("payout_cycle", ("monthly", "atMaturity"), "weekly"),
        ("listing_status", ("listed", "unknown"), "delisted"),
        ("series", ("S" * 60,), "S" * 61),
        ("exchange", ("NSE, BSE",), "X" * 21),
    ],
)
def test_FEAT237_AC4_TC12_only_the_value_outside_the_limits_is_refused(name, good, bad):
    for value in good:
        assert refused(**{name: value}) == ([], [])
    facts, wrong = limits.checked(sent(**{name: bad}))
    assert getattr(facts, name) is None
    assert [one.field for one in wrong] == [name]


def test_FEAT237_AC4_TC12_the_start_date_may_be_the_maturity_date_and_not_after_it():
    assert refused(start_on=d(19), maturity_on=d(19)) == ([], [])
    facts, wrong = limits.checked(sent(start_on=d(20), maturity_on=d(19)))
    assert (facts.start_on, facts.maturity_on, [one.field for one in wrong]) == (None, d(19), ["start_on"])


def test_FEAT237_AC2_TC6_the_coupon_is_rounded_to_four_decimals():
    facts, wrong = limits.checked(sent(coupon_percent=Decimal("9.50004")))
    assert (facts.coupon_percent, wrong) == (Decimal("9.5000"), ())


@pytest.mark.parametrize(("length", "kept"), [(120, 120), (121, 120), (400, 120)])
def test_FEAT237_XC4_TC28_a_long_name_is_cut_and_not_refused(length, kept):
    facts, wrong = limits.checked(sent(company="A" * length, bond_name="B" * length))
    assert (len(facts.company), len(facts.bond_name), wrong) == (kept, kept, ())


@pytest.mark.parametrize("letters", ["AAAA", "", "A2+", "BBB*", "AA(XX)", "AAAAAAAAAAAA"])
def test_FEAT237_XC4_TC28_a_grade_that_does_not_exist_is_left_empty(letters):
    good = Rating("AA(CE)", "icra", text="ICRA AA(CE)")
    facts, wrong = limits.checked(sent(ratings=(Rating(letters, "care", text="as sent"), good)))
    assert (facts.ratings, wrong) == ((Rating(None, "care", text="as sent"), good), ())


@pytest.mark.parametrize("name", ["ratings", "earlier_ratings"])
def test_FEAT237_XC4_TC28_a_rating_without_a_text_is_refused_and_an_end_is_not(name):
    empty = Rating("AA", "care", text=" ")
    facts, wrong = limits.checked(sent(**{name: (empty,)}, ended_ratings=(empty,)))
    assert (getattr(facts, name), facts.ended_ratings) == ((), (Rating("AA", "care"),))
    assert [(one.field, one.rule) for one in wrong] == [("rating", "grade text")]


@pytest.mark.parametrize("name", ["ratings", "earlier_ratings", "ended_ratings"])
def test_FEAT237_XC4_TC28_an_agency_that_is_no_known_word_is_refused(name):
    facts, wrong = limits.checked(sent(**{name: (Rating("AA", "brickwork", text="AA"),)}))
    assert (getattr(facts, name), [(one.field, one.rule) for one in wrong]) == ((), [("rating", "known agency")])


def test_FEAT237_AC1_TC2_perpetual_wins_over_a_date_of_the_same_website():
    facts, wrong = limits.checked(sent(no_end_date=True, maturity_on=d(28, 2, 2099)))
    assert (facts.no_end_date, facts.maturity_on, wrong) == (True, None, ())


@pytest.mark.parametrize(("raw", "want"), [("950", Decimal(950)), ("100.0001%", Decimal("100.0001"))])
def test_FEAT237_AC4_TC10_a_wrong_coupon_reaches_the_check(raw, want):
    assert percent(raw) == want
    assert limits.checked(sent(coupon_percent=want))[0].coupon_percent is None


def test_FEAT237_XC4_TC28_a_face_value_below_zero_reaches_the_check():
    assert minor_units("-1000") == -100_000
    assert limits.checked(sent(face_value_minor=-100_000))[0].face_value_minor is None


@pytest.mark.parametrize("written", ["31-12-9999", "31/12/9999", "31-Dec-9999", "9999-12-31"])
def test_FEAT237_AC1_TC2_the_year_9999_says_no_end_date(written):
    assert endless(written) is True
    assert endless("31-12-2032") is None and endless(None) is None


def test_FEAT237_AC5_TC90_nse_hands_on_the_earlier_ratings():
    config = load(FOLDER / "nse")
    names = config.fields

    def row(who, letters, action, on):
        values = {"rated_isin": ISIN, "rated_company": "Example Finance Limited", "rating_agency": who}
        values |= {"rating_grade": letters, "rating_action": action, "rating_outlook": "Stable", "rated_on": on}
        return {names[name]: value for name, value in values.items()}

    def read(*rows):
        pages = {}
        inner = pages
        *path, last = names["ratings"].split(".")
        for step in path:
            inner = inner.setdefault(step, {})
        inner[last] = list(rows)
        return nse.read_ratings(pages, type("S", (), {"isin": ISIN})(), config)

    found = read(
        row("ICRA Limited", "ICRA AA", "Reaffirm", "01-03-2025"),
        row("ICRA Limited", "ICRA AA-", "Downgrade", "01-03-2026"),
    )
    assert [(one.grade, one.rated_on, one.action) for one in found.ratings] == [("AA-", d(1, 3), "Downgrade")]
    assert [(one.grade, one.rated_on) for one in found.earlier_ratings] == [("AA", d(1, 3, 2025))]
    unnamed = read(
        row("Brickwork", "BWR AA", "New", "01-03-2025"),
        row("Infomerics", "IVR A", "New", "01-03-2024"),
        row("Infomerics", "IVR A-", "New", "01-03-2026"),
    )
    assert [(one.name, one.grade) for one in unnamed.earlier_ratings] == [("infomerics", "A")]
