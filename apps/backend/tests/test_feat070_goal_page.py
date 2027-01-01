"""The page of a goal, Archive and its Undo, in the running engine (FEAT-070, slice 5 of Portfolio and Goals)."""

import sqlite3
import time

import pytest
from backend.src.features.goals import repository
from backend.src.shared.db import answers
from goals_help import GOALS, Goals, at_once, fill
from watchlist_help import money, tap

BONDS = ("holding", "monthly_payment", "bond_position")


@pytest.fixture
def goals(engine):
    return Goals(engine)


def rupees(one, *names):
    return tuple(one[name]["amountMinor"] // 100 for name in names)


def row_of(detail, month):
    [one] = [one for one in detail["months"] if one["month"] == month]
    return (*rupees(one, "target", "invested", "returns", "runningTotal"), one["state"])


def test_FEAT070_TC3_the_child_education_fund_month_by_month(goals):
    rows = goals.examples()
    detail = goals.one(rows["child"]).json
    assert [one["month"] for one in detail["months"]][::27] == ["2026-07", "2028-10"]
    assert row_of(detail, "2026-07") == (25_000, 0, 0, 0, "missed")
    assert row_of(detail, "2026-08") == (25_000, 100_000, 720, 100_720, "met")
    assert row_of(detail, "2026-11") == (25_000, 0, 720, 102_880, "missed")
    assert row_of(detail, "2026-12") == (25_000, 0, 0, 102_880, "open")
    assert row_of(detail, "2027-01") == (25_000, 0, 0, 102_880, "later")
    totals = detail["totals"]
    assert (totals["months"], totals["completed"]) == (28, 1)
    assert rupees(totals, "target", "invested", "returns") == (700_000, 100_000, 2_880)
    assert detail["missedMonthsCount"] == detail["goal"]["missedMonthsCount"] == 4
    assert rupees(detail["before"], "invested", "returns", "runningTotal") == (0, 0, 0)
    assert rupees(detail["after"], "invested", "returns", "runningTotal") == (0, 0, 102_880)
    assert detail["linkedBonds"] == [
        {
            "bondId": detail["linkedBonds"][0]["bondId"],
            "name": "Example Housing Finance Ltd",
            "isin": "INE000S07086",
            "couponPercent": 9.6,
            "totalInterestReceived": money(2_880),
        }
    ]


def test_FEAT070_TC3_the_emergency_fund_is_completed_and_has_900_after_its_end(goals):
    rows = goals.examples()
    detail = goals.one(rows["emergency"]).json
    assert (detail["goal"]["status"], detail["goal"]["health"]) == ("achieved", "achieved")
    assert (detail["missedMonthsCount"], detail["goal"]["missedMonthsCount"]) == (None, None)
    assert rupees(detail["after"], "invested", "returns", "runningTotal") == (0, 900, 31_980)
    assert rupees(detail["totals"], "target", "invested", "returns") == (30_000, 30_000, 1_980)
    assert rupees(detail["linkedBonds"][0], "totalInterestReceived") == (1_980,)  # without the principal that came back


def test_FEAT070_TC3_the_family_vacation(goals):
    detail = goals.one(goals.examples()["family"]).json
    assert [one["state"] for one in detail["months"]] == ["met", "open"] + ["later"] * 12
    assert rupees(detail["goal"], "savedAmount", "targetAmount") == (10_135, 140_000)


def test_FEAT070_TC9_money_before_the_goal_stands_in_its_own_row(goals):
    row = goals.put("Late", "2026-11-01", "2027-03-31", 100)
    goals.bond(row, 1, (1, 50_000), "2026-09-05", company="Example One Limited")
    goals.bond(row, 2, (1, 7_000), "2026-11-05")
    detail = goals.one(row).json
    assert rupees(detail["before"], "invested", "returns", "runningTotal") == (500, 0, 500)
    assert row_of(detail, "2026-11") == (100, 70, 0, 570, "missed")
    assert rupees(detail["totals"], "invested", "returns") == (570, 0)
    assert [(one["name"], one["couponPercent"]) for one in detail["linkedBonds"]] == [
        ("Example One Limited", None),
        ("INE000207011", None),  # a company without a name is told by its ISIN
    ]


def test_FEAT070_TC3_an_old_maturity_without_principal_counts_the_invested_amount_as_principal(goals):
    row = goals.put("Old", "2026-01-01", "2026-12-31", 100_000)
    bond = goals.bond(row, 1, (1, 100_000), "2026-02-05", company="Example Old Limited")
    with goals.engine.phone.database.write() as conn:
        conn.execute(
            "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor,"
            " tds_minor, received_minor, credit_on, remarks_chip, recorded_at)"
            " VALUES (?, ?, '2026-11', 1, 'maturityRedemption', 0, 0, 109000, '2026-11-05', 'other', 1)",
            ("M" * 26, bond),
        )
    detail = goals.one(row).json
    assert rupees(detail["linkedBonds"][0], "totalInterestReceived") == (90,)
    assert rupees(detail["goal"], "savedAmount") == (1_090,)


def test_FEAT070_TC15_a_goal_without_a_bond(goals):
    detail = goals.one(goals.put(*GOALS["family"])).json
    assert (detail["linkedBonds"], detail["missedMonthsCount"]) == ([], 1)


def test_FEAT070_TC16_archive_and_undo(goals):
    row = goals.examples()["child"]
    before = goals.one(row).json
    archived = goals.archive(row)
    assert archived.status_code == 200
    assert [archived.json[name] for name in ("status", "health", "missedMonthsCount")] == ["archived", None, None]
    assert goals.all().json["counts"] == {"all": 3, "active": 1, "achieved": 1, "archived": 1}
    assert goals.all().json["items"][-1] == archived.json
    assert goals.one(row).json["missedMonthsCount"] is None
    restored = goals.restore(row).json
    assert restored == before["goal"] | {"updatedAt": restored["updatedAt"]}
    assert goals.one(row).json == before | {"goal": restored}


def test_FEAT070_TC16_undo_makes_a_completed_goal_completed_again(goals):
    row = goals.examples()["emergency"]
    assert goals.archive(row).json["status"] == "archived"
    back = goals.restore(row).json
    assert (back["status"], back["health"]) == ("achieved", "achieved")


def test_FEAT070_TC16_what_is_already_so_is_answered_as_it_is(goals):
    row = goals.put(*GOALS["family"])
    before = goals.stored("goal")
    assert goals.restore(row).json["status"] == "active"
    assert goals.stored("goal") == before
    goals.archive(row)
    before = goals.stored("goal")
    assert goals.archive(row).json["status"] == "archived"
    assert goals.stored("goal") == before


def test_FEAT070_TC16_an_archived_goal_can_be_changed_and_stays_archived(goals):
    row = goals.put(*GOALS["family"], status="archived")
    assert goals.change(row, {"name": "Trip"}).json["status"] == "archived"


def test_FEAT070_TC16_undo_after_a_change_keeps_the_newer_values(goals):
    row = goals.put(*GOALS["family"])
    goals.archive(row)
    goals.change(row, {"name": "Trip"})
    back = goals.restore(row).json
    assert (back["name"], back["status"]) == ("Trip", "active")


def test_FEAT070_TC27_an_older_change_after_an_archive_is_refused(goals):
    row = goals.put(*GOALS["family"])
    seen = goals.one(row).headers["ETag"]
    goals.archive(row)
    assert goals.change(row, {"name": "Trip"}, seen).status_code == 412


def test_FEAT070_TC23_without_the_key_or_for_an_unknown_goal_nothing_changes(goals):
    row = goals.put(*GOALS["family"])
    before, client = goals.stored(), goals.engine.app.test_client()
    for headers in ({}, {"X-DKBT-Nonce": "x" * 43}):
        for path in ("archive", "restore"):
            assert client.post(f"/goals/{row}/{path}", headers=headers).status_code == 401
    unknown = (goals.archive("nothing"), goals.restore("nothing"), goals.one("nothing"))
    assert [one.status_code for one in unknown] == [404] * 3
    assert all("nothing" not in one.get_data(as_text=True) for one in unknown)
    assert goals.stored() == before


def test_FEAT070_TC27_one_tap_archives_once_and_its_key_is_for_this_goal_alone(goals):
    row, other = goals.put(*GOALS["family"]), goals.put(*GOALS["child"])
    first = goals.archive(row, key=tap(1))
    goals.restore(row)
    assert goals.archive(row, key=tap(1)).data == first.data
    assert goals.one(row).json["goal"]["status"] == "active"  # the late repeat changes nothing
    # asked without assert_answer: the contract names no 422 for a write without a body
    same_key = goals.engine.nonce | {"Idempotency-Key": tap(1)}
    assert goals.engine.app.test_client().post(f"/goals/{other}/archive", headers=same_key).status_code == 422
    assert goals.one(other).json["goal"]["status"] == "active"


def test_FEAT070_TC27_two_archives_at_the_same_moment(goals):
    row = goals.put(*GOALS["family"])
    assert at_once(*[lambda: goals.archive(row)] * 3) == [200] * 3
    assert goals.engine.rows("SELECT goal_status, row_version FROM goal") == [("archived", 2)]


@pytest.mark.parametrize(("module", "name"), [(repository, "set_status"), (answers, "keep")])
def test_FEAT070_TC27_a_stop_during_the_write_leaves_the_goal_open(goals, monkeypatch, module, name):
    row = goals.put(*GOALS["family"])
    before = goals.stored()

    def stop(*_):
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as patch:
        patch.setattr(module, name, stop)
        assert goals.archive(row, key=tap(3)).status_code == 500
    assert goals.stored() == before
    assert goals.archive(row, key=tap(3)).json["status"] == "archived"


def test_FEAT070_TC28_archive_and_undo_never_change_a_bond(goals):
    row = goals.examples()["child"]
    before = goals.stored(*BONDS)
    goals.archive(row)
    assert goals.stored(*BONDS) == before
    goals.restore(row)
    assert goals.stored(*BONDS) == before


def test_FEAT070_TC26_732_months_with_1000_bonds_within_a_second(goals, measured):
    row = goals.put("Long", "2000-01-01", "2060-12-31", 1)
    fill(goals, [row], 1_000)
    took = []
    for _ in range(100):
        start = time.perf_counter()
        answer = goals.engine.app.test_client().get(f"/goals/{row}", headers=goals.engine.nonce)
        took.append(time.perf_counter() - start)
    detail = goals.one(row).json  # this one is compared with the contract, which takes its own time
    assert answer.json == detail
    assert (len(detail["months"]), len(detail["linkedBonds"])) == (732, 500)  # the contract shows at most 500 bonds
    assert rupees(detail["goal"], "savedAmount") == (1_000 * (1_000 + 24 * 9),)  # and every bond counts
    took.sort()
    measured(f"getGoalDetail, 732 months, 1,000 bonds, 24,000 payments: {took[94] * 1000:.0f} ms for 95 of 100")
    assert took[94] < 1
