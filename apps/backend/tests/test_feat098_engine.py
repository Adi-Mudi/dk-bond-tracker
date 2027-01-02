"""Saving a payment: the running engine with the ten example bonds on a real SQLite file (FEAT-098)."""

import json
import os
import sqlite3
import threading
import time
from contextlib import closing

import pytest
from backend.src.shared.db import Database, answers
from portfolio_engine import GOAL, buy, company_of, detail, portfolio, rupees
from watchlist_help import money, tap

DECEMBER = {"month": "2026-12", "amount": money(720), "remarksChip": "onTime"}
EXIT = {
    "month": "2026-12",
    "paymentType": "earlyExit",
    "exitDate": "2026-12-20",
    "liquidationProceeds": money(95_000),
    "exitReasonChip": "secondaryMarketSale",
    "exitRemark": "sold",
}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def pay(engine, name, key=None, **body):
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond[name]}/payments", body, key=key)


def saved(engine, name):
    return engine.rows(
        "SELECT payout_month, payment_type, received_minor, tds_minor, principal_minor, credit_on, cycle_number"
        " FROM monthly_payment WHERE holding_id = ? ORDER BY payout_month",
        engine.bond[name],
    )


def logged(engine):
    return engine.rows(
        "SELECT bond_position_id, changed_field, old_value, new_value FROM change_log WHERE action_code = 'paymentRecorded'"
    )


def refused(engine, name, status, *fields, **body):
    before = engine.everything()
    answer = pay(engine, name, **body)
    assert (answer.status_code, [one["field"] for one in answer.json.get("errors", [])]) == (status, list(fields))
    assert engine.everything() == before


def test_FEAT098_TC19_a_due_payout_is_saved_once_with_its_line_in_the_change_log(engine):
    answer = pay(engine, "housing", **DECEMBER)
    body = answer.json
    assert answer.status_code == 201
    assert (answer.headers["Location"], answer.headers["ETag"]) == (f"/payments/{body['id']}", '"1"')
    assert saved(engine, "housing")[-1] == ("2026-12", "interestAfterTds", 72_000, 8_000, 0, "2026-12-15", 5)
    assert logged(engine) == [(engine.bond["housing"], "2026-12", None, "72000")]
    assert [rupees(body[name]) for name in ("amount", "interest", "principal", "tds")] == [720, 800, 0, 80]
    assert (body["cycleNumber"], rupees(body["scheduledGross"]), rupees(body["expectedNet"])) == (5, 800, 720)
    assert (body["creditDate"], body["tdsApplied"], body["paid"], body["notForMe"]) == ("2026-12-15", True, True, False)


def test_FEAT098_TC17_the_bond_is_on_going_after_its_missed_payout(engine):
    pay(engine, "housing", **DECEMBER)
    bond = detail(engine, "housing").json["bond"]
    assert (bond["status"], bond["dangerReason"], bond["payoutsDue"]) == ("On-going", None, 0)
    assert bond["payoutBlock"]["label"] == "next"


@pytest.mark.parametrize(
    ("body", "stored"),
    [
        ({"amount": money(800)}, ("grossInterest", 80_000, 0, 0)),
        ({"amount": money(600), "paymentType": "interestAfterTds"}, ("interestAfterTds", 60_000, 6_667, 0)),
        (
            {"amount": money(720), "paymentType": "interestAfterTds", "tdsApplied": False},
            ("interestAfterTds", 72_000, 0, 0),
        ),
        (
            {"amount": money(1_720), "paymentType": "interestPlusPrincipal"},
            ("interestPlusPrincipal", 172_000, 8_000, 100_000),
        ),
        ({"amount": money(5_000), "paymentType": "principalOnly"}, ("principalOnly", 500_000, 0, 500_000)),
        ({"interest": money(800), "principal": money(0), "tds": money(80)}, ("interestAfterTds", 72_000, 8_000, 0)),
        (
            {"interest": None, "principal": None, "tds": None, "creditDate": None},
            ("interestAfterTds", 72_000, 8_000, 0),
        ),
    ],
)
def test_FEAT098_TC9_the_engine_works_out_the_parts(engine, body, stored):
    assert pay(engine, "housing", **DECEMBER | body).status_code == 201
    assert saved(engine, "housing")[-1][1:5] == stored


