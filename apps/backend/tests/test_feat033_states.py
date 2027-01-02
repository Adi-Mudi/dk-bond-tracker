"""Plan and saved payments together: the lines, the four states and the numbers of a bond (FEAT-033, plan 2, 3 and 8)."""

import datetime as dt

import pytest
from backend.src.features.portfolio.money import allowed_kinds
from backend.src.features.portfolio.rules import (
    Fallen,
    Saved,
    State,
    fall_since,
    last_or_next,
    lines,
    next_12_months,
    received,
    returned,
    state_of,
    yearly_return,
)
from backend.src.features.sync.evidence import Sentence
from backend.src.features.sync.rules import Rating
from backend.src.shared.texts import INDIA
from hypothesis import given, settings
from hypothesis import strategies as st
from portfolio_help import BOUGHT, FACTS, TODAY, d, held, payments, plan, saved_as_planned

PURCHASE = d("2026-04-02")


def said(grade, on, agency="care", kind="valid", seen="2026-12-20"):
    at = int(dt.datetime.combine(d(seen), dt.time(12), INDIA).timestamp() * 1000)
    return Sentence("nse", kind, Rating(grade, agency, rated_on=on and d(on), text=grade), at, at)


def past(*steps, agency="care"):
    """The dated ratings of one agency; the last one is valid today."""
    return [said(grade, on, agency, "earlier") for grade, on in steps[:-1]] + [said(*steps[-1], agency)]


FALL = past(("AA-", "2025-11-05"), ("A+", "2026-11-05"))


def states(found):
    return [one.state for one in found]


def exit_on(month, on, proceeds=90_000_00):
    return Saved(month, "earlyExit", proceeds, 0, 0, d(on))


@pytest.mark.parametrize(
    ("name", "state", "shown", "last"),
    [
        ("housing", State("Danger", "missedPayout"), ("2026-12-15", 720_00), ("2028-10-15", 100_720_00)),
        ("cement", State("Maturing"), ("2027-02-20", 50_945_00), ("2027-02-20", 50_945_00)),
        ("roads", State("On-going"), ("2027-01-18", 67_50), ("2029-01-18", 10_067_50)),
        ("steel", State("Matured"), ("2026-11-10", 30_180_00), ("2026-11-10", 30_180_00)),
        ("energy", State("Danger", "ratingLowered"), ("2027-03-25", 828_00), ("2029-09-25", 20_828_00)),
    ],
)
def test_FEAT088_TC21_the_five_held_bonds(name, state, shown, last):
    found = held(name)
    fall = fall_since(PURCHASE, FALL) if name == "energy" else None
    assert state_of(found, fall, FACTS[name].maturity_on, TODAY) == state
    one = last_or_next(found)
    assert (one.on.isoformat(), one.amount_minor) == shown
    assert (found[-1].on.isoformat(), found[-1].amount_minor) == last


@pytest.mark.parametrize(
    ("name", "got", "percent", "xirr", "interest"),
    [
        ("housing", 2_880_00, 2_8800, 7.72, 8_640_00),
        ("cement", 5_670_00, 11_3400, 7.56, 945_00),
        ("roads", 135_00, 1_3500, 9.37, 810_00),
        ("steel", 31_980_00, 106_6000, 8.02, 0),
        ("energy", 828_00, 4_1400, 5.68, 1_656_00),
    ],
)
def test_FEAT088_TC21_the_numbers_of_the_five_held_bonds(name, got, percent, xirr, interest):
    found, (bought, quantity, _) = held(name), BOUGHT[name]
    invested = quantity * FACTS[name].face_value_minor
    assert (received(found), returned(found, invested)) == (got, percent)
    assert round(yearly_return(d(bought), invested, found, TODAY), 2) == xirr
    assert sum(one.net_minor for one in next_12_months(found, TODAY)) == interest


def test_FEAT088_TC27_paid_due_and_scheduled():
    found = states(held("housing"))
    assert (found.count("paid"), found.count("due"), found.count("scheduled")) == (4, 1, 22)
    assert found[:6] == ["paid"] * 4 + ["due", "scheduled"]


@pytest.mark.parametrize(
    ("today", "state"), [("2026-08-14", "scheduled"), ("2026-08-15", "scheduled"), ("2026-08-16", "due")]
)
def test_FEAT088_TC27_today_is_still_scheduled(today, state):
    assert lines(plan("housing"), [], d(today))[0].state == state


def test_FEAT088_TC28_not_for_me_counts_0_and_ends_the_danger():
    planned = plan("roads")[:2]
    skipped = Saved("2026-11", "interestAfterTds", 0, 0, 0, None, not_for_me=True)
    found = lines(planned, [skipped], d("2026-12-01"))
    assert states(found) == ["notForMe", "scheduled"]
    assert (found[0].amount_minor, found[0].on, received(found)) == (0, d("2026-11-18"), 0)
    assert state_of(found, None, None, d("2026-12-01")) == State("On-going")
    assert yearly_return(d("2026-11-05"), 10_000_00, found, d("2026-12-01")) is None


