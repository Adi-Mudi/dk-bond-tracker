"""The strength of the tests (FEAT-242 XC-28): the share of noticed changes, and the edges of the rules that mutmut found."""

import datetime as dt
import importlib.util
import time
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest
from backend.src.features.maintenance import rules as old
from backend.src.features.sync import rules as web
from backend.src.features.watchlist import rules
from backend.src.features.watchlist.own_values import OwnRating

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("strength_test", ROOT / "config/scripts/strength_test.py")
strength = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(strength)
ONE = rules.Active("1", "INE001A07AB1", "001A", "acme", "Acme", "Grip", "grip", True)


@pytest.fixture
def in_india(monkeypatch):
    """The clock of the phone stands on Indian time, that of the build computer on UTC."""
    monkeypatch.setenv("TZ", "Asia/Kolkata")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def test_FEAT242_XC28_TC115_every_file_that_a_test_reads_is_copied(monkeypatch, tmp_path):
    """One file was missing in the copy, so no run with planted changes could start."""
    monkeypatch.setattr(strength, "WORK", tmp_path / "strength")
    strength.prepare(strength.RULES, [])
    copied = tomllib.loads((tmp_path / "strength/from/pyproject.toml").read_text(encoding="utf-8"))["tool"]["mutmut"]
    beside = {one.name for one in (ROOT / "apps/backend").iterdir() if one.is_file()}
    tests = "".join(one.read_text(encoding="utf-8") for one in (ROOT / "apps/backend/tests").glob("*.py"))
    read = {name for name in beside if f'"apps/backend/{name}"' in tests}
    assert "requirements-android.lock" in read <= {one.removeprefix("backend/") for one in copied["also_copy"]}


@pytest.mark.parametrize(("killed", "timeout", "percent"), [(70, 0, 70), (60, 10, 70), (100, 0, 100)])
def test_FEAT242_XC28_TC115_the_share_counts_every_noticed_change(killed, timeout, percent):
    assert strength.share({"killed": killed, "timeout": timeout, "total": 100}) == percent >= strength.LIMIT


@pytest.mark.parametrize(("killed", "total"), [(69, 100), (0, 100), (0, 0)])
def test_FEAT242_XC28_TC116_weak_or_missing_tests_are_below_the_limit(killed, total):
    assert strength.share({"killed": killed, "timeout": 0, "total": total}) < strength.LIMIT


def test_FEAT242_XC28_TC117_half_a_paisa_is_rounded_up():
    assert (old.paise("0.125"), old.percent("0.00125")) == (13, 13)


def test_FEAT242_XC28_TC118_the_old_times_do_not_follow_the_clock_of_the_phone(in_india):
    assert old.instant("1970-01-02 00:00:00", 5) == 86_400_000
    found = web.moment("Tue, 01 Dec 2026 02:00:00 +0530")
    assert (found, found.date()) == (dt.datetime(2026, 11, 30, 20, 30, tzinfo=dt.UTC), dt.date(2026, 11, 30))


def test_FEAT242_XC28_TC119_september_to_december_count_as_months():
    assert [old.month_no(f"2026-{month}") - 2026 * 12 for month in ("09", "10", "11", "12")] == [9, 10, 11, 12]


@pytest.mark.parametrize(
    ("end", "why"),
    [
        ("2026-01-10", "the end date is not after the start date"),
        ("2026-01-09", "the end date is not after the start date"),
        ("soon", 'the end date "soon" is not a date'),
        ("2026-01-11", None),
    ],
)
def test_FEAT242_XC28_TC120_an_old_goal_ends_after_it_starts(end, why):
    goal = {"monthly_amount": 1, "start_date": "2026-01-10", "target_end_date": end}
    assert old.goal_problem(goal, "Car", "2026-01-10", old.day(end)) == why


def test_FEAT242_XC28_TC120_an_old_goal_needs_a_real_amount():
    assert old.goal_problem({"monthly_amount": None}, "Car", None, None) == "the monthly amount is missing"
    assert old.goal_problem({"monthly_amount": -1}, "Car", None, None) == 'the monthly amount "-1" is below 0'


def test_FEAT242_XC28_TC121_a_refusal_names_only_the_rule():
    assert old.refused(ValueError("B2: the amount: 5")) == "the new app's rule B2 refuses it"