def test_FEAT098_TC13_the_maturity_finishes_the_bond(engine):
    answer = pay(engine, "cement", month="2027-02", amount=money(50_945), remarksChip="onTime")
    assert answer.json["paymentType"] == "maturityRedemption"
    assert answer.json["creditDate"] == "2026-12-30"  # paid before its day: today
    assert detail(engine, "cement").json["bond"]["status"] == "Matured"


@pytest.mark.parametrize("day", ["2026-08-10", "2026-12-30"])
def test_FEAT098_TC23_the_credit_date_goes_from_the_purchase_to_today(engine, day):
    assert pay(engine, "housing", **DECEMBER, creditDate=day, note="  late  ").json["creditDate"] == day
    assert engine.rows("SELECT note FROM monthly_payment WHERE note IS NOT NULL") == [("late",)]


def test_FEAT098_TC57_a_payment_in_a_month_without_a_payout_has_no_cycle(engine):
    answer = pay(engine, "energy", month="2026-11", amount=money(5), paymentType="grossInterest", remarksChip="other")
    body = answer.json
    assert (answer.status_code, body["cycleNumber"], body["scheduledGross"], body["expectedNet"]) == (
        201,
        None,
        None,
        None,
    )
    assert body["creditDate"] == "2026-12-30"
    assert saved(engine, "energy")[-1][-1] == 1


def test_FEAT098_TC24_a_taken_month_and_a_month_after_the_end(engine):
    refused(engine, "housing", 409, **DECEMBER | {"month": "2026-11"})
    refused(engine, "steel", 409, **DECEMBER)
    refused(engine, "steel", 409, **DECEMBER | {"month": "2026-10"})
    refused(engine, "steel", 409, **EXIT)


def test_FEAT098_TC24_the_full_principal_as_principal_only(engine):
    body = {"month": "2027-02", "amount": money(50_945), "remarksChip": "onTime"}
    for kind in ("principalOnly", "interestPlusPrincipal"):
        refused(engine, "cement", 422, "/paymentType", **body, paymentType=kind)


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({"amount": money(0)}, ["/amount"]),
        ({"amount": money(1_000_000_001), "paymentType": "grossInterest"}, ["/amount"]),
        ({"amount": money(333)}, ["/paymentType"]),
        ({"amount": money(100), "paymentType": "interestPlusPrincipal"}, ["/amount"]),
        ({"paymentType": "interestPlusPrincipal"}, ["/paymentType"]),
        ({"paymentType": "maturityRedemption"}, ["/amount"]),
        ({"amount": money(100_001), "paymentType": "principalOnly"}, ["/amount"]),
        ({"interest": money(801)}, ["/interest"]),
        ({"principal": money(1), "tds": money(81)}, ["/principal", "/tds"]),
        ({"creditDate": "2026-12-31"}, ["/creditDate"]),
        ({"creditDate": "2026-08-09"}, ["/creditDate"]),
        ({"paid": False}, ["/paid"]),
        ({"exitDate": "2026-12-20", "exitRemark": "x"}, ["/exitDate", "/exitRemark"]),
        ({"month": "2026-07"}, ["/month"]),
        ({"month": "2028-11"}, ["/month"]),
        ({"amount": None}, ["/amount"]),
        ({"amount": None, "remarksChip": None}, ["/amount", "/remarksChip"]),
    ],
)
def test_FEAT098_TC22_what_a_payment_may_not_be(engine, body, fields):
    sent = {name: value for name, value in (DECEMBER | body).items() if value is not None}
    refused(engine, "housing", 422, *fields, **sent)


def test_FEAT098_TC58_a_month_to_come_needs_a_planned_payout(engine):
    refused(engine, "energy", 422, "/month", **DECEMBER | {"month": "2027-02"})


def test_FEAT098_TC22_a_bond_without_a_face_value_cannot_be_redeemed(engine):
    engine.phone.run("UPDATE bond_instrument SET face_value_minor = NULL")
    refused(engine, "housing", 422, "/paymentType", **DECEMBER, paymentType="maturityRedemption")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"month": "2026-13"}, "/month"),
        ({"creditDate": "2026-02-30"}, "/creditDate"),
        ({"month": "26-12"}, "/month"),
        ({"amount": 720}, "/amount"),
        ({"tdsApplied": "yes"}, "/tdsApplied"),
        ({"unknown": 1}, "/unknown"),
    ],
)
def test_FEAT098_TC59_a_value_of_the_wrong_form_is_400(engine, body, field):
    before = engine.everything()
    answer = pay(engine, "housing", **DECEMBER | body)
    assert answer.status_code == 400
    assert field.startswith(answer.json["errors"][0]["field"])
    assert engine.everything() == before


