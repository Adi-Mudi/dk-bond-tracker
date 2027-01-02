"""A real case of the Developer: the December payout of a monthly bond came in November, beside the normal one (FEAT-098)."""

import datetime as dt

import pytest
from backend.src.features.portfolio import money
from portfolio_engine import GOAL, buy, detail, portfolio, rupees
from portfolio_help import d
from test_feat033_exit_and_principal import TWELVE_PERCENT, on_the_cards, pay, states

NET, INVESTED, CAME_ON = 90, 10_000, "2026-11-20"  # the December payout is planned for the 15th


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """10 x 1,000 rupees at 12 percent a month, bought on 15 August and linked to a goal; it is 20 November."""
    with portfolio(tmp_path, monkeypatch) as one:
        buy(one, "finance", "2026-08-15", 10, TWELVE_PERCENT)
        one.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", GOAL, one.bond["finance"])
        today(one, 2026, 11, 20)
        for month in ("2026-09", "2026-10", "2026-11"):
            assert pay(one, "finance", month, NET).status_code == 201
        yield one


def today(engine, *day):
    engine.phone.now = dt.datetime(*day, 12, tzinfo=engine.phone.now.tzinfo)


def state_of(engine):
    """The bond as its card says it."""
    bond = detail(engine, "finance").json["bond"]
    return bond["status"], bond["dangerReason"], bond["payoutsDue"], on_the_cards(engine)[bond["id"]]


def cells(engine):
    rows = engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow", query={"cy": "2026"}).json["rows"]
    row = next(one for one in rows if one["bondId"] == engine.bond["finance"])
    return {one["month"]: (one["kind"], rupees(one["amount"])) for one in row["cells"]}


def months_of_the_goal(engine):
    return {
        one["month"]: rupees(one["returns"])
        for one in engine.ask("getGoalDetail", "GET", f"/goals/{GOAL}").json["months"]
    }


def yearly_return(december_on, until):
    came = [("2026-09-15", NET), ("2026-10-15", NET), ("2026-11-15", NET), (december_on, NET), (until, INVESTED)]
    return round(money.xirr([(d("2026-08-15"), -INVESTED), *((d(on), amount) for on, amount in came)]), 2)


def test_FEAT098_TC82_a_payout_that_came_a_month_ahead_is_saved_in_its_own_month(engine):
    assert states(engine, "finance")["2026-12"] == "scheduled"
    answer = pay(engine, "finance", "2026-12", NET, creditDate=CAME_ON)
    assert answer.status_code == 201
    assert (answer.json["month"], answer.json["creditDate"], answer.json["cycleNumber"]) == ("2026-12", CAME_ON, 4)
    assert (answer.json["paymentType"], rupees(answer.json["principal"])) == ("interestAfterTds", 0)
    for day in ((2026, 11, 20), (2026, 12, 14), (2026, 12, 15), (2026, 12, 16), (2026, 12, 31), (2027, 1, 15)):
        today(engine, *day)
        assert states(engine, "finance")["2026-12"] == "paid", day
        assert state_of(engine) == ("On-going", None, 0, ("next", "2027-01-15", NET)), day
    today(engine, 2027, 1, 16)
    assert state_of(engine) == ("Danger", "missedPayout", 1, ("missed", "2027-01-15", NET))


def test_FEAT098_TC83_the_money_of_a_payout_that_came_ahead_counts_once(engine):
    goal = months_of_the_goal(engine)
    pay(engine, "finance", "2026-12", NET, creditDate=CAME_ON)
    today(engine, 2026, 12, 30)
    told = detail(engine, "finance").json
    assert rupees(told["returnsOverview"]["received"]) == 4 * NET
    assert told["returnsOverview"]["percentReturned"] == 3.6
    assert (told["payoutCounts"]["paid"], told["payoutCounts"]["due"]) == (4, 0)
    assert [cells(engine)[month] for month in ("2026-10", "2026-11", "2026-12")] == [("paid", NET)] * 3
    # The goal counts it in December, the month of the payout, and not in the one in which it came (GL-39).
    after = months_of_the_goal(engine)
    assert {month: after[month] - goal[month] for month in after if after[month] != goal[month]} == {"2026-12": NET}
    # Only the yearly return looks at the day on which the money came.
    shown = told["returnsOverview"]["xirrPercent"]
    assert shown == yearly_return(CAME_ON, "2026-12-30") != yearly_return("2026-12-15", "2026-12-30")


def test_FEAT098_TC84_a_payout_that_came_ahead_and_is_seen_only_when_it_is_due(engine):
    today(engine, 2026, 12, 20)
    assert state_of(engine) == ("Danger", "missedPayout", 1, ("missed", "2026-12-15", NET))
    answer = pay(engine, "finance", "2026-12", NET, creditDate=CAME_ON)
    assert (answer.status_code, answer.json["creditDate"]) == (201, CAME_ON)
    assert state_of(engine) == ("On-going", None, 0, ("next", "2027-01-15", NET))
    told = detail(engine, "finance").json["returnsOverview"]
    assert (rupees(told["received"]), told["xirrPercent"]) == (4 * NET, yearly_return(CAME_ON, "2026-12-20"))
