"""Interest, principal, TDS and the yearly return (FEAT-033, plan of the engine 4 and 8)."""

import datetime as dt

import pytest
from backend.src.features.portfolio.money import (
    Parts,
    Payout,
    allowed_kinds,
    check_day,
    check_exit,
    kind_of,
    parts,
    tds_of,
    xirr,
)
from hypothesis import given, settings
from hypothesis import strategies as st
from portfolio_help import TODAY, d, plan

INTEREST, LAST = plan("housing")[0], plan("housing")[-1]
FULL = 100_000_00
KINDS = ["interestAfterTds", "grossInterest", "interestPlusPrincipal", "principalOnly", "maturityRedemption"]
AMOUNT = st.integers(1, 2 * 10**12) | st.integers(1, 1000)


def planned(gross, principal=0):
    return Payout(1, d("2026-12-15"), gross, tds_of(gross), principal)


@pytest.mark.parametrize(
    ("gross", "tds"), [(0, 0), (1, 0), (4, 0), (5, 1), (14, 1), (15, 2), (791_65, 79_17), (791_67, 79_17)]
)
def test_FEAT033_MONEY_TC01_tds_is_a_tenth_rounded_half_up(gross, tds):
    assert tds_of(gross) == tds


@pytest.mark.parametrize(
    ("kind", "amount", "tds_on", "line", "expected"),
    [
        ("interestAfterTds", 720_00, True, INTEREST, Parts(800_00, 0, 80_00)),
        ("interestAfterTds", 720_00, False, INTEREST, Parts(720_00, 0, 0)),
        ("interestAfterTds", 700_00, True, INTEREST, Parts(777_78, 0, 77_78)),
        ("interestAfterTds", 700_00, True, None, Parts(777_78, 0, 77_78)),
        ("grossInterest", 800_00, True, INTEREST, Parts(800_00, 0, 0)),
        ("principalOnly", 500_00, True, INTEREST, Parts(0, 500_00, 0)),
        ("interestPlusPrincipal", 1_720_00, True, INTEREST, Parts(800_00, 1_000_00, 80_00)),
        ("interestPlusPrincipal", 1_800_00, False, INTEREST, Parts(800_00, 1_000_00, 0)),
        ("interestPlusPrincipal", 1_000_00, True, None, Parts(0, 1_000_00, 0)),
        ("maturityRedemption", 100_720_00, True, LAST, Parts(800_00, FULL, 80_00)),
        ("maturityRedemption", 100_800_00, False, LAST, Parts(800_00, FULL, 0)),
        ("maturityRedemption", FULL, True, LAST, Parts(0, FULL, 0)),
        ("maturityRedemption", 100_720_00, True, None, Parts(800_00, FULL, 80_00)),
    ],
)
def test_FEAT033_MONEY_TC02_what_a_typed_amount_becomes(kind, amount, tds_on, line, expected):
    assert parts(kind, amount, tds_on, line, FULL) == expected


@pytest.mark.parametrize(
    ("kind", "amount", "problem"),
    [
        ("interestAfterTds", 0, "notPositive"),
        ("principalOnly", -1, "notPositive"),
        ("principalOnly", FULL + 1, "aboveThePrincipal"),
        ("maturityRedemption", FULL - 1, "belowThePrincipal"),
        ("interestPlusPrincipal", 719_99, "belowTheInterest"),
        ("interestPlusPrincipal", 720_00, "noPrincipal"),
        ("interestPlusPrincipal", 720_01 + FULL, "aboveThePrincipal"),
    ],
)
def test_FEAT033_MONEY_TC03_what_is_refused(kind, amount, problem):
    assert parts(kind, amount, True, INTEREST, FULL) == problem


def test_FEAT033_MONEY_TC04_the_borders_of_the_principal_are_allowed():
    assert parts("principalOnly", FULL, True, INTEREST, FULL) == Parts(0, FULL, 0)
    assert parts("interestPlusPrincipal", 720_01, True, INTEREST, FULL) == Parts(800_00, 1, 80_00)
    assert parts("interestPlusPrincipal", 720_00 + FULL, True, INTEREST, FULL) == Parts(800_00, FULL, 80_00)