def test_FEAT088_TC28_a_bond_whose_only_payout_was_not_for_me_is_not_finished():
    skipped = Saved("2026-11", "maturityRedemption", 0, 0, 0, None, not_for_me=True)
    found = lines(plan("old"), [skipped], TODAY)
    assert state_of(found, None, d("2026-11-30"), TODAY).name != "Matured"


def test_FEAT088_TC29_a_payment_stands_in_its_month_with_its_own_amount_and_day():
    late = Saved("2026-08", "interestAfterTds", 700_00, 0, 77_78, d("2026-09-02"))
    one = lines(plan("housing"), [late], TODAY)[0]
    assert (one.month, one.on, one.paid_on, one.amount_minor) == ("2026-08", d("2026-08-15"), d("2026-09-02"), 700_00)
    assert (one.planned, one.saved) == (plan("housing")[0], late)


def test_FEAT088_TC29_a_payment_in_a_month_without_a_plan_is_still_shown():
    extra = [Saved("2026-10", "interestAfterTds", 5_00, 0, 0, day) for day in (d("2026-10-07"), None)]
    for one, on in zip(extra, ("2026-10-07", "2026-10-01"), strict=True):
        found = lines(plan("energy"), [one], TODAY)
        assert [(line.month, line.on) for line in found[:2]] == [("2026-09", d("2026-09-25")), ("2026-10", d(on))]
        assert (found[1].planned, found[1].state, received(found)) == (None, "paid", 5_00)


def test_FEAT088_TC30_nothing_is_planned_after_a_maturity_payment():
    early = Saved("2026-10", "maturityRedemption", 100_720_00, 100_000_00, 80_00, d("2026-10-15"))
    found = lines(plan("housing"), [early], TODAY)
    assert [one.month for one in found] == ["2026-08", "2026-09", "2026-10"]
    assert state_of(found, None, d("2028-10-15"), TODAY) == State("Matured")


@pytest.mark.parametrize(
    ("on", "months"),
    [
        ("2026-10-14", ["2026-08", "2026-09", "2027-03"]),
        ("2026-10-15", ["2026-08", "2026-09", "2026-10", "2027-03"]),
        ("2026-12-30", ["2026-08", "2026-09", "2026-10", "2026-11", "2026-12", "2027-03"]),
    ],
)
def test_FEAT088_TC30_an_early_exit_cuts_at_its_day_not_at_the_tapped_month(on, months):
    found = lines(plan("housing"), [exit_on("2027-03", on)], TODAY)
    assert [one.month for one in found] == months
    assert (found[-1].state, found[-1].paid_on, found[-1].amount_minor) == ("paid", d(on), 90_000_00)
    assert state_of(found, None, d("2028-10-15"), TODAY) == State("Matured")


def test_FEAT088_TC30_a_payment_saved_before_the_exit_stays():
    found = lines(plan("housing"), [*payments("housing"), exit_on("2026-12", "2026-09-01")], TODAY)
    assert states(found) == ["paid"] * 5


@pytest.mark.parametrize(("days", "name"), [(91, "On-going"), (90, "Maturing"), (0, "Maturing"), (None, "On-going")])
def test_FEAT088_TC22_maturing_from_90_days(days, name):
    end = None if days is None else TODAY + dt.timedelta(days)
    assert state_of((), None, end, TODAY) == State(name)


def test_FEAT088_TC23_the_order_of_the_states():
    due, paid = held("housing"), held("steel")
    fall = Fallen("care", None, "AA-", "A+", None)
    assert state_of(paid, fall, TODAY, TODAY) == State("Matured")
    assert state_of(due, fall, TODAY, TODAY) == State("Danger", "missedPayout")
    assert state_of((), fall, TODAY, TODAY) == State("Danger", "ratingLowered")


def test_FEAT088_TC24_a_lowering_counts_from_the_day_of_the_purchase():
    found = [fall_since(d(day), FALL) for day in ("2026-11-04", "2026-11-05", "2026-11-06")]
    assert found == [Fallen("care", None, "AA-", "A+", d("2026-11-05"))] * 2 + [None]


def test_FEAT088_TC25_raised_again_by_the_same_agency_ends_it():
    again = past(("AA-", "2025-11-05"), ("A+", "2026-11-05"), ("AA-", "2026-12-01"))
    assert fall_since(PURCHASE, again) is None
    other = past(("A", "2025-12-01"), ("AA", "2026-12-01"), agency="icra")
    assert fall_since(PURCHASE, [*FALL, *other]).agency == "care"


