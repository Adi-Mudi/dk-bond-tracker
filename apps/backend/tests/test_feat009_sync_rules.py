import datetime as dt
from decimal import Decimal

import pytest
import sources
from backend.src.features.sync import names, rules
from backend.src.features.sync.limits import checked
from stored import first_fetch

assert sources


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("10.04%", "10.04"),
        ("9", "9"),
        ("ZERO COUPON", "0"),
        ("N.A", None),
        ("-", None),
        (None, None),
        ("150%", None),
        ("8.5% p.a.", "8.5"),
        ("MIBOR + 2%", None),
        ("0.40%", "0.40"),
    ],
)
def test_FEAT009_percent(raw, want):
    rate = checked(rules.SourceFacts("nse", coupon_percent=rules.percent(raw)))[0].coupon_percent
    assert rate == (None if want is None else Decimal(want))


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("Semi Annually on 15th April", "halfYearly"),
        ("Half Yearly", "halfYearly"),
        ("SEMI-ANNUAL", "halfYearly"),
        ("MONTHLY 12TH", "monthly"),
        ("Quarterly", "quarterly"),
        ("Annually on 15th October", "annual"),
        ("Yearly", "annual"),
        ("PAYABLE ON MATURITY 24/06/2028", "atMaturity"),
        ("Twelve times a year", "monthly"),
        ("Four times a year", "quarterly"),
        ("Twice a year", "halfYearly"),
        ("Once a year", "annual"),
        ("Every 3 months", "quarterly"),
        ("Every six months", "halfYearly"),
        ("Five times a year", None),
        ("NA", None),
        (None, None),
    ],
)
def test_FEAT009_payment_cycle(raw, want):
    assert rules.cycle(raw) == want


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("AAA", "AAA"),
        ("CRISIL AA+", "AA+"),
        ("[ICRA]AA-", "AA-"),
        ("IND A", "A"),
        ("BB+(CE)", "BB+(CE)"),
        ("AAA (SO)", "AAA(SO)"),
        ("CARE D", "D"),
        ("CRISIL CCC+", "CCC+"),
        ("CARE CC", "CC"),
        ("Crisil BBB- / Stable", "BBB-"),
        ("Withdrawn", None),
        ("-", None),
        ("Series A - CARE BBB+", "BBB+"),
        ("CATEGORY B - CRISIL AAA", "AAA"),
        ("PART A DEBENTURES [ICRA]AA-", "AA-"),
        ("Tranche D: IND AA+/Stable", "AA+"),
        ("Series B", None),
        ("CARE A1+", None),
        ("IND PP-MLD AAA/Stable", "AAA"),
        ("Provisional CRISIL AA", "AA"),
        ("CARE PROVISIONAL AA+", "AA+"),
        ("CARE Long-Term AA+", "AA+"),
    ],
)
def test_FEAT009_rating_letters(raw, want):
    assert rules.grade(raw) == want


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("07-06-2027", (2027, 6, 7)),
        ("29-02-2028", (2028, 2, 29)),
        ("07-Jun-2027", (2027, 6, 7)),
        ("Dec 23, 2026", (2026, 12, 23)),
        ("31-02-2027", None),
        ("-", None),
        (None, None),
    ],
)
def test_FEAT009_dates(raw, want):
    assert rules.day(raw) == (dt.date(*want) if want else None)


@pytest.mark.parametrize(
    ("raw", "want"),
    [(Decimal("1000.000"), 100_000), ("10,00,000", 100_000_000), ("Rs. 100", 10_000), (0, None), ("-", None)],
)
def test_FEAT009_money(raw, want):
    assert rules.minor_units(raw) == want


@pytest.mark.parametrize(
    ("dates", "want"),
    [
        ([], None),
        ([(2027, 3, 31), (2027, 6, 30)], 31),
        ([(2027, 3, 15), (2027, 9, 15)], 15),
        ([(2027, 3, 15), (2027, 9, 20)], None),
        ([(2027, 6, 30)], 30),
    ],
)
def test_FEAT009_usual_payment_day(dates, want):
    assert rules.usual_day(dt.date(*one) for one in dates) == want


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("AAA (Stable)", "Stable"),
        ("Non-positive", None),
        ("Unstable", None),
        ("Stableford", None),
        ("NEGATIVE", "Negative"),
    ],
)
def test_FEAT009_outlook(raw, want):
    assert rules.outlook(raw) == want


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("L&T Finance Ltd.", "L&T FINANCE LIMITED", True),
        ("Mahindra & Mahindra Ltd", "Mahindra and Mahindra Limited", True),
        ("Shriram Finance Limited (erstwhile Shriram Transport)", "Shriram Finance Limited", True),
        ("ABC Finance (India) Ltd", "ABC Finance (Maharashtra) Ltd", False),
        ("L&T Finance Limited (Merged) - (OLD)", "L&T Finance Limited", False),
    ],
)
def test_FEAT009_company_names(one, other, same):
    assert (names.company_key(one) == names.company_key(other)) is same


@pytest.mark.parametrize("name", ["Power Ltd", "Power Limited", "Power Pvt. Ltd.", "POWER PRIVATE LIMITED"])
def test_FEAT009_a_name_without_its_legal_words(name):
    assert names.without_legal_words(name).lower() == "power"


@pytest.mark.parametrize(
    "sent", ["31-12-9999", "31/12/9999", "31-Dec-9999", "31 Dec 9999", "9999-12-31", "31st Dec 9999"]
)
def test_FEAT009_XC32_TC175_the_year_9999_means_no_end_date(sent):
    assert rules.day(sent) is None
    assert rules.day(sent.replace("9999", "2099")) == dt.date(2099, 12, 31)


def test_FEAT009_XC32_TC175_a_bond_without_an_end_date_gets_no_invented_dates():
    endless = rules.SourceFacts(
        source="nse", isin="INE062A08413", payout_cycle="annual", maturity_on=rules.day("31-Dec-9999")
    )
    found = first_fetch("INE062A08413", [endless], dt.date(2026, 12, 26))
    assert (found.facts.maturity_on, found.next_interest) == (None, None)
