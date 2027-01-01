"""The worked-out payouts of a bought bond (FEAT-033, plan of the engine 3 and 8)."""

import calendar
import datetime as dt
from dataclasses import replace
from decimal import Decimal

import pytest
from backend.src.features.portfolio.plan import first_to_ask, payouts, terms_of
from backend.src.features.sync.rules import MONTHS, SourceFacts
from hypothesis import given, settings
from hypothesis import strategies as st
from portfolio_help import BOUGHT, FACTS, TODAY, d, plan, terms

CYCLES = [*MONTHS, "atMaturity"]
PAST = st.dates(dt.date(1990, 1, 1), TODAY)
LATER = st.dates(dt.date(1990, 1, 1), dt.date(2060, 12, 31))


def days(found):
    return [one.on.isoformat() for one in found]


def bond(cycle, end, bought="2026-01-10", credit_day=15, **more):
    """One unit of ₹ 1,200 with 10%: each month pays ₹ 10."""
    facts = SourceFacts(
        "x", coupon_percent=Decimal(10), face_value_minor=120_000, payout_cycle=cycle, maturity_on=end and d(end)
    )
    return payouts(replace(terms_of(facts, d(bought), 1, credit_day), **more), TODAY)


@pytest.mark.parametrize(
    ("name", "count", "first", "last"),
    [
        ("housing", 27, ("2026-08-15", 800_00), ("2028-10-15", 100_720_00)),
        ("cement", 7, ("2025-08-20", 1_050_00), ("2027-02-20", 50_945_00)),
        ("roads", 27, ("2026-11-18", 75_00), ("2029-01-18", 10_067_50)),
        ("steel", 11, ("2026-01-10", 200_00), ("2026-11-10", 30_180_00)),
        ("energy", 7, ("2026-09-25", 920_00), ("2029-09-25", 20_828_00)),
    ],
)
def test_FEAT033_PLAN_TC01_the_five_held_bonds(name, count, first, last):
    found = plan(name)
    assert len(found) == count
    assert (found[0].on.isoformat(), found[0].gross_minor) == first
    assert (found[-1].on.isoformat(), found[-1].total_minor) == last
    assert [one.number for one in found] == list(range(1, count + 1))
    assert [one.principal_minor for one in found[:-1]] == [0] * (count - 1)
    assert found[-1].principal_minor == BOUGHT[name][1] * FACTS[name].face_value_minor


def test_FEAT033_PLAN_TC02_example_finance_bought_in_january():
    found, due = plan("finance", quantity=100), first_to_ask(terms("finance", quantity=100), TODAY)
    assert (len(found), len(due)) == (39, 12)
    assert due == found[:12]
    one = due[0]
    assert (one.month, one.on, one.gross_minor, one.tds_minor, one.net_minor) == (
        "2026-01",
        d("2026-01-15"),
        791_67,
        79_17,
        712_50,
    )
    assert days(found[-2:]) == ["2029-02-15", "2029-03-31"]


def test_FEAT033_PLAN_TC03_example_power_has_one_due_and_the_last_one_to_come():
    found = plan("power")
    assert days(found) == ["2026-02-27", "2027-02-27"]
    assert [one.gross_minor for one in found] == [81_00, 81_00]
    assert first_to_ask(terms("power"), TODAY) == found[:1]


def test_FEAT033_PLAN_TC04_example_infra_is_paid_once_with_a_year_of_365_days():
    [one] = plan("infra")
    assert (one.number, one.on, one.gross_minor) == (1, d("2030-03-31"), 384_194_52)
    assert (one.tds_minor, one.principal_minor) == (38_419_45, 1_000_000_00)


def test_FEAT033_PLAN_TC05_example_bank_without_an_end_goes_five_years_ahead():
    found = plan("bank")
    assert days(found) == [f"{year}-08-20" for year in range(2026, 2032)]
    assert {one.principal_minor for one in found} == {0}


def test_FEAT033_PLAN_TC06_example_old_has_one_due_with_the_principal():
    [one] = first_to_ask(terms("old"), TODAY)
    assert (one.on, one.gross_minor, one.principal_minor) == (d("2026-11-30"), 90_00, 1_000_00)
    assert plan("old", bought="2026-11-30") == plan("old", bought="2026-12-01") == ()


@pytest.mark.parametrize(
    ("end", "credit_day", "expected"),
    [
        ("2027-03-31", 31, ["2027-01-31", "2027-02-28", "2027-03-31"]),
        ("2028-03-31", 31, ["2028-01-31", "2028-02-29", "2028-03-31"]),
        ("2027-04-30", 30, ["2027-02-28", "2027-03-30", "2027-04-30"]),
        ("2027-03-31", 5, ["2027-01-05", "2027-02-05", "2027-03-31"]),
        ("2027-03-03", 25, ["2027-01-25", "2027-02-25", "2027-03-03"]),
    ],
)
def test_FEAT033_PLAN_TC07_short_months_and_an_end_on_another_day(end, credit_day, expected):
    assert days(bond("monthly", end, credit_day=credit_day)[-3:]) == expected


@pytest.mark.parametrize(
    ("bought", "first"), [("2026-01-14", "2026-01-15"), ("2026-01-15", "2026-02-15"), ("2026-01-16", "2026-02-15")]
)
def test_FEAT033_PLAN_TC08_a_payout_on_the_day_of_the_purchase_belongs_to_the_seller(bought, first):
    found = bond("monthly", "2027-01-15", bought)
    assert (found[0].on, found[0].number) == (d(first), 1)


