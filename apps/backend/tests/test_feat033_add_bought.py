"""The part of the Move that the Portfolio owns: the purchase, the holding and the old payouts (FEAT-033, slice 6).

The numbers are those of docs/specs/FEAT-033.json. moveBond itself (the entry, the goal, the company, the answer) is
built in the Watchlist and gets its own tests with the same numbers."""

from contextlib import closing

import pytest
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from backend.src.features.watchlist import repository as watchlist
from backend.src.shared.errors import AppError, CompanyLimitExceeded, Conflict, NotFound, RuleViolated, ValidationFailed
from portfolio_engine import detail, portfolio, rupees

TABLES = ("holding", "monthly_payment", "change_log", "watchlist_entry", "bond_position", "bond_instrument")
DUE = [f"2026-{month:02}" for month in range(1, 13)]


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as running:
        yield running


def money(amount):
    return {"amountMinor": round(amount * 100), "currency": "INR"}


def got(month, amount, kind="interestAfterTds", tds_on=True):
    return {"month": month, "amount": money(amount), "paymentType": kind, "tdsApplied": tds_on}


def form(quantity=100, amount=100_000, day="2026-01-10", **more):
    return {"target": "holding", "quantity": quantity, "amount": money(amount), "executionDate": day, **more}


def trap(*_):
    raise AssertionError("the Move asks no website")


def move(engine, name, **more):
    """What moveBond does in its transaction, without the parts of the Watchlist."""
    database = engine.phone.database
    service = PortfolioService(database, trap, Market(database), watchlist.log)
    with database.write() as conn:
        bought = service.purchase_of(conn, engine.bond[name], form(**more))
        service.add_bought(conn, bought, engine.now_ms())


def forget_the_coupon(engine, name):
    with closing(engine.phone.database.connect()) as conn:
        conn.execute(
            "UPDATE bond_instrument SET coupon_percent = NULL"
            " WHERE id = (SELECT bond_instrument_id FROM bond_position WHERE id = ?)",
            (engine.bond[name],),
        )


def old_payouts(engine, name, day):
    asked = {"purchaseDate": day, "quantity": "100"}
    path = f"/bonds/{engine.bond[name]}/planned-payouts"
    return [one["month"] for one in engine.ask("getPlannedPayouts", "GET", path, query=asked).json["payouts"]]


def refused(engine, name, error, *fields, **more):
    before = engine.phone.content(*TABLES)
    with pytest.raises(AppError) as found:
        move(engine, name, **more)
    assert type(found.value) is error
    assert [one["field"] for one in found.value.errors] == list(fields)
    assert engine.phone.content(*TABLES) == before
    return found.value


def payments(engine, name):
    return engine.rows(
        "SELECT payout_month, payment_type, received_minor, tds_minor, principal_minor, credit_on, remarks_chip, note,"
        " cycle_number, is_not_for_me FROM monthly_payment WHERE holding_id = ? ORDER BY payout_month",
        engine.bond[name],
    )


def received(engine, name):
    return sum(row[2] for row in payments(engine, name)) / 100


def states(engine, name):
    """How many payouts of the bond are paid, due and scheduled."""
    counts = detail(engine, name).json["payoutCounts"]
    return counts["paid"], counts["due"], counts["scheduled"]


def bond(engine, name):
    return detail(engine, name).json["bond"]


def test_FEAT033_TC36_the_holding_and_its_12_old_payouts_are_stored_together(engine):
    logs = engine.rows("SELECT count(*) FROM change_log")[0][0]
    move(engine, "finance", brokerRef="Grip", payouts=[got(month, 712.50) for month in DUE])
    assert engine.rows(
        "SELECT purchase_on, quantity, invested_minor, credit_day, broker_ref FROM holding WHERE bond_position_id = ?",
        engine.bond["finance"],
    ) == [("2026-01-10", 100, 10_000_000, None, "Grip")]
    assert [row[0] for row in payments(engine, "finance")] == DUE
    assert states(engine, "finance") == (12, 0, 27)
    assert received(engine, "finance") == 8_550
    assert engine.rows("SELECT count(*) FROM change_log")[0][0] == logs + 12
    assert engine.rows(
        "SELECT action_code, changed_field, old_value, new_value FROM change_log WHERE bond_position_id = ?"
        " AND action_code = 'paymentRecorded' ORDER BY changed_field",
        engine.bond["finance"],
    ) == [("paymentRecorded", month, None, "71250") for month in DUE]