def test_FEAT098_TC25_an_early_exit_finishes_the_bond(engine):
    answer = pay(engine, "roads", **EXIT | {"month": "2027-01", "exitRemark": " sold "})
    body = answer.json
    assert (answer.status_code, rupees(body["amount"]), body["interest"], body["tds"]) == (201, 95_000, None, None)
    assert (body["exitDate"], body["exitReasonChip"], body["exitRemark"]) == (
        "2026-12-20",
        "secondaryMarketSale",
        "sold",
    )
    assert (body["remarksChip"], body["creditDate"], body["tdsApplied"]) == (None, None, False)
    told = detail(engine, "roads").json
    assert (told["bond"]["status"], told["payoutCounts"]["scheduled"]) == ("Matured", 0)
    assert logged(engine) == [(engine.bond["roads"], "2027-01", None, "9500000")]


def test_FEAT098_TC27_an_exit_in_a_taken_month_stands_in_the_next_free_one(engine):
    before = saved(engine, "roads")
    answer = pay(engine, "roads", **EXIT | {"month": "2026-11"})
    assert (answer.status_code, answer.json["month"], answer.json["exitDate"]) == (201, "2027-01", "2026-12-20")
    assert saved(engine, "roads")[:-1] == before


def test_FEAT098_TC28_an_older_payout_of_a_sold_bond_can_still_be_saved(engine):
    assert pay(engine, "housing", **EXIT | {"month": "2027-01"}).status_code == 201
    assert detail(engine, "housing").json["payoutCounts"]["due"] == 1
    assert pay(engine, "housing", **DECEMBER).status_code == 201
    refused(engine, "housing", 409, **DECEMBER | {"month": "2027-02"})
    refused(engine, "housing", 409, **DECEMBER | {"month": "2026-10"})


def test_FEAT098_TC41_the_exit_day_counts_and_not_the_month_it_is_stored_in(engine):
    """Example Power pays once a year: sold on 20 December in the free cell of September, it was held until December."""
    buy(engine, "power", "2026-08-20")
    assert pay(engine, "power", **EXIT | {"month": "2026-09"}).json["month"] == "2026-09"
    table = engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow").json["rows"]
    assert [row["lastMonth"] for row in table if row["bondId"] == engine.bond["power"]] == ["2026-12"]
    refused(engine, "power", 409, **DECEMBER | {"month": "2027-01"})


def test_FEAT098_TC41_every_due_payout_until_the_exit_day_can_be_saved(engine):
    """Sold on 20 December from the cell of September: the payout of December was before it, that of January was not."""
    buy(engine, "finance", "2026-08-20")
    assert pay(engine, "finance", **EXIT | {"month": "2026-09"}).json["month"] == "2027-01"
    due = [one for one in detail(engine, "finance").json["payouts"] if one["state"] == "due"]
    assert [one["month"] for one in due] == ["2026-09", "2026-10", "2026-11", "2026-12"]
    for one in due:
        sent = {"month": one["month"], "amount": one["amount"], "remarksChip": "other"}
        answer = pay(engine, "finance", **sent)
        assert answer.status_code == 201, answer.json["errors"]
    refused(engine, "finance", 409, **DECEMBER | {"month": "2027-02"})


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({"exitDate": None, "liquidationProceeds": None, "exitReasonChip": None, "exitRemark": "  "},
         ["/exitDate", "/exitReasonChip", "/exitRemark", "/liquidationProceeds"]),
        ({"amount": money(1), "remarksChip": "onTime", "tds": money(1)}, ["/amount", "/remarksChip", "/tds"]),
        ({"exitDate": "2026-12-31", "liquidationProceeds": money(0)}, ["/exitDate", "/liquidationProceeds"]),
        ({"liquidationProceeds": money(1_000_000_001)}, ["/liquidationProceeds"]),
        ({"exitDate": "2026-08-09"}, ["/exitDate"]),
        ({"month": "2026-07"}, ["/month"]),
        ({"month": "2030-01"}, ["/month"]),
    ],
)  # fmt: skip
def test_FEAT098_TC26_every_wrong_box_of_an_exit_is_named(engine, body, fields):
    refused(engine, "housing", 422, *fields, **EXIT | body)