def test_FEAT033_PLAN_TC09_bought_in_the_month_of_the_end():
    assert days(bond("monthly", "2026-01-20", credit_day=5)) == ["2026-01-20"]
    assert days(bond("annual", "2026-01-11")) == ["2026-01-11"]
    assert bond("monthly", "2026-01-10") == bond("monthly", "2026-01-09") == ()


@pytest.mark.parametrize(
    ("cycle", "gross", "expected"),
    [
        ("monthly", 10_00, ["2026-01-15", "2026-02-15", "2026-03-15"]),
        ("quarterly", 30_00, ["2026-01-15", "2026-04-15", "2026-07-15"]),
        ("halfYearly", 60_00, ["2026-01-15", "2026-07-15", "2027-01-15"]),
        ("annual", 120_00, ["2026-01-15", "2027-01-15", "2028-01-15"]),
    ],
)
def test_FEAT033_PLAN_TC10_each_cycle_counts_back_from_the_end(cycle, gross, expected):
    found = bond(cycle, "2030-01-15")
    assert (days(found[:3]), found[0].gross_minor) == (expected, gross)


def test_FEAT033_PLAN_TC11_paid_once_gives_interest_for_one_year_at_least():
    grosses = [bond("atMaturity", end)[0].gross_minor for end in ("2026-02-10", "2027-01-10", "2027-01-11")]
    assert grosses == [120_00, 120_00, 120_33]  # 366 days: 120.3287…
    assert bond("atMaturity", "2026-01-10") == bond("atMaturity", None) == ()


def test_FEAT033_PLAN_TC12_without_an_end_the_cycle_runs_from_the_first_month_of_the_bond():
    from_start = bond("quarterly", None, start_on=d("2025-11-20"))
    assert days(from_start)[:2] == ["2026-02-15", "2026-05-15"]
    assert days(from_start)[-1] == "2031-11-15"
    assert days(bond("quarterly", None))[:2] == ["2026-01-15", "2026-04-15"]
    assert days(bond("monthly", None))[-1] == "2031-12-15"
    assert days(bond("annual", None, start_on=d("2027-03-01")))[0] == "2027-03-15"


@pytest.mark.parametrize("missing", ["face_value_minor", "coupon", "payout_cycle"])
def test_FEAT033_PLAN_TC13_a_missing_fact_gives_no_plan(missing):
    assert plan("housing", **{missing: None}) == ()
    assert first_to_ask(terms("housing", **{missing: None}), TODAY) == ()


def test_FEAT033_PLAN_TC14_the_credit_day_of_the_holding_comes_first():
    found = [terms_of(FACTS["housing"], TODAY, 1, day).credit_day for day in (7, None)]
    assert found == [7, 15]
    assert terms_of(FACTS["infra"], TODAY, 1, None).credit_day == 1


def test_FEAT033_PLAN_TC15_today_itself_is_not_asked_for():
    wanted = terms("housing")
    assert days(first_to_ask(wanted, d("2026-09-15"))) == ["2026-08-15"]
    assert days(first_to_ask(wanted, d("2026-09-16"))) == ["2026-08-15", "2026-09-15"]


def test_FEAT033_PLAN_TC16_a_coupon_of_0_pays_only_the_principal():
    [one] = plan("housing", coupon=0)
    assert (one.number, one.on, one.gross_minor, one.total_minor) == (1, d("2028-10-15"), 0, 100_000_00)
    assert plan("bank", coupon=0) == ()


@pytest.mark.parametrize(("coupon", "gross", "tds"), [("9.4998", 791_65, 79_17), ("0.0001", 1, 0)])
def test_FEAT033_PLAN_TC17_net_and_tds_are_the_gross_again(coupon, gross, tds):
    wanted = replace(FACTS["finance"], coupon_percent=Decimal(coupon))
    one = payouts(terms_of(wanted, d("2026-01-10"), 100, None), TODAY)[0]
    assert (one.gross_minor, one.tds_minor, one.net_minor) == (gross, tds, gross - tds)


@settings(max_examples=400, deadline=None, database=None)
@given(
    facts=st.builds(
        SourceFacts,
        st.just("x"),
        coupon_percent=st.integers(1, 1_000_000).map(lambda coupon: Decimal(coupon) / 10_000),
        face_value_minor=st.integers(1, 10**9),
        payout_cycle=st.sampled_from(CYCLES),
        maturity_on=st.none() | LATER,
        start_on=st.none() | LATER,
    ),
    bought=PAST,
    day=st.integers(1, 31),
    quantity=st.integers(1, 10_000_000),
)
def test_FEAT033_PLAN_TC18_every_bond_has_a_plan_in_order(facts, bought, day, quantity):
    end, principal = facts.maturity_on, quantity * facts.face_value_minor
    found = payouts(terms_of(facts, bought, quantity, day), TODAY)
    assert [one.number for one in found] == list(range(1, len(found) + 1))
    assert all(one.on > bought and one.month == one.on.isoformat()[:7] for one in found)
    counts = [one.on.year * 12 + one.on.month for one in found]
    gaps = {later - earlier for earlier, later in zip(counts, counts[1:], strict=False)}
    assert gaps <= {MONTHS.get(facts.payout_cycle)}
    assert all(one.gross_minor == one.net_minor + one.tds_minor and one.net_minor >= 0 for one in found)
    assert all(type(one.gross_minor) is type(one.tds_minor) is int for one in found)
    with_day = found[:-1] if end else found
    assert all(one.on.day == min(day, calendar.monthrange(one.on.year, one.on.month)[1]) for one in with_day)
    assert sum(one.principal_minor for one in found) == (principal if end and found else 0)
    if end:
        assert bool(found) == (end > bought)
        assert [(one.on, one.principal_minor) for one in found[-1:]] == [(end, principal)] * bool(found)
