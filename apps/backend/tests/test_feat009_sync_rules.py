import datetime as dt
from decimal import Decimal

import pytest
import sources
from backend.src.features.sync import rules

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
    assert rules.percent(raw) == (None if want is None else Decimal(want))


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
        ("Crisil BBB- / Stable", "BBB-"),
        ("Withdrawn", None),
        ("-", None),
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
