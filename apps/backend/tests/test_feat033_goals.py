"""Months, saved amount and state of a goal (FEAT-033, plan of the engine 2, 5 and 8)."""

from dataclasses import replace

import pytest
from backend.src.features.goals.rules import (
    Goal,
    Linked,
    Paid,
    Side,
    by_month,
    health_of,
    interest_of,
    month_rows,
    months_of,
    progress_of,
    same_name,
)
from hypothesis import given, settings
from hypothesis import strategies as st
from portfolio_help import BOUGHT, FACTS, TODAY, d, payments


def goal(name, start, end, rupees, **more):
    """Made in its first month, as on the page."""
    return Goal(name, d(start), d(end), rupees * 100, more.pop("made_on", d(start)), **more)


def linked(name):
    bought, quantity, _ = BOUGHT[name]
    paid = tuple(Paid(one.month, one.kind, one.received_minor, one.principal_minor) for one in payments(name))
    return Linked(d(bought), quantity * FACTS[name].face_value_minor, paid)


CHILD = goal("Child Education Fund", "2026-07-01", "2028-10-31", 25_000)
FAMILY = goal("Family Vacation 2027", "2026-11-01", "2027-12-31", 10_000)
EMERGENCY = goal("Emergency Fund", "2026-01-01", "2026-06-30", 5_000)
SMALL = goal("Small", "2026-09-01", "2027-02-28", 100)


def buy(on, rupees, *paid):
    return Linked(d(on), rupees * 100, paid)


def interest(month, rupees):
    return Paid(month, "interestAfterTds", rupees * 100, 0)


@pytest.mark.parametrize(
    ("one", "bond", "months", "money", "state"),
    [
        (CHILD, "housing", (28, 1, ("2026-07", "2026-09", "2026-10", "2026-11")), (102_880, 700_000), "behind"),
        (FAMILY, "roads", (14, 1, ()), (10_135, 140_000), "onTrack"),
        (
            EMERGENCY,
            "steel",
            (6, 1, ("2026-02", "2026-03", "2026-04", "2026-05", "2026-06")),
            (31_980, 30_000),
            "achieved",
        ),
    ],
)
def test_FEAT060_TC4_the_three_example_goals(one, bond, months, money, state):
    found = progress_of(one, [linked(bond)], TODAY)
    assert (len(found.rows), found.completed, found.missed) == months
    assert (found.saved_minor, found.target_minor) == tuple(100 * rupees for rupees in money)
    assert (found.health, found.before) == (state, Side(0, 0))


def test_FEAT070_TC9_the_emergency_fund_has_900_after_its_end():
    found = progress_of(EMERGENCY, [linked("steel")], TODAY)
    assert found.after == Side(0, 900_00)
    assert (found.rows[0].invested_minor, found.rows[0].returns_minor) == (30_000_00, 180_00)
    assert found.rows[-1].running_minor == 31_080_00


def test_FEAT060_TC10_months_count_whatever_the_day():
    assert months_of(d("2026-11-30"), d("2027-02-01")) == ("2026-11", "2026-12", "2027-01", "2027-02")
    assert months_of(d("2026-11-01"), d("2026-11-30")) == ("2026-11",)


def test_FEAT060_TC5_met_missed_open_and_later():
    bonds = [buy("2026-10-05", 100), buy("2026-09-05", 99)]
    rows = month_rows(SMALL, by_month(bonds), TODAY)
    assert [one.state for one in rows] == ["missed", "met", "missed", "open", "later", "later"]
    assert [one.running_minor for one in rows] == [99_00, 199_00, 199_00, 199_00, 199_00, 199_00]


def test_FEAT060_TC5_invested_and_returns_together_reach_the_month():
    rows = progress_of(SMALL, [buy("2026-09-05", 60, interest("2026-09", 40), interest("2026-10", 99))], TODAY).rows
    assert [(one.invested_minor, one.returns_minor, one.state) for one in rows[:2]] == [
        (60_00, 40_00, "met"),
        (0, 99_00, "missed"),
    ]


def test_FEAT060_TC7_a_month_before_the_goal_was_made_is_never_missed():
    late = replace(SMALL, made_on=d("2026-11-29"))
    found = progress_of(late, [], TODAY)
    assert [one.state for one in found.rows] == ["notCounted", "notCounted", "missed", "open", "later", "later"]
    assert found.missed == ("2026-11",)
    assert progress_of(replace(SMALL, made_on=TODAY), [], TODAY).missed == ()


def test_FEAT070_TC9_money_before_and_after_the_goal_counts_as_saved():
    bonds = [
        buy("2026-08-31", 50, interest("2026-08", 1), interest("2026-09", 2), interest("2027-03", 4)),
        buy("2027-03-01", 30),
    ]
    found = progress_of(SMALL, bonds, d("2027-04-01"))
    assert (found.before, found.after) == (Side(50_00, 1_00), Side(30_00, 4_00))
    assert found.saved_minor == 87_00
    assert found.rows[0].running_minor == 53_00