def test_FEAT098_TC56_no_exit_before_the_month_of_a_saved_payment(engine):
    """Example Roads: the payments of November and December are saved. Its own month is no hindrance."""
    words = [{"field": "/exitDate", "message": "is before a payment that is saved already"}]
    before = engine.everything()
    for month in ("2026-11", "2027-01"):  # the day counts, not the tapped cell
        answer = pay(engine, "roads", **EXIT | {"month": month, "exitDate": "2026-11-30"})
        assert (answer.status_code, answer.json["errors"]) == (422, words)
    refused(engine, "roads", 422, "/exitDate", "/exitRemark", **EXIT | {"exitDate": "2026-11-30", "exitRemark": " "})
    assert engine.everything() == before
    assert pay(engine, "roads", **EXIT | {"exitDate": "2026-12-01"}).status_code == 201


def test_FEAT098_TC60_an_exit_of_a_bond_without_an_end(engine):
    buy(engine, "bank", "2026-05-01")
    refused(engine, "bank", 422, "/month", **EXIT | {"month": "9999-12"})
    assert pay(engine, "bank", **EXIT).status_code == 201


def test_FEAT098_TC29_the_first_payout_was_for_the_seller(engine):
    buy(engine, "finance", "2026-11-20")
    answer = pay(engine, "finance", month="2026-12", notForMe=True)
    body = answer.json
    assert (answer.status_code, body["notForMe"], body["paymentType"], body["remarksChip"]) == (201, True, None, None)
    assert [rupees(body[name]) for name in ("amount", "interest", "principal", "tds")] == [0, 0, 0, 0]
    assert detail(engine, "finance").json["bond"]["status"] == "On-going"
    assert logged(engine) == [(engine.bond["finance"], "2026-12", None, "0")]
    refused(engine, "finance", 409, month="2026-12", notForMe=True)


def test_FEAT098_TC31_only_the_first_payout_and_nothing_beside(engine):
    refused(engine, "housing", 422, "/notForMe", month="2026-12", notForMe=True)
    refused(engine, "housing", 422, "/notForMe", month="2026-07", notForMe=True)
    buy(engine, "finance", "2026-12-20")
    refused(engine, "finance", 422, "/notForMe", month="2027-01", notForMe=True)
    refused(engine, "finance", 422, "/amount", "/remarksChip", **DECEMBER, notForMe=True)


REDEEMED = {"month": "2026-12", "amount": money(100_720), "remarksChip": "onTime", "paymentType": "maturityRedemption"}
CONTROL_SIGNS = "".join(map(chr, [*range(32), *range(127, 160)]))


def matured(engine):
    """Example Finance got its principal back in December; the payout of November was never entered."""
    buy(engine, "finance", "2026-10-20")
    assert pay(engine, "finance", **REDEEMED | {"amount": money(1_010)}).status_code == 201


def test_FEAT098_TC62_a_sold_bond_gets_no_second_final_payment(engine):
    """Sold on 20 December: the payout of 15 December is still due, but it can no longer be the last one."""
    assert pay(engine, "housing", **EXIT | {"month": "2027-01"}).status_code == 201
    refused(engine, "housing", 409, **REDEEMED)
    refused(engine, "housing", 409, **EXIT)
    assert pay(engine, "housing", **DECEMBER).status_code == 201


def test_FEAT098_TC62_a_redeemed_bond_gets_no_second_final_payment(engine):
    matured(engine)
    refused(engine, "finance", 409, **REDEEMED | {"month": "2026-11", "amount": money(1_010)})
    refused(engine, "finance", 409, **EXIT | {"month": "2026-11"})
    assert (
        pay(
            engine, "finance", **DECEMBER | {"month": "2026-11", "amount": money(7), "paymentType": "interestAfterTds"}
        ).status_code
        == 201
    )


@pytest.mark.parametrize("sold", [False, True])
def test_FEAT098_TC62_a_saved_payment_never_becomes_the_final_one(engine, sold):
    """The engine has no way to change a payment, and the database refuses it too, on an open and on a sold bond."""
    row = pay(engine, "housing", **DECEMBER).json["id"]
    if sold:
        assert pay(engine, "housing", **EXIT | {"month": "2027-01"}).status_code == 201
    before = engine.everything()
    for kind in ("maturityRedemption", "earlyExit"):
        with pytest.raises(sqlite3.IntegrityError, match="a recorded payment never changes"):
            engine.phone.run("UPDATE monthly_payment SET payment_type = ? WHERE id = ?", kind, row)
    assert engine.everything() == before