def test_FEAT033_TC37_an_old_payout_has_its_parts_its_day_and_its_note(engine):
    move(engine, "finance", payouts=[got("2026-01", 712.50)])
    row = ("2026-01", "interestAfterTds", 71_250, 7_917, 0, "2026-01-15", "other", "Entered at the move", 1, 0)
    assert payments(engine, "finance") == [row]


def test_FEAT033_TC38_a_smaller_amount_and_a_payout_that_did_not_come(engine):
    listed = [got(month, 700 if month == "2026-11" else 712.50) for month in DUE[:-1]]
    move(engine, "finance", payouts=listed)
    assert payments(engine, "finance")[-1][:4] == ("2026-11", "interestAfterTds", 70_000, 7_778)
    found = bond(engine, "finance")
    assert (received(engine, "finance"), found["payoutsDue"]) == (7_825, 1)
    assert (found["status"], found["dangerReason"]) == ("Danger", "missedPayout")


def test_FEAT033_TC39_the_first_payout_can_belong_to_the_seller(engine):
    listed = [{"month": "2026-01", "notForMe": True}, *(got(month, 712.50) for month in DUE[1:])]
    move(engine, "finance", payouts=listed)
    rows = payments(engine, "finance")
    assert (len(rows), rows[0][2:6], rows[0][-1]) == (12, (0, 0, 0, None), 1)
    found = bond(engine, "finance")
    assert (received(engine, "finance"), found["status"], found["payoutsDue"]) == (7_837.5, "On-going", 0)


def test_FEAT033_TC40_an_ended_bond_is_matured_at_once(engine):
    move(engine, "old", quantity=10, amount=10_000, payouts=[got("2026-11", 10_810, "maturityRedemption")])
    assert payments(engine, "old")[0][1:6] == ("maturityRedemption", 1_081_000, 9_000, 1_000_000, "2026-11-30")
    assert bond(engine, "old")["status"] == "Matured"


@pytest.mark.parametrize(
    ("listed", "status", "reason", "counts"),
    [([got("2026-02", 72.90)], "Maturing", None, (1, 0, 1)), ([], "Danger", "missedPayout", (0, 1, 1))],
)
def test_FEAT033_TC41_a_bond_that_ends_in_59_days(engine, listed, status, reason, counts):
    move(engine, "power", quantity=1, amount=1_000, payouts=listed)
    found = bond(engine, "power")
    assert (found["status"], found["dangerReason"], states(engine, "power")) == (status, reason, counts)
    assert [row[2:5] for row in payments(engine, "power")] == [(7_290, 810, 0)] * len(listed)


def test_FEAT033_TC42_a_bond_without_an_end_date(engine):
    move(engine, "bank", quantity=1, payouts=[got("2026-08", 7_875)])
    assert payments(engine, "bank")[0][2:6] == (787_500, 87_500, 0, "2026-08-20")
    assert (bond(engine, "bank")["status"], states(engine, "bank")) == ("On-going", (1, 0, 5))


def test_FEAT033_TC44_the_broker_stays_as_typed_or_empty(engine):
    name = "\"Grip\" & 'தங்கம்' " + "x" * 42
    assert len(name) == 60
    move(engine, "finance", brokerRef=f"  {name} ")
    move(engine, "power", quantity=1, amount=1_000, brokerRef="   ")
    move(engine, "bank", quantity=1)
    stored = dict(engine.rows("SELECT bond_position_id, broker_ref FROM holding"))
    assert [stored[engine.bond[one]] for one in ("finance", "power", "bank")] == [name, None, None]


def test_FEAT033_TC45_planned_payouts_are_no_rows(engine):
    before = engine.rows("SELECT count(*) FROM monthly_payment")
    move(engine, "finance")
    assert engine.rows("SELECT count(*) FROM monthly_payment") == before
    assert states(engine, "finance") == (0, 12, 27)


