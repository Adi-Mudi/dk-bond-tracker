import datetime as dt
from decimal import Decimal

import pytest
from backend.src.features.sync.payouts import months_left, plan_of
from backend.src.features.sync.rules import SourceFacts, next_interest
from stored import ISIN, d, rated, whole_bond
from watchlist_help import NO_OWN

GOOD = rated("AA", "care", d(1))


def plan(today, end, pays="monthly", credit_day=None, coupon=9, **more):
    facts = SourceFacts(
        "typed", maturity_on=end, payout_cycle=pays, credit_day=credit_day, coupon_percent=Decimal(coupon), **more
    )
    return plan_of(facts, next_interest(facts, (), today), today)


@pytest.mark.parametrize(
    ("today", "end", "months"),
    [
        (d(27), d(31, 3, 2029), 27),
        (d(27), d(27, 1, 2027), 1),
        (d(28), d(27, 1, 2027), 0),
        (d(31, 1), d(28, 2), 1),
        (d(31, 1, 2028), d(29, 2, 2028), 1),
        (d(29, 2, 2028), d(28, 2, 2029), 12),
        (d(29, 2, 2028), d(29, 3, 2028), 1),
        (d(30, 11), d(31, 12), 1),
        (d(31, 12), d(30, 11, 2027), 11),
    ],
)
def test_FEAT247_ILF10_TC1_whole_months_also_at_the_end_of_a_month(today, end, months):
    assert months_left(today, end) == months


def test_FEAT247_ILF10_TC2_every_day_of_four_years_counts_down_by_at_most_one():
    end = d(29, 2, 2028)
    counts = [months_left(end - dt.timedelta(days=days), end) for days in range(1461)]
    assert all(0 <= later - earlier <= 1 for earlier, later in zip(counts, counts[1:], strict=False))
    assert (counts[0], counts[-1]) == (0, 47)


@pytest.mark.parametrize(("days", "soon"), [(91, False), (90, True), (0, True)])
def test_FEAT247_AC1_TC3_orange_from_90_days(days, soon):
    found = plan(d(27), d(27) + dt.timedelta(days=days))
    assert (found.days_left, found.ends_soon, found.ended) == (days, soon, False)


def test_FEAT247_AC1_TC4_today_is_the_last_day_and_yesterday_has_ended():
    last = plan(d(27), d(27), credit_day=27)
    assert (last.months_left, last.days_left, last.payments_left, last.coming.on) == (0, 0, 1, d(27))
    ended = plan(d(28), d(27))
    assert (ended.ended, ended.months_left, ended.payments_left, ended.coming) == (True, None, 0, None)


def test_FEAT247_AC1_TC5_no_end_date_and_no_date_at_all():
    endless = plan(d(27), None, no_end_date=True)
    assert (endless.no_end_date, endless.months_left, endless.payments_left) == (True, None, None)
    assert plan(d(27), None).no_end_date is False


@pytest.mark.parametrize(
    ("pays", "credit_day", "end", "count", "first"),
    [
        ("monthly", 31, d(31, 3, 2029), 28, d(31)),
        ("monthly", 5, d(31, 3, 2029), 27, d(5, 1, 2027)),
        ("quarterly", 14, d(14, 4, 2027), 2, d(14, 1, 2027)),
        ("annual", 1, d(1, 6, 2028), 2, d(1, 6, 2027)),
        ("atMaturity", None, d(31, 3, 2030), 1, d(31, 3, 2030)),
    ],
)
def test_FEAT247_AC2_TC6_the_payments_that_are_left(pays, credit_day, end, count, first):
    found = plan(d(27), end, pays, credit_day)
    assert (found.payments_left, found.coming.on) == (count, first)


@pytest.mark.parametrize("pays", ["monthly", "atMaturity"])
def test_FEAT247_AC2_TC7_a_coupon_of_0_pays_no_interest(pays):
    found = plan(d(27), d(27, 12, 2027), pays, 27, coupon=0)
    assert (found.payments_left, found.coming, found.months_left) == (0, None, 12)


def months(engine, **query):
    return engine.ask("getWatchMonths", "GET", "/watch/months", query={"isin": ISIN, **query})


def test_FEAT247_AC3_TC8_the_open_form_counts_the_typed_values_on_the_stored_facts(engine):
    assert months(engine).json["monthsLeft"] is None
    assert months(engine, maturityDate="2027-12-20").json["monthsLeft"] == 12
    engine.fetch(whole_bond("nsdl", GOOD))
    before = engine.everything()
    assert months(engine).json == {
        "maturityDate": "2032-01-19",
        "noEndDate": False,
        "ended": False,
        "monthsLeft": 60,
        "daysLeft": 1856,
        "endsSoon": False,
        "paymentsLeft": 61,
        "nextInterestDate": "2027-01-19",
        "nextInterestEstimated": True,
    }
    assert months(engine, payoutCycle="annual").json["paymentsLeft"] == 6
    assert months(engine, noEndDate="true").json["noEndDate"] is True
    assert months(engine, couponPercent="0").json["paymentsLeft"] == 0
    assert engine.everything() == before


@pytest.mark.parametrize(
    "query",
    [
        {"maturityDate": "2030-02-30"},
        {"maturityDate": "2200-01-01"},
        {"maturityDate": "2030-01-01", "noEndDate": "true"},
        {"creditDay": "32"},
        {"couponPercent": "101"},
        {"isin": "abc"},
    ],
)
def test_FEAT247_AC3_TC9_a_wrong_typed_value_is_400(engine, query):
    answer = months(engine, **query)
    assert (answer.status_code, answer.json["code"]) == (400, "validationError")


def test_FEAT247_AC4_TC10_card_details_and_form_show_one_number(engine):
    engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"maturityDate": "2028-06-30"})
    [card] = engine.bonds().json["items"]
    detail = engine.detail(card["id"]).json
    form = months(engine, maturityDate="2028-06-30").json
    assert card["payoutPlan"] == detail["bond"]["payoutPlan"] == detail["facts"]["payoutPlan"] == form
    assert form["monthsLeft"] == 18


def test_FEAT247_AC5_TC11_an_ended_bond_is_matured_before_it_is_in_danger(engine):
    engine.saved(whole_bond("nsdl", rated("D", "care", d(1))))
    engine.phone.run("UPDATE bond_instrument SET maturity_on = '2026-12-19'")
    [card] = engine.bonds().json["items"]
    assert (card["status"], card["payoutPlan"]["ended"]) == ("Matured", True)