@pytest.mark.parametrize("bodies", [(REDEEMED, EXIT | {"month": "2027-01"}), (REDEEMED, REDEEMED), (EXIT, EXIT)])
def test_FEAT098_TC63_two_final_payments_at_once_save_one(engine, bodies):
    codes, start = [], threading.Barrier(2)

    def send(number, body):
        start.wait()
        codes.append(pay(engine, "housing", key=tap(number), **body).status_code)

    both = [threading.Thread(target=send, args=one) for one in enumerate(bodies, 1)]
    for one in both:
        one.start()
    for one in both:
        one.join()
    assert sorted(codes) == [201, 409]
    assert (len(saved(engine, "housing")), len(logged(engine))) == (5, 1)


def test_FEAT098_TC64_a_rule_of_the_database_is_no_fault_of_the_engine(engine):
    """A rule that only the table knows still gives the owner an answer, and nothing is stored."""
    engine.phone.run(
        "CREATE TRIGGER one_more BEFORE INSERT ON monthly_payment BEGIN SELECT RAISE(ABORT, 'B99: a later rule'); END"
    )
    for body in (DECEMBER, EXIT):
        refused(engine, "housing", 409, **body)


@pytest.mark.parametrize("name", ["amount", "liquidationProceeds"])
def test_FEAT098_TC65_the_highest_amount_is_taken(engine, name):
    body = EXIT if name in EXIT else DECEMBER | {"paymentType": "grossInterest"}
    answer = pay(engine, "housing", **body | {name: money(1_000_000_000)})
    assert (answer.status_code, rupees(answer.json["amount"])) == (201, 1_000_000_000)


@pytest.mark.parametrize("sign", CONTROL_SIGNS)
def test_FEAT098_TC66_a_control_sign_counts_as_a_blank(engine, sign):
    note = f"{sign}late{sign}by 2 days{sign}"
    assert pay(engine, "housing", **DECEMBER, note=note).status_code == 201
    assert pay(engine, "roads", **EXIT | {"exitRemark": note}).json["exitRemark"] == "late by 2 days"
    words = engine.rows(
        "SELECT note, exit_remark FROM monthly_payment WHERE note IS NOT NULL OR exit_remark IS NOT NULL"
    )
    assert sorted(words, key=str) == [("late by 2 days", None), (None, "late by 2 days")]


def test_FEAT098_TC66_only_control_signs_are_no_text(engine):
    refused(engine, "roads", 422, "/exitRemark", **EXIT | {"exitRemark": "\x00\n\x7f"})
    assert pay(engine, "housing", **DECEMBER, note="\x00\n\x7f").status_code == 201
    assert engine.rows("SELECT count(*) FROM monthly_payment WHERE note IS NOT NULL") == [(0,)]


@pytest.mark.parametrize("headers", [{"X-DKBT-Nonce": ""}, {"X-DKBT-Nonce": "wrong"}])
def test_FEAT098_TC32_no_payment_without_the_nonce(engine, headers):
    before = engine.everything()
    for method in ("get", "post"):
        answer = getattr(engine.app.test_client(), method)(f"/bonds/{engine.bond['housing']}/payments", headers=headers)
        assert answer.status_code == 401
    assert engine.everything() == before


def test_FEAT098_TC55_a_first_payout_with_the_principal_is_never_for_the_seller(engine):
    """Its only payout, of 30 November, brings the ₹ 1,000 back: marked as not for me the bond would never end."""
    buy(engine, "old", "2026-11-10")
    (only,) = detail(engine, "old").json["payouts"]
    assert (only["date"], rupees(only["scheduledPrincipal"]), only["state"]) == ("2026-11-30", 1_000, "due")
    refused(engine, "old", 422, "/notForMe", month="2026-11", notForMe=True)


@pytest.mark.parametrize("name", ["finance", None])
def test_FEAT098_TC32_a_bond_that_is_not_held(engine, name):
    row, before = engine.bond.get(name, "nothing"), engine.everything()
    answer = engine.ask("createPayment", "POST", f"/bonds/{row}/payments", DECEMBER)
    assert (answer.status_code, answer.json["code"]) == (404, "notFound")
    assert engine.everything() == before


def test_FEAT098_TC44_the_same_tap_twice_gives_the_same_answer(engine):
    first, second = (pay(engine, "housing", key=tap(1), **DECEMBER) for _ in range(2))
    assert (first.status_code, first.data) == (second.status_code, second.data)
    assert first.headers["Location"] == second.headers["Location"]
    assert (len(saved(engine, "housing")), len(logged(engine))) == (5, 1)
    assert pay(engine, "housing", key=tap(1), **DECEMBER | {"amount": money(800)}).status_code == 422