def test_FEAT033_MONEY_TC05_a_typed_net_takes_the_planned_tds():
    line = planned(5)  # net 4: a ninth of it would be no TDS at all
    assert parts("interestAfterTds", 4, True, line, FULL) == Parts(5, 0, 1)
    assert parts("maturityRedemption", 4 + FULL, True, line, FULL) == Parts(5, FULL, 1)


@settings(max_examples=1000, deadline=None, database=None)
@given(kind=st.sampled_from(KINDS), amount=AMOUNT, tds_on=st.booleans(), gross=AMOUNT, full=AMOUNT)
def test_FEAT033_MONEY_TC06_interest_and_principal_are_amount_and_tds(kind, amount, tds_on, gross, full):
    found = parts(kind, amount, tds_on, planned(gross), full)
    if isinstance(found, str):
        return
    assert found.interest_minor + found.principal_minor == amount + found.tds_minor
    assert min(found.interest_minor, found.principal_minor, found.tds_minor) >= 0
    assert found.principal_minor <= full
    assert 10 * found.tds_minor <= found.interest_minor + 5  # the check of the table


@settings(max_examples=1000, deadline=None, database=None)
@given(gross=AMOUNT, full=AMOUNT)
def test_FEAT033_MONEY_TC07_the_planned_amounts_give_the_plan_again(gross, full):
    line = planned(gross, full)
    assert line.net_minor + line.tds_minor == gross
    assert parts("maturityRedemption", line.total_minor, True, line, full) == Parts(gross, full, line.tds_minor)
    if line.net_minor:
        assert parts("interestAfterTds", line.net_minor, True, planned(gross), full) == Parts(gross, 0, line.tds_minor)


@pytest.mark.parametrize(
    ("amount", "line", "expected"),
    [
        (720_00, INTEREST, ("interestAfterTds", True)),
        (800_00, INTEREST, ("grossInterest", False)),
        (FULL, INTEREST, ("principalOnly", False)),
        (100_720_00, INTEREST, ("interestPlusPrincipal", True)),
        (100_800_00, INTEREST, ("interestPlusPrincipal", False)),
        (100_720_00, LAST, ("maturityRedemption", True)),
        (100_800_00, LAST, ("maturityRedemption", False)),
        (FULL, LAST, ("maturityRedemption", True)),
        (FULL - 1, LAST, ("principalOnly", False)),
        (750_00, INTEREST, None),
        (0, INTEREST, None),
        (1, planned(0), None),
    ],
)
def test_FEAT033_MONEY_TC08_the_type_that_fits_an_amount(amount, line, expected):
    assert kind_of(amount, line, FULL) == expected


@pytest.mark.parametrize(
    ("net", "off", "fits"),
    [
        (50_00, 1, True),
        (50_00, 1_00, True),
        (50_00, 1_01, False),
        (100_00, 1_00, True),
        (300_00, 3_00, True),
        (300_00, 3_01, False),
        (500_00, 5_00, True),
        (90_000_00, 5_00, True),
        (90_000_00, 5_01, False),
    ],
)
@pytest.mark.parametrize("sign", [1, -1])
def test_FEAT033_MONEY_TC09_how_far_an_amount_may_be_off(net, off, fits, sign):
    line = Payout(1, TODAY, net * 2, net, 0)
    assert (kind_of(net + sign * off, line, 10**12) is not None) == fits


@pytest.mark.parametrize(
    ("on", "problem"),
    [("2026-12-31", "inTheFuture"), ("2026-12-30", None), ("2026-08-10", None), ("2026-08-09", "beforeThePurchase")],
)
def test_FEAT033_MONEY_TC10_a_day_between_the_purchase_and_today(on, problem):
    assert check_day(d(on), d("2026-08-10"), TODAY) == problem
    wrong = (("exitDate", problem),) if problem else ()
    assert check_exit(d(on), 1, d("2026-08-10"), TODAY) == wrong


