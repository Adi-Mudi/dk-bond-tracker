"""The list of the goals, making and changing one, in the running engine (FEAT-060, slice 4 of Portfolio and Goals)."""

import datetime as dt
import sqlite3
import time

import pytest
from backend.src.features.goals import repository
from backend.src.features.goals.service import open_goal
from backend.src.shared.db import answers
from backend.src.shared.errors import RuleViolated
from goals_help import GOALS, NOON, Goals, at_once, fill, places, wanted
from watchlist_help import money, tap

CAR = wanted("Car", "2027-01-01", "2028-10-31", 50_000)


@pytest.fixture
def goals(engine):
    return Goals(engine)


def said(one):
    """What the list shows of a goal."""
    numbers = (one["savedAmount"]["amountMinor"] // 100, one["targetAmount"]["amountMinor"] // 100)
    months = (one["totalMonths"], one["completedMonths"], one["missedMonthsCount"])
    return one["name"], numbers, months, one["status"], one["health"]


def names(answer):
    return [one["name"] for one in answer.json["items"]]


def test_FEAT060_TC3_the_list_has_the_numbers_of_the_three_example_goals(goals):
    goals.examples()
    answer = goals.all()
    assert [said(one) for one in answer.json["items"]] == [
        ("Family Vacation 2027", (10_135, 140_000), (14, 1, 0), "active", "onTrack"),
        ("Child Education Fund", (102_880, 700_000), (28, 1, 4), "active", "behind"),
        ("Emergency Fund", (31_980, 30_000), (6, 1, None), "achieved", "achieved"),
    ]
    assert (answer.json["total"], answer.json["nextCursor"]) == (3, None)
    assert answer.json["counts"] == {"all": 3, "active": 2, "achieved": 1, "archived": 0}
    child = answer.json["items"][1]
    assert (child["startDate"], child["endDate"]) == ("2026-07-01", "2028-10-31")
    assert (child["monthlyAmount"], child["note"], child["paceText"]) == (money(25_000), None, None)


def test_FEAT060_TC3_no_goal_is_an_empty_list(goals):
    assert goals.all().json == {
        "items": [],
        "nextCursor": None,
        "total": 0,
        "counts": {"all": 0, "active": 0, "achieved": 0, "archived": 0},
    }


def test_FEAT060_TC1_open_goals_by_end_month_then_completed_then_archived(goals):
    goals.put("gone", "2026-01-01", "2026-02-28", 1, status="archived")
    goals.put("done", "2026-01-01", "2026-02-28", 0)
    goals.put("late", "2026-12-01", "2028-01-31", 1)
    goals.put("Same month, later day", "2026-12-01", "2027-12-31", 1)
    goals.put("same month, earlier start", "2026-11-30", "2027-12-31", 1)
    by_state = names(goals.all())
    assert by_state == ["same month, earlier start", "Same month, later day", "late", "done", "gone"]
    assert names(goals.all(sort="name")) == [
        "late",
        "same month, earlier start",
        "Same month, later day",
        "done",
        "gone",
    ]


def test_FEAT060_TC1_the_list_comes_in_pages(goals):
    for number in range(5):
        goals.put(f"Goal {number}", "2026-12-01", f"2027-0{number + 1}-28", 1)
    first = goals.all(limit=2)
    second = goals.all(limit=2, cursor=first.json["nextCursor"])
    third = goals.all(limit=2, cursor=second.json["nextCursor"])
    assert names(first) + names(second) + names(third) == [f"Goal {number}" for number in range(5)]
    assert (third.json["nextCursor"], first.json["total"], third.json["counts"]["all"]) == (None, 5, 5)
    assert goals.all(limit=5).json["nextCursor"] is None
    wrong = goals.all(cursor="nothing")
    assert (wrong.status_code, places(wrong)) == (400, ["query:cursor"])


def test_FEAT060_TC8_a_goal_of_the_old_app_with_the_amount_0_is_completed(goals):
    goals.put("Old", "2026-09-15", "2027-02-03", 0, made_on="2026-12-30")
    assert said(goals.all().json["items"][0]) == ("Old", (0, 0), (6, 6, None), "achieved", "achieved")


def test_FEAT060_TC7_no_month_before_the_first_start_is_missed(goals):
    row = goals.put("Old", "2026-01-15", "2027-12-31", 100, made_on="2026-12-30")
    assert goals.all().json["items"][0]["missedMonthsCount"] == 0
    goals.engine.phone.now = dt.datetime(2026, 12, 31, 18, 29, tzinfo=dt.UTC)  # 23:59 in India
    assert goals.all().json["items"][0]["missedMonthsCount"] == 0
    goals.engine.phone.now += dt.timedelta(minutes=1)
    assert goals.all().json["items"][0]["missedMonthsCount"] == 1
    assert [one["state"] for one in goals.one(row).json["months"]][10:14] == ["notCounted", "missed", "open", "later"]


def test_FEAT060_TC19_a_new_goal_stands_in_the_list_without_outer_blanks(goals):
    answer = goals.create(CAR | {"name": "  Car\n"})
    assert (answer.status_code, said(answer.json)) == (201, ("Car", (0, 1_100_000), (22, 0, 0), "active", "onTrack"))
    assert answer.headers["Location"] == f"/goals/{answer.json['id']}"
    assert answer.headers["ETag"] == '"1"'
    assert answer.json["updatedAt"] == "2026-12-30T06:30:00Z"
    assert goals.all().json["items"] == [answer.json]
    assert goals.one(answer.json["id"]).json["goal"] == answer.json


@pytest.mark.parametrize("sign", map(chr, [*range(32), *range(127, 160)]))
def test_FEAT060_TC52_a_control_sign_in_the_name_counts_as_a_blank(goals, sign):
    answer = goals.create(CAR | {"name": f"{sign}New{sign}car{sign}"})
    assert (answer.status_code, answer.json["name"]) == (201, "New car")


@pytest.mark.parametrize("name", ["2027", "é", "घर", "x" * 120, "Trip 👨\u200d👩\u200d👧"])
def test_FEAT060_TC17_a_name_needs_a_letter_or_a_number(goals, name):
    assert goals.create(CAR | {"name": name}).json["name"] == name


@pytest.mark.parametrize("name", ['Amma\'s "வீடு" 2030', "New car!"])
def test_FEAT060_TC45_a_name_comes_back_as_typed(goals, name):
    goals.create(CAR | {"name": name})
    assert [one["name"] for one in goals.all().json["items"]] == [name]


@pytest.mark.parametrize(
    ("change", "status", "where"),
    [
        ({"name": "---"}, 422, ["/name"]),
        ({"name": "  \n"}, 422, ["/name"]),
        ({"name": "\x00"}, 422, ["/name"]),
        ({"name": "x" * 121}, 400, ["/name"]),
        ({"endDate": "2026-12-31"}, 422, ["/endDate"]),
        ({"endDate": "2027-01-31"}, 422, ["/endDate"]),
        ({"startDate": "1999-12-31"}, 422, ["/startDate"]),
        ({"endDate": "2061-01-01"}, 422, ["/endDate"]),
        ({"startDate": "2027-02-30"}, 400, ["/startDate"]),
        ({"startDate": "0000-01-01", "endDate": "2027-13-01"}, 400, ["/endDate", "/startDate"]),
        ({"endDate": "2027-1-1"}, 400, ["/endDate"]),
        ({"monthlyAmount": money(0)}, 422, ["/monthlyAmount"]),
        ({"monthlyAmount": money(-1)}, 400, ["/monthlyAmount/amountMinor"]),
        ({"monthlyAmount": {"amountMinor": 0.5, "currency": "INR"}}, 400, ["/monthlyAmount/amountMinor"]),
        ({"monthlyAmount": {"amountMinor": 9_007_199_254_740_991, "currency": "INR"}}, 422, ["/monthlyAmount"]),
        ({"name": "-", "monthlyAmount": money(0)}, 422, ["/monthlyAmount", "/name"]),
        ({"note": "x"}, 400, ["/"]),
    ],
)
def test_FEAT060_TC18_a_wrong_value_is_named_and_nothing_is_stored(goals, change, status, where):
    answer = goals.create(CAR | change)
    assert (answer.status_code, sorted(places(answer))) == (status, where)
    assert goals.stored("goal") == {"goal": []}


def test_FEAT060_TC15_one_month_more_and_one_paisa_are_enough(goals):
    body = CAR | {"endDate": "2027-02-01", "monthlyAmount": {"amountMinor": 1, "currency": "INR"}}
    answer = goals.create(body)
    assert (answer.status_code, answer.json["totalMonths"], answer.json["targetAmount"]["amountMinor"]) == (201, 2, 2)


@pytest.mark.parametrize("start", ["2026-01-01", "2026-01-31"])
def test_FEAT060_TC18_the_same_name_with_the_same_months_is_refused(goals, start):
    goals.put(*GOALS["emergency"])
    before = goals.stored()
    answer = goals.create(wanted(" emergency FUND ", start, "2026-06-01", 1))
    assert (answer.status_code, answer.json["code"], places(answer)) == (409, "conflict", ["/name"])
    assert "mergency" not in answer.get_data(as_text=True)
    assert goals.stored() == before


def test_FEAT060_TC16_the_same_name_with_other_months_is_allowed(goals):
    goals.put(*GOALS["emergency"])
    assert goals.create(wanted("Emergency Fund", "2026-01-01", "2026-07-31", 1)).status_code == 201


def test_FEAT060_TC16_an_archived_goal_counts_too(goals):
    goals.put(*GOALS["emergency"], status="archived")
    assert goals.create(wanted("Emergency Fund", "2026-01-01", "2026-06-30", 1)).status_code == 409


def test_FEAT060_TC20_two_taps_store_one_goal(goals):
    first, again = goals.create(CAR, key=tap(1)), goals.create(CAR, key=tap(1))
    assert (first.status_code, again.status_code, again.data) == (201, 201, first.data)
    assert again.headers["ETag"] == first.headers["ETag"]
    assert len(goals.stored("goal")["goal"]) == 1


def test_FEAT060_TC41_the_same_key_with_another_name_is_refused(goals):
    first = goals.create(CAR, key=tap(1)).json
    assert goals.create(CAR | {"name": "Bike"}, key=tap(1)).status_code == 422
    assert goals.all().json["items"] == [first]


def test_FEAT060_TC44_two_new_goals_of_one_name_at_the_same_moment(goals):
    twins = [lambda name=name: goals.create(CAR | {"name": name}) for name in ("Car", "CAR", "car ")]
    assert at_once(*twins) == [201, 409, 409]
    assert len(goals.stored("goal")["goal"]) == 1


def test_FEAT060_TC39_a_stop_between_two_statements_leaves_nothing(goals, monkeypatch):
    before = goals.stored()

    def stop(*_):
        raise sqlite3.OperationalError("database or disk is full")

    for module, name in ((repository, "add"), (repository, "goal"), (answers, "keep")):
        with monkeypatch.context() as patch:
            patch.setattr(module, name, stop)
            answer = goals.create(CAR, key=tap(2))
            assert (answer.status_code, answer.json["code"]) == (500, "internalError")
        assert goals.stored() == before
    assert goals.create(CAR, key=tap(2)).status_code == 201


def test_FEAT060_TC21_a_change_updates_the_same_goal(goals):
    rows = goals.examples()
    before = goals.one(rows["child"])
    answer = goals.change(rows["child"], {"name": " School "}, before.headers["ETag"])
    assert answer.status_code == 200
    assert answer.json | {"name": "x", "updatedAt": "x"} == before.json["goal"] | {"name": "x", "updatedAt": "x"}
    assert (answer.json["name"], answer.json["updatedAt"]) == ("School", "2026-12-30T06:30:00Z")
    assert answer.headers["ETag"] == goals.one(rows["child"]).headers["ETag"] != before.headers["ETag"]
    more = goals.change(rows["child"], wanted("School", "2026-08-01", "2026-09-30", 50_000))
    assert said(more.json) == ("School", (102_880, 100_000), (2, 1, None), "achieved", "achieved")


@pytest.mark.parametrize(
    ("change", "status", "where"),
    [
        ({"name": "..."}, 422, ["/name"]),
        ({"startDate": "2028-10-01"}, 422, ["/endDate"]),
        ({"endDate": "2026-07-31"}, 422, ["/endDate"]),
        ({"monthlyAmount": money(0)}, 422, ["/monthlyAmount"]),
        ({"endDate": "2028-02-30"}, 400, ["/endDate"]),
        ({"savedAmount": money(1)}, 400, ["/"]),
        ({}, 400, ["/"]),
    ],
)
def test_FEAT060_TC18_a_wrong_change_is_named_and_nothing_changes(goals, change, status, where):
    row = goals.put(*GOALS["child"])
    before = goals.stored()
    answer = goals.change(row, change)
    assert (answer.status_code, places(answer)) == (status, where)
    assert goals.stored() == before


def test_FEAT060_TC18_a_change_to_the_name_of_another_goal_is_refused(goals):
    goals.put(*GOALS["emergency"])
    row = goals.put("Other", "2026-01-01", "2026-06-30", 1)
    before = goals.stored()
    answer = goals.change(row, {"name": "emergency fund"})
    assert (answer.status_code, places(answer)) == (409, ["/name"])
    assert goals.stored() == before


def test_FEAT060_TC16_two_old_goals_that_differ_in_capital_letters_can_be_changed(goals):
    goals.put("Car", "2026-01-15", "2027-12-31", 1)
    row = goals.put("CAR", "2026-01-15", "2027-12-31", 1)
    assert goals.all().json["total"] == 2
    assert goals.change(row, {"monthlyAmount": money(5)}).status_code == 200
    same = goals.change(row, {"name": "Car"})  # the rule of the database: not one name, twice the same
    assert (same.status_code, places(same)) == (409, ["/name"])


def test_FEAT060_TC8_a_change_of_an_old_goal_asks_for_an_amount_above_0(goals):
    row = goals.put("Old", "2026-09-15", "2027-02-03", 0)
    assert places(goals.change(row, {"name": "New"})) == ["/monthlyAmount"]
    answer = goals.change(row, {"name": "New", "monthlyAmount": money(1)})
    assert (answer.status_code, answer.json["startDate"], answer.json["endDate"]) == (200, "2026-09-15", "2027-02-03")


def test_FEAT060_TC22_a_change_on_an_older_state_is_refused(goals):
    row = goals.put(*GOALS["child"])
    old = goals.one(row).headers["ETag"]
    assert goals.change(row, {"name": "Newer"}, old).status_code == 200
    answer = goals.change(row, {"name": "Older"}, old)
    assert (answer.status_code, answer.json["code"]) == (412, "conflict")
    assert goals.one(row).json["goal"]["name"] == "Newer"


def test_FEAT060_TC22_two_changes_at_the_same_moment(goals):
    row = goals.put(*GOALS["child"])
    old = goals.one(row).headers["ETag"]
    changes = [lambda name=name: goals.change(row, {"name": name}, old) for name in ("One", "Two", "Three")]
    assert at_once(*changes) == [200, 412, 412]


def test_FEAT060_TC35_without_the_key_of_the_engine_nothing_is_told(goals):
    row = goals.examples()["child"]
    before, client = goals.stored(), goals.engine.app.test_client()
    for headers in ({}, {"X-DKBT-Nonce": "x" * 43}):
        for method, path in (
            ("GET", "/goals"),
            ("POST", "/goals"),
            ("GET", f"/goals/{row}"),
            ("PATCH", f"/goals/{row}"),
        ):
            answer = client.open(path, method=method, json=CAR if method != "GET" else None, headers=headers)
            assert answer.status_code == 401
            assert "Education" not in answer.get_data(as_text=True)
    unknown = [goals.one("nothing"), goals.change("nothing", {"name": "x"})]
    assert [one.status_code for one in unknown] == [404, 404]
    assert all("nothing" not in one.get_data(as_text=True) for one in unknown)
    assert goals.stored() == before


def test_FEAT060_TC35_the_log_holds_no_name_and_no_amount(goals):
    goals.create(CAR | {"name": "Secret plan"})
    goals.create(CAR | {"name": "Secret plan"})
    goals.all()
    log = goals.engine.log_text()
    assert "createGoal" in log
    assert all(word not in log for word in ("Secret", "5000000", "110000000"))


def test_FEAT060_TC40_making_and_changing_a_goal_never_changes_a_bond(goals):
    rows = goals.examples()
    tables = ("holding", "monthly_payment", "bond_position")
    before = goals.stored(*tables)
    goals.create(CAR)
    goals.change(rows["child"], wanted("Child", "2026-07-01", "2026-08-31", 1))
    assert goals.all().json["counts"]["achieved"] == 2
    assert goals.stored(*tables) == before


def test_FEAT060_TC38_100_goals_with_1000_bonds_within_a_second(goals, measured):
    rows = [goals.put(f"Goal {n}", "2024-01-01", "2029-12-31", 1_000) for n in range(100)]
    fill(goals, rows, 1_000)
    took = []
    for _ in range(100):
        start = time.perf_counter()
        answer = goals.all(limit=1_000)
        took.append(time.perf_counter() - start)
    assert sum(one["savedAmount"]["amountMinor"] for one in answer.json["items"]) == 1_000 * (100_000 + 24 * 900)
    took.sort()
    measured(f"getGoals, 100 goals, 1,000 bonds, 24,000 payments: {took[94] * 1000:.0f} ms for 95 of 100")
    assert took[94] < 1


def test_FEAT060_TC25_a_goal_that_is_just_completed_gets_no_bond(goals):
    """The door of linkGoal and of the Move: the same rule as the list."""
    rows = goals.examples()
    with goals.engine.phone.database.read() as conn:
        assert open_goal(conn, rows["child"], NOON.date()).row == rows["child"]
        with pytest.raises(RuleViolated):
            open_goal(conn, rows["emergency"], NOON.date())