def test_FEAT098_TC45_two_taps_at_once_save_one_payment(engine):
    codes, start = [], threading.Barrier(2)

    def send(number):
        start.wait()
        codes.append(pay(engine, "housing", key=tap(number), **DECEMBER).status_code)

    both = [threading.Thread(target=send, args=(number,)) for number in (1, 2)]
    for one in both:
        one.start()
    for one in both:
        one.join()
    assert sorted(codes) == [201, 409]
    assert (len(saved(engine, "housing")), len(logged(engine))) == (5, 1)


def stopped_at(engine, place):
    """The engine ends without a word before its statement with this number; answers whether it came that far."""
    child = os.fork()
    if child == 0:  # no line of this copy reaches the tests again
        try:
            opened = Database.connect
            left = [place]

            def count(_):
                left[0] -= 1
                if left[0] < 0:
                    os._exit(7)

            def connect(self, *args, **more):
                conn = opened(self, *args, **more)
                conn.set_trace_callback(count)
                return conn

            Database.connect = connect
            pay(engine, "housing", key=tap(1), **DECEMBER)
        finally:
            os._exit(0)
    return os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 7


def rows_of_a_payment(folder):
    """Payments, lines of the Change Log and kept answers, read as the next start of the engine reads the file."""
    with closing(sqlite3.connect(folder / "bonds.db")) as conn:
        asked = ("monthly_payment", "change_log", "saved_answer")
        return [conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in asked]  # noqa: S608 - names from this file


def test_FEAT098_TC38_a_stop_after_any_statement_leaves_both_rows_or_none(engine):
    content, before = (engine.folder / "bonds.db").read_bytes(), rows_of_a_payment(engine.folder)
    found = []
    while stopped_at(engine, len(found)):
        found.append([new - old for new, old in zip(rows_of_a_payment(engine.folder), before, strict=True)])
        for file in engine.folder.glob("bonds.db*"):
            file.unlink()
        (engine.folder / "bonds.db").write_bytes(content)
    assert len(found) > 10
    assert all(one in ([0, 0, 0], [1, 1, 1]) for one in found), found
    assert rows_of_a_payment(engine.folder) == [one + 1 for one in before]  # the last one was not stopped


@pytest.mark.parametrize("part", ["log", "keep"])
def test_FEAT098_TC38_a_fault_in_the_middle_stores_nothing(engine, monkeypatch, part):
    def broken(*_):
        raise sqlite3.OperationalError("disk I/O error")

    if part == "keep":
        monkeypatch.setattr(answers, "keep", broken)
    else:
        engine.phone.run("CREATE TRIGGER no_log BEFORE INSERT ON change_log BEGIN SELECT RAISE(ABORT, 'full'); END")
    before = engine.everything()
    answer = pay(engine, "housing", **DECEMBER)
    assert (answer.status_code, answer.json["code"]) == (500, "internalError")
    assert engine.everything() == before


def test_FEAT098_TC61_no_amount_and_no_name_in_the_log_of_the_engine(engine):
    pay(engine, "housing", **DECEMBER, note="Secret note")
    pay(engine, "housing", **DECEMBER | {"amount": money(777)})
    log = engine.log_text()
    assert all(word not in log for word in ("72000", "77700", "Secret note", company_of("housing"), GOAL))
    assert json.loads(log.splitlines()[-1])


def test_FEAT098_TC46_a_note_of_200_signs_is_stored_as_typed(engine):
    note = ("வட்டி 'வந்தது' \"சரி\" " * 20)[:199] + "."
    refused(engine, "housing", 400, "/note", **DECEMBER, note=note + "x")
    assert pay(engine, "housing", **DECEMBER, note=note).json["note"] == note
    assert engine.rows("SELECT note FROM monthly_payment WHERE note IS NOT NULL") == [(note,)]


def test_FEAT098_TC47_a_bond_with_360_payouts_answers_within_a_second(engine):
    buy(engine, "finance", "1996-12-20")
    due = [one for one in detail(engine, "finance").json["payouts"] if one["state"] == "due"]
    assert len(due) == 360
    took = []
    for one in due[:100]:
        began = time.perf_counter()
        assert len(detail(engine, "finance").json["payouts"]) > 360
        sent = {"month": one["month"], "amount": one["amount"], "remarksChip": "onTime"}
        assert pay(engine, "finance", **sent).status_code == 201
        took.append(time.perf_counter() - began)
    assert sorted(took)[94] < 1