def test_FEAT088_TC26_of_two_agencies_the_newest_lowering_is_named():
    second = past(("AA", "2025-12-01"), ("AA-", "2026-12-01"), agency="icra")
    for rows in ([*FALL, *second], [*second, *FALL]):
        assert fall_since(PURCHASE, rows) == Fallen("icra", None, "AA", "AA-", d("2026-12-01"))


def test_FEAT088_TC25_another_agency_that_only_rates_lower_is_no_fall():
    assert fall_since(PURCHASE, [said("AA-", "2026-11-05"), said("A+", "2026-11-05", "icra")]) is None
    assert fall_since(PURCHASE, []) is None


def test_FEAT088_TC24_a_lowering_without_a_day_counts_from_the_day_it_was_first_seen():
    first = said("AA-", None, kind="valid", seen="2026-06-01")
    lower = said("A+", None, seen="2026-07-01")
    assert fall_since(d("2026-06-15"), [first, lower]) == Fallen("care", None, "AA-", "A+", None)
    assert fall_since(d("2026-07-02"), [first, lower]) is None


def test_FEAT088_TC32_the_card_shows_due_then_next_then_last():
    found = held("housing")
    assert last_or_next(found).state == "due"
    assert last_or_next(held("roads")).on == d("2027-01-18")
    assert last_or_next(held("steel")).state == "paid"
    assert last_or_next(()) is None


def test_FEAT088_TC94_only_a_matured_bond_has_a_last_payout():
    """An open bond with no missed and no planned payout has none to show: PF-H3 keeps the word "last" for Matured."""
    came = held("housing")[:4]
    assert states(came) == ["paid"] * 4
    assert last_or_next(came) is None
    sold = exit_on("2026-12", "2026-12-20")
    assert last_or_next([*came, *lines((), [sold], TODAY)]).saved == sold


def test_FEAT088_TC39_next_12_months_end_on_the_same_day_next_year():
    found = lines(plan("roads"), [], d("2027-01-18"))
    months = [one.on.isoformat() for one in next_12_months(found, d("2027-01-18"))]
    assert (len(months), months[0], months[-1]) == (13, "2027-01-18", "2028-01-18")
    leap = lines(plan("housing", credit_day=29), [], d("2028-02-29"))
    assert next_12_months(leap, d("2028-02-29"))[0].on == d("2028-02-29")


def test_FEAT088_TC35_the_percent_is_above_100_and_never_without_an_amount():
    assert returned(held("steel"), 1) == 31_980_00 * 100 * 10_000
    assert returned(held("steel"), 0) is None
    assert returned((), 100) == 0


def test_FEAT088_TC39_a_finished_bond_does_not_count_today():
    found = lines(plan("housing"), [exit_on("2026-10", "2026-10-09", 102_000_00)], TODAY)
    assert yearly_return(d("2026-08-10"), 100_000_00, found, TODAY) == pytest.approx((1.02 ** (365 / 60) - 1) * 100)


def test_FEAT088_TC31_a_month_of_the_old_app_without_a_day_never_lies_before_the_purchase():
    old = Saved("2026-08", "interestAfterTds", 720_00, 0, 80_00)
    with_plan, without = lines(plan("housing"), [old], TODAY), lines((), [old], TODAY)
    assert (with_plan[0].paid_on, without[0].paid_on) == (d("2026-08-15"), d("2026-08-01"))
    at_the_start = [Saved("2026-08", "interestAfterTds", 720_00, 0, 80_00, d("2026-08-10"))]
    expected = yearly_return(d("2026-08-10"), 100_000_00, lines((), at_the_start, TODAY), TODAY)
    assert yearly_return(d("2026-08-10"), 100_000_00, without, TODAY) == expected


@settings(max_examples=300, deadline=None, database=None)
@given(
    name=st.sampled_from(sorted(BOUGHT)),
    picked=st.sets(st.integers(0, 30)),
    today=st.dates(d("2025-06-01"), d("2030-01-01")),
)
def test_FEAT088_TC27_every_planned_month_has_one_line(name, picked, today):
    planned = plan(name)
    saved = [saved_as_planned(one) for n, one in enumerate(planned) if n in picked and not one.principal_minor]
    found = lines(planned, saved, today)
    assert [one.month for one in found] == [one.month for one in planned]
    assert [one.state == "paid" for one in found] == [one.month in {s.month for s in saved} for one in planned]
    assert all((one.state == "due") == (one.on < today) for one in found if one.state != "paid")
    assert received(found) == sum(one.received_minor for one in saved)


@pytest.mark.parametrize("more", [0, 720_00, 800_00])
def test_FEAT088_TC30_the_last_payout_with_the_principal_ends_the_bond(more):
    last, full = plan("housing")[-1], 100_000_00
    [kind] = allowed_kinds(full + more, last, full)
    found = lines(plan("housing"), [Saved(last.month, kind, full + more, full, 0, last.on)], last.on)
    assert state_of(found, None, last.on, last.on) == State("Matured")
