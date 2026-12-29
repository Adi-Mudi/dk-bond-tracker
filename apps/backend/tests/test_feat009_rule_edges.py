import datetime as dt
from decimal import Decimal

import pytest
import sources
from backend.src.features.sync import rules
from backend.src.features.sync.limits import checked
from backend.src.features.sync.rules import NextInterest, SourceFacts

assert sources

TODAY = dt.date(2026, 12, 25)


def yearly(**facts):
    return SourceFacts("nsdl", payout_cycle="annual", **facts)


@pytest.mark.parametrize(
    ("facts", "want"),
    [
        (yearly(maturity_on=TODAY), TODAY),
        (yearly(interest_on=(dt.date(2025, 12, 25),)), TODAY),
        (yearly(interest_on=(dt.date(2024, 3, 10), dt.date(2025, 3, 12))), dt.date(2027, 3, 12)),
    ],
    ids=["ends today", "pays today", "the newest known date counts"],
)
def test_FEAT009_XC32_TC169_the_next_interest_at_its_edges(facts, want):
    assert rules.next_interest(facts, [facts], TODAY) == NextInterest(want, estimated=True)


@pytest.mark.parametrize(("raw", "want"), [("100%", Decimal(100)), ("100.01%", None), ("101%", None)])
def test_FEAT009_XC15_TC167_a_rate_ends_at_100(raw, want):
    assert checked(SourceFacts("nse", coupon_percent=rules.percent(raw)))[0].coupon_percent == want


@pytest.mark.parametrize(
    ("gap", "want"),
    [
        (25, None),
        (26, "monthly"),
        (35, "monthly"),
        (36, None),
        (85, "quarterly"),
        (97, "quarterly"),
        (175, "halfYearly"),
        (190, "halfYearly"),
        (358, "annual"),
        (372, "annual"),
        (373, None),
    ],
)
def test_FEAT009_XC15_TC167_three_dates_tell_the_payment_cycle(gap, want):
    dates = [TODAY + dt.timedelta(days=gap * n) for n in range(3)]
    assert rules.cycle_of(dates) == want
    assert rules.cycle_of(dates[:2]) is None


@pytest.mark.parametrize(("days", "want"), [([15, 15, 15, 15, 3], 15), ([15, 15, 15, 3], None)])
def test_FEAT009_XC15_TC167_four_of_five_payments_tell_the_day(days, want):
    dates = [dt.date(2026, n + 1, day) for n, day in enumerate(days)]
    assert rules.usual_day(dates) == want


def test_FEAT009_XC15_TC167_no_text_names_no_agency():
    assert rules.agency(None) is None
    assert rules.agency("-") is None