def test_FEAT242_XC28_TC122_a_percent_with_a_second_line_is_read():
    assert web.percent("8.5% p.a.\npaid each month") == web.percent("8.5")


@pytest.mark.parametrize(
    ("other", "same"),
    [
        ({}, False),
        ({"company": "001A"}, True),
        ({"name": "acme"}, True),
        ({"left_out": frozenset({"acme"})}, True),
    ],
)
def test_FEAT242_XC28_TC123_bonds_without_a_name_are_not_of_one_company(other, same):
    second = replace(ONE, **{"entry": "2", "isin": "INE002A07AB1", "company": "002A", "name": "", **other})
    assert (ONE.is_of_company(second), second.is_of_company(ONE)) == (same, same)
    assert replace(ONE, name="").is_of_company(replace(second, name="", left_out=frozenset())) == (
        other.get("company") == "001A"
    )


@pytest.mark.parametrize(
    ("active", "reason"),
    [
        ({}, "alreadyWatched"),
        ({"broker_key": "wint"}, None),
        ({"isin": "INE001A07AB2"}, "companyWatched"),
        ({"watching": False}, "companyBought"),
        ({"entry": "2"}, None),
    ],
)
def test_FEAT242_XC28_TC124_the_reason_why_a_bond_is_refused(active, reason):
    stands = replace(ONE, **active)
    assert rules.in_the_way(replace(ONE, entry="2"), [stands]) == (reason and (reason, stands))


@pytest.mark.parametrize(("days", "status"), [(-1, "Matured"), (0, "Maturing"), (None, "On-going")])
def test_FEAT242_XC28_TC125_the_status_on_the_last_days(days, status):
    assert rules.status_of(days, in_danger=False) == status


def test_FEAT242_XC28_TC125_a_bond_in_danger_says_so_until_it_ended():
    assert [rules.status_of(days, in_danger=True) for days in (-1, 0, None)] == ["Matured", "Danger", "Danger"]


def test_FEAT242_XC28_TC125_maturing_starts_on_its_first_day():
    found = [rules.status_of(rules.SOON_DAYS + more, in_danger=False) for more in (0, 1)]
    assert found == ["Maturing", "On-going"]


@pytest.mark.parametrize(("grade", "level"), [("A-", "none"), ("BBB+", "raised"), ("BBB-", "raised"), ("BB+", "high")])
def test_FEAT242_XC28_TC126_the_levels_of_the_risk_and_what_it_keeps(grade, level):
    assert rules.rated(grade, "other", "Brickwork") == rules.Risk(level, grade, "other", "Brickwork")


def test_FEAT242_XC28_TC126_the_worse_rating_counts():
    website = web.BondFacts(web.SourceFacts("nse", ONE.isin), web.Rating("AA", "other", name="Brickwork"), {})
    assert rules.risk_of(website, None) == rules.Risk("none", "AA", "other", "Brickwork")
    assert rules.risk_of(website, OwnRating("BBB", "care")) == rules.Risk("raised", "BBB", "care")
    assert rules.risk_of(website, OwnRating(None, None)) == rules.Risk("high", unrated=True)
    assert rules.risk_of(website, OwnRating("AA+", "care")).grade == "AA"
    assert rules.risk_of(website, OwnRating("A", "care")).grade == "A"
    assert rules.risk_of(website, None, no_end_date=True) == rules.Risk(
        "high", "AA", "other", "Brickwork", no_end_date=True
    )
    assert rules.risk_of(None, None) == rules.Risk("high")


@pytest.mark.parametrize(
    ("cycle", "of_the_day", "day"),
    [("monthly", "monthly", 15), ("monthly", "yearly", None), ("atMaturity", None, None)],
)
def test_FEAT242_XC28_TC127_the_day_of_the_interest_belongs_to_the_cycle(cycle, of_the_day, day):
    first = web.SourceFacts("nse", ONE.isin, payout_cycle=cycle)
    second = web.SourceFacts("nsdl", ONE.isin, payout_cycle=of_the_day, credit_day=15)
    assert web.merge(ONE.isin, [first, second]).facts.credit_day == day


def test_FEAT242_XC28_TC128_the_smallest_values_of_the_old_app():
    assert (old.whole(1), old.whole(0), old.number_problem(0, "amount")) == (1, None, None)
    assert [old.payment_state(amount, "2026-01") for amount in (0, 0.5, 1)] == [None, "paid", "paid"]
