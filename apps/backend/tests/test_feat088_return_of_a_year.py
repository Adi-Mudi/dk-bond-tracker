"""The yearly return over calendar years that hold a leap day (FEAT-088)."""

from backend.src.features.portfolio.money import xirr
from portfolio_help import d


def test_FEAT088_TC37_four_calendar_years_are_1461_days():
    flows = [(d("2023-01-01"), -1_00_000_00), (d("2027-01-01"), 1_46_410_00)]
    assert (flows[1][0] - flows[0][0]).days == 1461
    assert round(xirr(flows), 2) == 9.99