def test_FEAT033_MONEY_TC11_an_exit_names_every_wrong_field():
    assert check_exit(d("2026-12-31"), 0, d("2026-08-10"), TODAY) == (
        ("exitDate", "inTheFuture"),
        ("liquidationProceeds", "notPositive"),
    )


def test_FEAT033_MONEY_TC12_a_year_has_365_days():
    flows = [(d("2025-01-01"), -100), (d("2026-01-01"), 110)]
    assert round(xirr(flows), 6) == 10
    assert round(xirr(flows, 365.25), 2) == 10.01
    assert round(xirr([(d("2025-01-01"), -200), (d("2026-01-01"), 100)]), 6) == -50


@pytest.mark.parametrize(
    "flows",
    [
        [],
        [(d("2026-01-01"), -100)],
        [(d("2026-01-01"), -100), (d("2026-01-01"), 110)],
        [(d("2026-01-01"), -100), (d("2026-01-01"), 100)],
        [(d("2026-01-01"), 0), (d("2026-06-01"), 110)],
        [(d("2026-01-01"), -100), (d("2026-02-01"), 200)],
        [(d("2025-01-01"), -100), (d("2026-01-01"), 4)],
        [(dt.date.min, -100), (d("2026-01-01"), 4)],
    ],
)
def test_FEAT033_MONEY_TC13_no_return_between_the_borders_is_no_number(flows):
    assert xirr(flows) is None


@settings(max_examples=300, deadline=None, database=None)
@given(
    rate=st.floats(-90, 450),
    amounts=st.lists(st.tuples(st.integers(30, 4000), st.integers(1000, 10**9)), min_size=1, max_size=40),
)
def test_FEAT033_MONEY_TC14_the_return_is_found_again(rate, amounts):
    first = d("2015-01-01")
    paid = sum(amount / (1 + rate / 100) ** (days / 365) for days, amount in amounts)
    flows = [(first, -paid), *((first + dt.timedelta(days), amount) for days, amount in amounts)]
    assert xirr(flows) == pytest.approx(rate, abs=1e-6)


@pytest.mark.parametrize(
    ("amount", "line", "full", "expected"),
    [
        (FULL, LAST, FULL, ["maturityRedemption"]),
        (FULL + LAST.net_minor, LAST, FULL, ["maturityRedemption"]),
        (FULL + LAST.gross_minor, LAST, FULL, ["maturityRedemption"]),
        (FULL - 1, LAST, FULL, KINDS),
        (FULL, INTEREST, FULL, KINDS),
        (FULL + INTEREST.net_minor, INTEREST, FULL, KINDS),
        (100_000_00, plan("bank")[-1], 100_000_00, KINDS),
        (FULL, None, FULL, KINDS),
    ],
)
def test_FEAT033_MONEY_TC15_the_last_payout_with_the_principal_is_a_maturity(amount, line, full, expected):
    assert list(allowed_kinds(amount, line, full)) == expected
    refused = [kind for kind in KINDS if parts(kind, amount, True, line, full) == "onlyMaturity"]
    assert refused == [kind for kind in KINDS if kind not in expected]


def test_FEAT033_MONEY_TC16_less_than_the_principal_on_the_last_day_stays_as_it_was():
    assert parts("principalOnly", FULL - 1, True, LAST, FULL) == Parts(0, FULL - 1, 0)
    assert parts("interestPlusPrincipal", FULL - 1, True, LAST, FULL) == Parts(800_00, FULL - 1 - 720_00, 80_00)
    assert parts("maturityRedemption", FULL - 1, True, LAST, FULL) == "belowThePrincipal"


@settings(max_examples=1000, deadline=None, database=None)
@given(gross=AMOUNT, full=AMOUNT, more=st.integers(0, 10**6), last=st.booleans())
def test_FEAT033_MONEY_TC17_a_suggested_type_is_always_allowed(gross, full, more, last):
    line = planned(gross, full if last else 0)
    for amount in (line.net_minor, gross, full + more, full + line.net_minor, full + gross):
        found = kind_of(amount, line, full)
        assert found is None or found[0] in allowed_kinds(amount, line, full)
