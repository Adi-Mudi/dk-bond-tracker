"""The statements of the Portfolio and of the Goals: what they store, what they read, what the database refuses."""

import datetime as dt
import sqlite3
from contextlib import closing

import pytest
from backend.src.features.goals import old_app as old_goals
from backend.src.features.goals import repository as goals
from backend.src.features.portfolio import old_app as old_holdings
from backend.src.features.portfolio import repository as portfolio
from backend.src.shared.db import Database
from test_feat237_store_upgrade import CHANGELOG, NOW, add, add_bond, uid

INTEREST = {
    "payment_type": "interestAfterTds",
    "principal_minor": 0,
    "tds_minor": 8_000,
    "received_minor": 72_000,
    "credit_on": "2026-09-15",
    "remarks_chip": "onTime",
    "recorded_at": NOW,
}
EXIT = {
    "payment_type": "earlyExit",
    "exit_on": "2026-12-20",
    "liquidation_proceeds_minor": 99_000,
    "exit_reason_chip": "secondaryMarketSale",
    "exit_remark": "sold",
    "recorded_at": NOW,
}
GOAL = {
    "goal_name": "Example Goal",
    "monthly_amount_minor": 500_000,
    "start_on": "2026-07-01",
    "end_on": "2028-10-31",
    "note": None,
    "goal_status": "active",
}


@pytest.fixture
def conn(tmp_path):
    """Three watched bonds of three companies; the second has an own interest day and an own rate."""
    database = Database(tmp_path / "bonds.db", CHANGELOG)
    database.prepare()
    with closing(database.connect()) as conn:
        add(conn, "app_settings", id="0" * 26, install_key="1" * 26)
        for n in range(3):
            add_bond(conn, n)
            own = '{"credit_day": 20, "coupon_percent": 100000}' if n == 1 else None
            add(
                conn,
                "bond_position",
                id=uid("P", n),
                bond_instrument_id=uid("B", n),
                broker_name="Groww",
                saved_at=NOW,
                own_values=own,
            )
            add(conn, "watchlist_entry", bond_position_id=uid("P", n))
        yield conn


def hold(conn, n, day="2026-08-01", **more):
    row = {"bond_position_id": uid("P", n), "purchase_on": day, "quantity": 2, "invested_minor": 200_000}
    portfolio.add_holding(conn, row | more)


def pay(conn, n, month, cycle=1, **values):
    row = {"id": uid("M", n * 100 + cycle), "holding_id": uid("P", n), "payout_month": month, "cycle_number": cycle}
    portfolio.add_payment(conn, {**row, **values})


def link(conn, n, goal):
    conn.execute("UPDATE bond_position SET goal_id = ? WHERE id = ?", (goal, uid("P", n)))


def test_FEAT088_TC69_a_holding_comes_back_with_the_facts_that_count(conn):
    hold(conn, 1, credit_day=5, broker_ref="DP-1")
    one = portfolio.holding_of(conn, uid("P", 1))
    assert (one.row, one.bond, one.isin, one.goal) == (uid("P", 1), uid("B", 1), "INEX00101011", None)
    assert (one.purchase_on, one.quantity, one.invested) == (dt.date(2026, 8, 1), 2, 200_000)
    assert (one.credit_day, one.broker, one.broker_ref) == (5, "Groww", "DP-1")
    assert (one.company, one.company_name) == (uid("C", 1), "Company 1 Limited")
    assert (one.facts["credit_day"], one.facts["coupon_percent"]) == (20, 100_000)  # the own values come first
    assert (one.facts["maturity_on"], one.facts["face_value_minor"]) == ("2032-01-19", None)


def test_FEAT088_TC70_a_watched_or_unknown_bond_is_no_holding(conn):
    assert portfolio.holding_of(conn, uid("P", 0)) is None
    assert portfolio.holding_of(conn, "nothing") is None
    assert portfolio.holdings(conn) == []


def test_FEAT088_TC71_the_holdings_come_in_the_order_of_their_purchase(conn):
    for n, day in enumerate(("2026-08-03", "2026-08-01", "2026-08-02")):
        hold(conn, n, day)
    assert [one.row for one in portfolio.holdings(conn)] == [uid("P", n) for n in (1, 2, 0)]


def test_FEAT088_TC72_what_is_left_out_is_stored_empty(conn):
    hold(conn, 0)
    one = portfolio.holding_of(conn, uid("P", 0))
    assert (one.credit_day, one.broker_ref) == (None, None)


