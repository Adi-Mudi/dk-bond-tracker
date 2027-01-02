"""A real case: the payout of December arrived in November, beside the normal one of November (FEAT-098).

Example Finance pays 72 rupees after TDS on the 12th of each month, for 10 bonds bought on 20 August 2026."""

import datetime as dt

import pytest
from portfolio_engine import at, buy, detail, portfolio, rupees
from watchlist_help import money

GOAL = "H" * 26
EARLY = "2026-11-14"  # 28 days before 12 December


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        buy(one, "finance", "2026-08-20", 10, '{"coupon_percent":96000,"credit_day":12,"payout_cycle":"monthly"}')
        one.phone.run(
            "INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, goal_status, created_at)"
            " VALUES (?, 'Example Travel', 5000, '2026-08-01', '2027-12-31', 'active', ?)",
            GOAL,
            one.now_ms(),
        )
        one.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", GOAL, one.bond["finance"])
        for month in ("2026-09", "2026-10", "2026-11"):  # 1. November is saved in the cell of November
            assert pay(one, month, f"{month}-12").status_code == 201
        yield one


def pay(engine, month, on, **more):
    body = {"month": month, "amount": money(72), "remarksChip": "other", "creditDate": on} | more
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond['finance']}/payments", body)


def lines(engine, month):
    return [one for one in detail(engine, "finance").json["payouts"] if one["month"] == month]


def goal(engine):
    return engine.ask("getGoalDetail", "GET", f"/goals/{GOAL}").json


def returns_of(engine):
    return {one["month"]: rupees(one["returns"]) for one in goal(engine)["months"] if rupees(one["returns"])}


def cells(engine):
    """Payout Details of 2026 and 2027."""
    found = {}
    for year in ("2026", "2027"):
        rows = engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow", query={"cy": year}).json["rows"]
        [row] = [one for one in rows if one["bondId"] == engine.bond["finance"]]
        found |= {one["month"]: one["kind"] for one in row["cells"]}
    return found


def yearly(today, *flows):
    """The yearly return worked out here, by halving: the flows are days with what came."""
    bought = dt.date(2026, 8, 20)
    all_of_them = [(dt.date.fromisoformat(on), came) for on, came in (*flows, (today, 10_000))]
    low, high = 0.0, 1.0
    for _ in range(60):
        rate = (low + high) / 2
        worth = sum(came / (1 + rate) ** ((on - bought).days / 365) for on, came in all_of_them)
        low, high = (rate, high) if worth > 10_000 else (low, rate)
    return round(low * 100, 2)


def assert_told(engine, today, due=0):
    """December is paid, nothing is missed, January is next, and the money is counted once."""
    engine.phone.now = at(today)
    told = detail(engine, "finance").json
    [december] = lines(engine, "2026-12")
    assert (december["state"], december["date"], rupees(december["amount"])) == ("paid", EARLY, 72)
    bond = told["bond"]
    assert (bond["status"], bond["dangerReason"], bond["payoutsDue"]) == ("On-going", None, 0)
    block = bond["payoutBlock"]
    assert (block["label"], block["date"], rupees(block["amount"])) == ("next", "2027-01-12", 72)
    assert (told["payoutCounts"]["paid"], told["payoutCounts"]["due"]) == (4, 0)
    overview = told["returnsOverview"]
    assert rupees(overview["received"]) == 4 * 72
    came = [(f"{month}-12", 72) for month in ("2026-09", "2026-10", "2026-11")]
    assert overview["xirrPercent"] == pytest.approx(yearly(today, *came, (EARLY, 72)), abs=0.011)
    if today > "2026-12-12":  # the day in November counts: a little more than with the planned day
        assert overview["xirrPercent"] > yearly(today, *came, ("2026-12-12", 72))
    table = cells(engine)
    assert (table["2026-11"], table["2026-12"], table["2027-01"]) == ("paid", "paid", "sched")
    # The goal counts a payout in the month it was planned for, as Payout Details shows it: the months count, not the days.
    assert returns_of(engine) == dict.fromkeys(("2026-09", "2026-10", "2026-11", "2026-12"), 72)
    [linked] = goal(engine)["linkedBonds"]
    assert rupees(linked["totalInterestReceived"]) == 4 * 72


def test_FEAT098_TC85_the_payout_of_december_came_in_november(engine):
    """2. In November the owner opens December, which is still Scheduled. 3. and 4. What the app shows from then on."""
    engine.phone.now = at("2026-11-20")
    [december] = lines(engine, "2026-12")
    assert (december["state"], december["date"]) == ("scheduled", "2026-12-12")
    answer = pay(engine, "2026-12", EARLY)
    assert (answer.status_code, answer.json["month"], answer.json["creditDate"]) == (201, "2026-12", EARLY)
    parts = [rupees(answer.json[name]) for name in ("interest", "tds", "principal")]
    assert parts == [80, 8, 0]
    for today in ("2026-11-20", "2026-12-12", "2026-12-13", "2026-12-31", "2027-01-12"):
        assert_told(engine, today)
    assert pay(engine, "2026-12", "2026-12-12").status_code == 409  # a second time it is refused
    engine.phone.now = at("2027-01-13")
    block = detail(engine, "finance").json["bond"]["payoutBlock"]
    assert (block["label"], block["date"]) == ("missed", "2027-01-12")  # only January can be missed now


def test_FEAT098_TC86_the_owner_sees_it_only_when_december_is_due(engine):
    """5. In December the cell is Due and the bond in Danger; saved with the day in November, the Danger goes away."""
    engine.phone.now = at("2026-12-20")
    bond = detail(engine, "finance").json["bond"]
    assert (bond["status"], bond["dangerReason"], bond["payoutsDue"]) == ("Danger", "missedPayout", 1)
    assert (bond["payoutBlock"]["label"], bond["payoutBlock"]["date"]) == ("missed", "2026-12-12")
    answer = pay(engine, "2026-12", EARLY)
    assert (answer.status_code, answer.json["creditDate"]) == (201, EARLY)
    for today in ("2026-12-20", "2027-01-12"):
        assert_told(engine, today)