@pytest.mark.parametrize(
    ("paid", "expected"),
    [
        (Paid("2026-11", "interestAfterTds", 720_00, 0), 720_00),
        (Paid("2026-11", "interestPlusPrincipal", 1_720_00, 1_000_00), 720_00),
        (Paid("2026-11", "principalOnly", 500_00, 500_00), 0),
        (Paid("2026-11", "maturityRedemption", 1_180_00, 1_000_00), 180_00),
        (Paid("2026-11", "earlyExit", 5_000_00, 0), 0),
        (Paid("2026-11", "interestAfterTds", 0, 0), 0),
        (Paid("2026-11", "interestPlusPrincipal", 90_00, 91_00), 0),
        (Paid("2026-11", "maturityRedemption", 80_00, 0, TODAY), 80_00),
        # the old app wrote down no principal and no day: the invested amount stands for the principal (D-07)
        (Paid("2026-11", "maturityRedemption", 1_180_00, 0), 130_00),
        (Paid("2026-11", "maturityRedemption", 1_000_00, 0), 0),
    ],
)
def test_FEAT060_TC6_only_interest_is_a_return(paid, expected):
    assert interest_of(paid, 1_050_00) == expected


def test_FEAT060_TC57_after_all_of_the_principal_the_maturity_is_interest():
    """Bought for 1,050 rupees. A maturity without principal is one of the old app (D-07) only when it has no day (PG-42)."""
    whole = Paid("2026-09", "principalOnly", 1_000_00, 1_000_00)
    for before, day, returns in (((whole,), TODAY, 80_00), ((), None, 0), ((whole,), None, 0)):
        bonds = [buy("2026-08-31", 1_050, *before, Paid("2026-11", "maturityRedemption", 80_00, 0, day))]
        assert by_month(bonds)["2026-11"] == Side(0, returns)


@pytest.mark.parametrize(
    ("end", "state"), [("2027-02-28", "dueSoon"), ("2027-03-31", "dueSoon"), ("2027-04-01", "onTrack")]
)
def test_FEAT060_TC8_due_soon_from_three_months(end, state):
    found = progress_of(goal("x", "2026-12-01", end, 100), [], TODAY)
    assert found.health == state


def test_FEAT060_TC9_the_order_of_the_states():
    assert health_of(EMERGENCY, 30_000_00, 1, TODAY) == "achieved"
    assert health_of(EMERGENCY, 29_999_99, 1, TODAY) == "behind"
    assert health_of(EMERGENCY, 0, 0, TODAY) == "dueSoon"
    assert health_of(replace(EMERGENCY, archived=True), 30_000_00, 1, TODAY) is None


def test_FEAT060_TC8_the_target_is_reached_to_the_paisa():
    wanted = goal("x", "2026-09-01", "2027-02-28", 100)
    target = 600_00
    found = [progress_of(wanted, [Linked(d("2026-09-01"), target + off, ())], TODAY).health for off in (-1, 0, 1)]
    assert found == ["behind", "achieved", "achieved"]


def test_FEAT060_TC8_a_goal_of_the_old_app_with_the_amount_0_is_completed():
    found = progress_of(goal("x", "2026-09-15", "2027-02-03", 0), [], TODAY)
    assert (found.health, found.completed, found.missed) == ("achieved", 6, ())


@pytest.mark.parametrize(
    ("change", "same"),
    [
        ({"name": "  emergency FUND "}, True),
        ({"start_on": d("2026-01-31"), "end_on": d("2026-06-01")}, True),
        ({"monthly_minor": 1}, True),
        ({"name": "Emergency Fund 2"}, False),
        ({"start_on": d("2025-12-31")}, False),
        ({"end_on": d("2026-07-01")}, False),
        ({"end_on": d("2027-06-30")}, False),
    ],
)
def test_FEAT060_TC16_the_same_name_with_the_same_months(change, same):
    assert same_name(EMERGENCY, replace(EMERGENCY, **change)) is same


MONTH = st.dates(d("2025-01-01"), d("2028-12-31"))
PAID = st.builds(
    Paid,
    MONTH.map(lambda on: on.isoformat()[:7]),
    st.sampled_from(["interestAfterTds", "principalOnly", "maturityRedemption", "earlyExit"]),
    st.integers(0, 10**9),
    st.integers(0, 10**9),
    st.sampled_from([None, TODAY]),
)


@settings(max_examples=300, deadline=None, database=None)
@given(
    bonds=st.lists(st.builds(Linked, MONTH, st.integers(0, 10**9), st.lists(PAID, max_size=6).map(tuple)), max_size=5),
    days=st.tuples(MONTH, MONTH).map(sorted),
    made_on=MONTH,
    monthly=st.integers(0, 10**9),
)
def test_FEAT060_TC5_saved_is_every_amount_once(bonds, days, made_on, monthly):
    found = progress_of(Goal("x", *days, monthly, made_on), bonds, TODAY)
    everything = 0
    for one in bonds:
        everything += one.invested_minor + sum(interest_of(paid, one.invested_minor) for paid in one.paid)
    assert found.saved_minor == everything
    assert found.rows[-1].running_minor + found.after.invested_minor + found.after.returns_minor == everything
    assert found.completed == sum(one.state == "met" for one in found.rows)
    assert found.target_minor == monthly * len(found.rows)