def test_FEAT088_TC73_saved_payments_come_for_many_bonds_in_one_read(conn):
    for n in range(3):
        hold(conn, n)
    pay(conn, 0, "2026-10", 2, **INTEREST)
    pay(conn, 0, "2026-09", 1, **INTEREST)
    pay(conn, 1, "2026-12", 1, **EXIT)
    pay(conn, 2, "2026-09", 1, payment_type="interestAfterTds")  # planned and not saved
    asked = []
    conn.set_trace_callback(asked.append)
    found = portfolio.payments_of(conn, [uid("P", n) for n in range(3)])
    assert len(asked) == 1
    assert {row: [one.month for one in rows] for row, rows in found.items()} == {
        uid("P", 0): ["2026-09", "2026-10"],
        uid("P", 1): ["2026-12"],
        uid("P", 2): [],
    }
    first, sold = found[uid("P", 0)][0], found[uid("P", 1)][0]
    assert (first.row, first.cycle, first.kind) == (uid("M", 1), 1, "interestAfterTds")
    assert (first.received, first.tds, first.principal, first.credit_on) == (72_000, 8_000, 0, dt.date(2026, 9, 15))
    assert (first.remarks_chip, first.note, first.recorded_at) == ("onTime", None, NOW)
    assert (sold.received, sold.exit_on, sold.proceeds) == (None, dt.date(2026, 12, 20), 99_000)
    assert (sold.exit_reason, sold.exit_remark) == ("secondaryMarketSale", "sold")


def test_FEAT098_TC49_the_database_says_no_to_a_second_payment_of_a_month_and_after_the_end(conn):
    hold(conn, 0)
    pay(conn, 0, "2026-10", 2, **INTEREST)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        pay(conn, 0, "2026-10", 3, **INTEREST)
    pay(conn, 0, "2026-12", 4, **EXIT)
    with pytest.raises(sqlite3.IntegrityError, match="B17"):
        pay(conn, 0, "2027-01", 5, **INTEREST)
    pay(conn, 0, "2026-11", 3, **INTEREST)  # still missing from a month before


def test_FEAT098_TC50_a_wrong_name_of_a_value_is_refused_and_not_lost(conn):
    with pytest.raises(ValueError, match="brokerRef"):
        hold(conn, 0, brokerRef="DP-1")
    hold(conn, 0)
    with pytest.raises(ValueError, match="recieved_minor"):
        pay(conn, 0, "2026-10", 1, **INTEREST, recieved_minor=1)


def test_FEAT060_TC50_a_goal_is_stored_read_and_changed_once(conn):
    goals.add(conn, {"id": uid("G", 1), **GOAL}, NOW)
    goals.add(conn, {"id": uid("G", 2), **GOAL, "goal_name": "Second", "start_on": "2026-01-01"}, NOW)
    assert [one.name for one in goals.goals(conn)] == ["Second", "Example Goal"]
    one = goals.goal(conn, uid("G", 1))
    assert (one.row, one.monthly, one.note, one.status) == (uid("G", 1), 500_000, None, "active")
    assert (one.start_on, one.end_on) == (dt.date(2026, 7, 1), dt.date(2028, 10, 31))
    assert (one.created_at, one.updated_at) == (NOW, NOW)
    assert goals.goal(conn, "nothing") is None
    new = {**GOAL, "goal_name": "New name", "note": "a note"}
    assert goals.change(conn, one, new, NOW + 1)
    after = goals.goal(conn, uid("G", 1))
    assert (after.name, after.note, after.updated_at, after.version) == ("New name", "a note", NOW + 1, one.version + 1)
    assert not goals.change(conn, one, GOAL, NOW + 2)  # somebody changed it since it was read
    assert goals.goal(conn, uid("G", 1)) == after


def test_FEAT070_TC36_a_goal_is_archived_and_comes_back(conn):
    goals.add(conn, {"id": uid("G", 1), **GOAL}, NOW)
    for status in ("archived", "active"):
        one = goals.goal(conn, uid("G", 1))
        assert goals.set_status(conn, one, status, NOW)
        assert goals.goal(conn, uid("G", 1)).status == status
        assert not goals.set_status(conn, one, "achieved", NOW)