def test_FEAT033_TC17_the_typed_credit_day_counts(engine):
    move(engine, "finance", creditDay=31, payouts=[got(month, 712.50) for month in DUE[:-1]])
    rows = payments(engine, "finance")
    assert [rows[0][5], rows[1][5], rows[-1][5]] == ["2026-01-31", "2026-02-28", "2026-11-30"]
    assert sum(row[2] for row in rows) == 783_750
    assert engine.rows("SELECT credit_day FROM holding WHERE bond_position_id = ?", engine.bond["finance"]) == [(31,)]
    assert states(engine, "finance")[:2] == (11, 0)


def test_FEAT033_TC35_a_bond_without_a_coupon_has_no_old_payout(engine):
    forget_the_coupon(engine, "finance")
    assert old_payouts(engine, "finance", "2026-01-10") == []
    refused(engine, "finance", RuleViolated, "/payouts/0/month", payouts=[got("2026-01", 712.50)])
    move(engine, "finance")
    assert (payments(engine, "finance"), states(engine, "finance")) == ([], (0, 0, 0))


def test_FEAT033_TC46_far_above_the_maximum(engine):
    error = refused(engine, "infra", CompanyLimitExceeded, quantity=1, amount=1_000_000)
    assert (error.status, error.code) == (409, "companyLimitExceeded")


def test_FEAT033_TC47_the_maximum_itself_is_accepted(engine):
    refused(engine, "finance", CompanyLimitExceeded, amount=105_000.01)
    move(engine, "finance", amount=105_000)
    assert rupees(bond(engine, "finance")["amount"]) == 105_000


def test_FEAT033_TC48_a_higher_limit_is_refused(engine):
    refused(engine, "finance", RuleViolated, "/limitOverride", amount=200_000, limitOverride=money(1_000_000))
    move(engine, "finance", limitOverride=None)


@pytest.mark.parametrize(
    ("name", "day"),
    [("finance", "2026-12-31"), ("finance", "1989-12-31"), ("old", "2026-11-30"), ("old", "2026-12-30")],
)
def test_FEAT033_TC49_a_wrong_purchase_day(engine, name, day):
    refused(engine, name, RuleViolated, "/executionDate", quantity=1, amount=1_000, day=day)


def test_FEAT033_TC50_the_last_days_that_are_accepted(engine):
    move(engine, "finance", day="2026-12-30")
    move(engine, "old", quantity=1, amount=1_000, day="2026-11-29")
    assert states(engine, "finance") == (0, 0, 27)
    assert states(engine, "old") == (0, 1, 0)


def test_FEAT033_TC51_no_day_and_no_amount(engine):
    refused(engine, "finance", ValidationFailed, "/executionDate", day="2026-02-30")
    refused(engine, "finance", RuleViolated, "/amount", amount=0)
    refused(engine, "finance", RuleViolated, "/amount", "/executionDate", amount=0, day="2026-12-31")


def test_FEAT033_TC54_only_a_watched_bond_can_be_bought(engine):
    refused(engine, "housing", NotFound)  # it is held already; the Watchlist says so before
    engine.bond["nobody"] = "nothing"
    refused(engine, "nobody", NotFound)


@pytest.mark.parametrize(
    ("months", "place"),
    [
        (["2026-01", "2026-02", "2027-01"], 2),
        (["2026-01", "2026-01"], 1),
        (["2025-12"], 0),
        (["2026-13"], 0),
    ],
)
def test_FEAT033_TC55_a_month_that_is_no_old_payout(engine, months, place):
    listed = [got(month, 712.50) for month in months]
    refused(engine, "finance", RuleViolated, f"/payouts/{place}/month", payouts=listed)


@pytest.mark.parametrize(
    ("line", "fields"),
    [
        ({"month": "2026-02", "notForMe": True}, ["notForMe"]),
        (got("2026-01", 712.50) | {"notForMe": True}, ["amount", "paymentType", "tdsApplied"]),
        ({"month": "2026-01"}, ["amount", "paymentType", "tdsApplied"]),
        ({"month": "2026-01", "notForMe": False}, ["amount", "paymentType", "tdsApplied"]),
    ],
)
def test_FEAT033_TC56_a_line_is_an_amount_or_not_for_me(engine, line, fields):
    refused(engine, "finance", RuleViolated, *(f"/payouts/0/{name}" for name in fields), payouts=[line])


