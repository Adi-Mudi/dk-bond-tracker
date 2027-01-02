"""The pure rules of the first start (FEAT-236), each branch on its own (kit step 11.4: a test for each rule)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "apps")]

from backend.src.features.maintenance import rules
from backend.src.shared.ids import CROCKFORD, new_id

BOND = {
    "purchase_date": "2026-01-10",
    "amount": 100,
    "qty": 1,
    "start_date": None,
    "end_date": None,
    "maturity_date": None,
    "watch_investment": None,
}


def test_ids_are_26_crockford_characters_that_sort_by_time():
    a, b = new_id(1_000), new_id(2_000)
    assert len(a) == 26 and set(a) <= set(CROCKFORD)
    assert a[:10] < b[:10]


def test_isin_needs_the_pattern_and_the_check_digit():
    assert rules.isin_ok("INE601U07236")
    assert not rules.isin_ok("INE601U07238")  # wrong check digit
    assert not rules.isin_ok("INE000A0000X")  # last character not a digit


def test_money_and_percent_round_half_up():
    assert rules.paise(10_000_000.005) == 1_000_000_001
    assert rules.paise("0.01") == 1
    assert rules.percent(8.125) == 81_250 and rules.percent(None) is None
    assert rules.tds_of(900) == 100


def test_dates_and_times():
    assert rules.day("2026-02-01 10:00:00") == "2026-02-01"
    assert rules.day("31-02-2026") is None and rules.day(None) is None
    assert rules.instant("2026-01-01 00:00:00", 7) == 1_767_225_600_000
    assert rules.instant("not a time", 7) == 7 and rules.instant(None, 7) == 7


def test_quantity_must_be_whole_and_at_least_one():
    assert rules.whole(3) == 3 and rules.whole("2") == 2
    assert rules.whole(2.5) is None and rules.whole(0) is None and rules.whole(None) is None
    assert rules.whole("abc") is None


def test_zero_is_a_value_and_blank_is_missing():
    assert rules.given(0) and not rules.given("  ") and not rules.given(None)


def test_unreadable_values_are_named():
    assert rules.unreadable(BOND) is None
    assert rules.unreadable({**BOND, "end_date": "soon"}) == 'the end date "soon" is not a date'
    assert rules.unreadable({**BOND, "qty": "x"}) == 'the quantity "x" is not a number'
    assert rules.unreadable({**BOND, "watch_investment": -1}) == 'the watch investment "-1" is below 0'


def test_each_missing_detail_has_its_own_words():
    assert rules.missing_detail({**BOND, "purchase_date": None}) == "the purchase date was missing"
    assert rules.missing_detail({**BOND, "amount": None}) == "the amount was missing"
    assert rules.missing_detail({**BOND, "qty": None}) == "the quantity was missing"
    assert rules.missing_detail({**BOND, "qty": 0}) == "the quantity was 0"
    assert rules.missing_detail({**BOND, "qty": 1.5}) == "the quantity was not a whole number"


def test_agency_names_and_payment_words():
    assert rules.agency("ICRA") == "icra" and rules.agency("Ind-Ra") == "indiaRatings"
    assert rules.agency("Moody's") == "other" and rules.agency("") is None
    assert rules.payments_text(1) == "its 1 recorded payment comes with it"
    assert rules.payments_text(3) == "its 3 recorded payments come with it"
    assert rules.month_no("2026-02") == 2026 * 12 + 2


def test_not_a_number_and_infinity_are_unreadable():
    assert rules.unreadable({**BOND, "amount": "NaN"}) == 'the amount "NaN" is not a number'
    assert rules.unreadable({**BOND, "amount": "inf"}) == 'the amount "inf" is not a number'
    assert rules.unreadable({**BOND, "expected_yield_pct": "abc"}) == 'the expected yield "abc" is not a number'
    assert rules.unreadable({**BOND, "face_value": -5}) == 'the face value "-5" is below 0'


def test_a_date_must_end_where_the_date_or_its_time_ends():
    assert rules.day("2026-01-01XYZ") is None
    assert rules.day("2026-01-01T10:00:00") == "2026-01-01"


def test_paid_rows_of_the_old_ledger():
    assert rules.payment_state(100, "2026-02") == "paid"
    assert rules.payment_state(0, "2026-02") is None and rules.payment_state(None, "2026-02") is None
    assert rules.payment_state("abc", "2026-02") == "unreadable"
    assert rules.payment_state("NaN", "2026-02") == "unreadable"
    assert rules.payment_state(100, "2026-13") == "unreadable"


def test_goal_problems():
    g = {"monthly_amount": 5000, "start_date": "2026-01-01", "target_end_date": "2030-01-01"}
    assert rules.goal_problem(g, "Home", "2026-01-01", "2030-01-01") is None
    assert rules.goal_problem(g, "", "2026-01-01", "2030-01-01") == "the name is missing"
    assert (
        rules.goal_problem({**g, "start_date": "soon"}, "Home", None, "2030-01-01")
        == 'the start date "soon" is not a date'
    )
    assert rules.goal_problem({**g, "start_date": None}, "Home", None, "2030-01-01") == "the dates are missing"


@pytest.mark.parametrize(
    ("start", "end", "why"),
    [
        ("2000-01-31", "2060-12-01", None),  # 732 months, the first and the last one counted
        ("1999-12-31", "2060-12-01", "it has more than 732 months"),
        ("1990-01-01", "2060-12-31", "it has more than 732 months"),
    ],
)
def test_an_old_goal_has_at_most_as_many_months_as_a_new_one(start, end, why):
    goal = {"monthly_amount": 5000, "start_date": start, "target_end_date": end}
    assert rules.goal_problem(goal, "Home", start, end) == why


def test_each_b1_refusal_keeps_its_own_reason():
    company = "B1: DBC-01 this company already has a bought bond, another watched ISIN, or this ISIN at the same broker"
    broker = "B1: DBC-01 this ISIN is already on the Watchlist at the same broker"
    assert rules.refused(Exception(company)) == "its company already has a bought bond that is not finished"
    assert rules.refused(Exception(broker)) == "the new app's rule B1 refuses it"
    assert rules.refused(Exception("B10: ISIN and issuer link never change")) == "the new app's rule B10 refuses it"