def test_FEAT060_TC51_the_money_of_the_goals_comes_from_their_held_bonds(conn):
    for n in (1, 2, 3):
        goals.add(conn, {"id": uid("G", n), **GOAL, "goal_name": f"Goal {n}"}, NOW)
    for n in range(3):
        link(conn, n, uid("G", 1 if n < 2 else 2))
    hold(conn, 0)
    hold(conn, 2, "2026-08-05")  # the bond 1 of the first goal is only watched
    pay(conn, 0, "2026-09", 1, **INTEREST)
    pay(conn, 0, "2026-12", 2, **EXIT)
    pay(conn, 2, "2026-09", 1, payment_type="interestAfterTds")
    money = goals.money_of_goals(conn, [uid("G", n) for n in (1, 2, 3)])
    first, second, third = (money[uid("G", n)] for n in (1, 2, 3))
    assert [(one.holding, one.isin, one.company_name, one.invested) for one in first.bought] == [
        (uid("P", 0), "INEX00001011", "Company 0 Limited", 200_000)
    ]
    assert (first.bought[0].purchase_on, first.bought[0].coupon_percent) == (dt.date(2026, 8, 1), 95_000)
    assert [(one.holding, one.month, one.kind) for one in first.paid] == [
        (uid("P", 0), "2026-09", "interestAfterTds"),
        (uid("P", 0), "2026-12", "earlyExit"),
    ]
    assert [(one.received, one.tds, one.principal, one.proceeds) for one in first.paid] == [
        (72_000, 8_000, 0, None),
        (None, None, None, 99_000),
    ]
    assert (first.paid[0].credit_on, first.paid[1].exit_on) == (dt.date(2026, 9, 15), dt.date(2026, 12, 20))
    assert ([one.holding for one in second.bought], second.paid) == ([uid("P", 2)], [])
    assert (third.bought, third.paid) == ([], [])


def test_FEAT088_TC74_the_doors_of_the_first_start_give_each_row_its_number(conn):
    old = {**GOAL, "goal_status": "archived"}
    goal = old_goals.add_goal(conn, old, NOW)
    assert (len(goal), goals.goal(conn, goal).status) == (26, "archived")
    old_holdings.add_holding(
        conn, {"bond_position_id": uid("P", 0), "purchase_on": "2026-08-01", "quantity": 1, "invested_minor": 1}
    )
    saved = {**INTEREST, "credit_on": None, "remarks_chip": "other"}
    rows = [{**saved, "payout_month": f"2026-{month:02d}", "cycle_number": month - 8} for month in (9, 10)]
    old_holdings.add_payments(conn, uid("P", 0), rows, NOW)
    found = portfolio.payments_of(conn, [uid("P", 0)])[uid("P", 0)]
    assert [(one.month, one.cycle, one.credit_on) for one in found] == [("2026-09", 1, None), ("2026-10", 2, None)]
    assert len({one.row for one in found}) == 2


def test_FEAT098_TC51_a_first_payout_of_the_seller_is_told_to_every_reader(conn):
    goals.add(conn, {"id": uid("G", 1), **GOAL}, NOW)
    link(conn, 0, uid("G", 1))
    hold(conn, 0)
    nothing = {"received_minor": 0, "tds_minor": 0, "principal_minor": 0}
    pay(conn, 0, "2026-09", 1, **INTEREST | nothing, is_not_for_me=1)
    pay(conn, 0, "2026-10", 2, **INTEREST)
    found = portfolio.payments_of(conn, [uid("P", 0)])[uid("P", 0)]
    assert [(one.month, one.received, one.not_for_me) for one in found] == [
        ("2026-09", 0, True),
        ("2026-10", 72_000, False),
    ]
    paid = goals.money_of_goals(conn, [uid("G", 1)])[uid("G", 1)].paid
    assert [(one.month, one.not_for_me) for one in paid] == [("2026-09", True), ("2026-10", False)]


@pytest.mark.parametrize("read", [portfolio.PAYMENTS, goals.PAID])
def test_FEAT088_TC73_the_reads_of_payments_use_the_key_of_the_holding(conn, read):
    """Nobody reads unpaid rows, so ix_monthly_payment_open serves no statement (design/db/physical/P3_indexes.json, 8)."""
    plan = " | ".join(row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + read, ["[]"]))
    assert "uq_monthly_payment_1 (holding_id=?)" in plan
    assert "ix_monthly_payment_open" not in plan