@pytest.mark.parametrize(
    ("line", "field"),
    [
        ({"month": "2026-11", "notForMe": True}, "notForMe"),
        (got("2026-11", 9_999.99, "maturityRedemption"), "amount"),
        (got("2026-11", 10_810), "paymentType"),
    ],
)
def test_FEAT033_TC57_a_payout_with_the_principal(engine, line, field):
    refused(engine, "old", RuleViolated, f"/payouts/0/{field}", quantity=10, amount=10_000, payouts=[line])


def test_FEAT033_TC58_one_wrong_payout_stores_none(engine):
    refused(engine, "finance", RuleViolated, "/payouts/0/paymentType", payouts=[got("2026-01", 712.50, "earlyExit")])
    refused(engine, "finance", RuleViolated, "/payouts/0/amount", payouts=[got("2026-01", 0)])
    refused(engine, "finance", RuleViolated, "/payouts/0/amount", payouts=[got("2026-01", 1_000_000_001)])
    listed = [got(month, 712.50) for month in DUE[:-1]] + [got("2027-01", 712.50)]
    refused(engine, "finance", RuleViolated, "/payouts/11/month", payouts=listed)


def test_FEAT033_TC58_every_wrong_line_is_named_at_once(engine):
    listed = [got("2026-01", 0), got("2026-02", 712.50), got("2027-01", 712.50)]
    refused(engine, "finance", RuleViolated, "/payouts/0/amount", "/payouts/2/month", payouts=listed)


def test_FEAT033_TC59_the_list_is_checked_again_with_the_day_that_counts_now(engine):
    listed = [got(month, 712.50) for month in DUE]
    refused(engine, "finance", RuleViolated, "/payouts/11/month", creditDay=31, payouts=listed)


def test_FEAT033_TC80_the_old_payouts_of_30_years_are_stored_with_the_move(engine):
    months = old_payouts(engine, "finance", "1996-12-20")
    assert (len(months), months[0], months[-1]) == (360, "1997-01", "2026-12")
    move(engine, "finance", day="1996-12-20", payouts=[got(month, 712.50) for month in months])
    assert states(engine, "finance") == (360, 0, 27)


def test_FEAT033_TC89_a_bond_ends_once_also_in_the_list(engine):
    """Ten units of ₹ 1,000: the full principal came in November, and nothing after it."""
    november, december = got("2026-11", 10_000, "maturityRedemption"), got("2026-12", 10_000, "maturityRedemption")
    small = {"quantity": 10, "amount": 10_000}
    for listed, field in (
        ([november, december], "/payouts/1/paymentType"),
        ([december, november], "/payouts/0/paymentType"),
        ([november, got("2026-12", 71.25)], "/payouts/1/month"),
        ([got("2026-12", 71.25), november], "/payouts/0/month"),
    ):
        refused(engine, "finance", RuleViolated, field, payouts=listed, **small)
    move(engine, "finance", payouts=[november, got("2026-10", 71.25)], **small)
    assert bond(engine, "finance")["status"] == "Matured"


@pytest.mark.parametrize("table", ["holding", "monthly_payment"])
def test_FEAT033_TC90_a_rule_of_the_database_is_no_fault_of_the_engine(engine, table):
    engine.phone.run(
        f"CREATE TRIGGER one_more BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, 'B99: a later rule'); END"
    )
    refused(engine, "finance", Conflict, payouts=[got("2026-01", 712.50)])


def test_FEAT033_TC91_the_highest_amount_of_an_old_payout(engine):
    move(engine, "finance", payouts=[got("2026-01", 1_000_000_000, "grossInterest")])
    assert received(engine, "finance") == 1_000_000_000


@pytest.mark.parametrize("sign", [chr(one) for one in (*range(32), *range(127, 160))])
def test_FEAT033_TC92_a_control_sign_in_the_broker_counts_as_a_blank(engine, sign):
    move(engine, "finance", brokerRef=f"{sign}Grip{sign}Invest{sign}")
    move(engine, "power", brokerRef=f" {sign} ")
    bought = (engine.bond["finance"], engine.bond["power"])
    stored = engine.rows("SELECT broker_ref FROM holding WHERE bond_position_id IN (?, ?) ORDER BY broker_ref", *bought)
    assert stored == [(None,), ("Grip Invest",)]
