"""moveBond, the door of the Move in the running engine: one transaction for the holding, the goal and the old payouts.

The numbers are those of docs/specs/FEAT-033.json. What the Portfolio decides alone is tested in test_feat033_add_bought.py."""

import sqlite3
import threading
from dataclasses import replace

import pytest
from backend.src.features.portfolio.service import PortfolioService
from backend.src.shared.db import answers
from goals_help import at_once
from move_help import (
    DUE,
    PRIVATE,
    SECOND,
    TWELVE,
    a_new_goal,
    after_each_stop,
    form,
    got,
    link_before,
    logged,
    money,
    move,
    moving,
    refused,
    saved_so_far,
    stored,
)
from portfolio_engine import GOAL, company_of, detail, isin_of, rupees, website
from stored import MERGED
from watchlist_help import isin_of as made
from watchlist_help import tap

OTHER = "finance at Zerodha-Kite"
VIEWS = ("watching", "holding")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with moving(tmp_path, monkeypatch) as one:
        yield one


def states(engine, name):
    counts = detail(engine, name).json["payoutCounts"]
    return counts["paid"], counts["due"], counts["scheduled"]


def received(engine, name):
    sql = "SELECT total(received_minor) FROM monthly_payment WHERE holding_id = ?"
    return engine.rows(sql, engine.bond[name])[0][0] / 100


def holdings(engine, name):
    sql = "SELECT purchase_on, quantity, invested_minor, credit_day, broker_ref FROM holding WHERE bond_position_id = ?"
    return engine.rows(sql, engine.bond[name])


def test_FEAT033_TC36_one_tap_stores_the_holding_the_goal_and_12_old_payouts(engine):
    lines = len(logged(engine, "finance"))
    assert saved_so_far(engine) == 102_880
    answer = move(engine, "finance", brokerRef="Grip", goalId=GOAL, payouts=TWELVE)
    assert answer.status_code == 200, answer.json
    body = answer.json
    assert (body["id"], body["watchState"], body["status"]) == (engine.bond["finance"], "holding", "On-going")
    assert (body["goalId"], body["goalName"], body["brokerRef"]) == (GOAL, "Example Education", "Grip")
    assert (rupees(body["amount"]), body["qty"], body["purchaseDate"]) == (100_000, 100, "2026-01-10")
    assert body == detail(engine, "finance").json["bond"]
    assert holdings(engine, "finance") == [("2026-01-10", 100, 10_000_000, None, "Grip")]
    assert (states(engine, "finance"), received(engine, "finance")) == ((12, 0, 27), 8_550)
    assert saved_so_far(engine) == 211_430
    new = logged(engine, "finance")[lines:]
    assert sorted(new) == sorted(
        [("moved", None, None, None), ("fieldFilled", "goal_id", None, GOAL)]
        + [("paymentRecorded", month, None, "71250") for month in DUE]
    )
    assert engine.rows(
        "SELECT moved_at IS NOT NULL FROM watchlist_entry WHERE bond_position_id = ?", engine.bond["finance"]
    ) == [(1,)]


def test_FEAT033_TC37_an_old_payout_has_its_parts_its_day_and_its_note(engine):
    move(engine, "finance", payouts=TWELVE)
    path = f"/bonds/{engine.bond['finance']}/payments"
    [one] = engine.ask("getPayments", "GET", path, query={"limit": 1}).json["items"]
    assert (one["paymentType"], rupees(one["amount"]), rupees(one["tds"])) == ("interestAfterTds", 712.5, 79.17)
    assert (one["creditDate"], one["remarksChip"], one["note"]) == ("2026-01-15", "other", "Entered at the move")


@pytest.mark.parametrize(
    ("listed", "sum_of", "counts", "status"),
    [
        ([got(month, 700 if month == "2026-11" else 712.5) for month in DUE[:-1]], 7_825, (11, 1, 27), "Danger"),
        ([{"month": "2026-01", "notForMe": True}, *TWELVE[1:]], 7_837.5, (11, 0, 27), "On-going"),
        ([], 0, (0, 12, 27), "Danger"),
    ],
    ids=["TC38", "TC39", "TC45"],
)
def test_FEAT033_TC38_TC39_TC45_what_the_owner_said_about_the_old_payouts(engine, listed, sum_of, counts, status):
    body = move(engine, "finance", payouts=listed).json
    assert (received(engine, "finance"), states(engine, "finance"), body["status"]) == (sum_of, counts, status)
    assert body["dangerReason"] == ("missedPayout" if status == "Danger" else None)


def test_FEAT033_TC17_the_typed_credit_day_counts(engine):
    path = f"/bonds/{engine.bond['finance']}/planned-payouts"
    asked = {"purchaseDate": "2026-01-10", "quantity": "100", "creditDay": "31"}
    found = engine.ask("getPlannedPayouts", "GET", path, query=asked).json["payouts"]
    assert [one["month"] for one in found] == DUE[:-1]
    body = move(engine, "finance", creditDay=31, payouts=TWELVE[:-1]).json
    assert (body["creditDay"], received(engine, "finance")) == (31, 7_837.5)
    assert states(engine, "finance") == (11, 0, 28)


def test_FEAT033_TC17_TC36_a_whole_number_with_a_decimal_point_is_taken(engine):
    """15.0 is a whole number in JSON; the contract takes it, so the engine does too."""
    assert move(engine, "finance", quantity=100.0, creditDay=15.0).status_code == 200
    assert engine.rows(
        "SELECT quantity, credit_day FROM holding WHERE bond_position_id = ?", engine.bond["finance"]
    ) == [(100, 15)]


def test_FEAT033_TC35_a_bond_without_a_coupon_moves_without_old_payouts(engine):
    engine.phone.run("UPDATE bond_instrument SET coupon_percent = NULL WHERE isin = ?", isin_of("power"))
    assert move(engine, "power", quantity=1, amount=1_000).status_code == 200
    assert states(engine, "power") == (0, 0, 0)


def test_FEAT033_TC40_TC69_an_ended_bond_is_matured_at_once_and_its_company_is_free(engine):
    line = got("2026-11", 10_810, "maturityRedemption")
    body = move(engine, "old", quantity=10, amount=10_000, payouts=[line]).json
    assert (body["status"], body["watchState"]) == ("Matured", "holding")
    isin = second_of("old")
    again = engine.saved(replace(website("finance"), company=company_of("old"), isin=isin), isin=isin, broker="Grip")
    assert (again["watchState"], detail(engine, "old").json["bond"]["status"]) == ("watching", "Matured")


def second_of(name):
    """Another ISIN with the company code of this bond."""
    return made(isin_of(name)[3:7], 2)


@pytest.mark.parametrize(
    ("name", "sent", "status", "counts"),
    [
        ("power", {"payouts": [got("2026-02", 72.90)]}, "Maturing", (1, 0, 1)),
        ("power", {}, "Danger", (0, 1, 1)),
        ("bank", {"amount": 100_000, "payouts": [got("2026-08", 7_875)]}, "On-going", (1, 0, 5)),
    ],
    ids=["TC41", "TC41 without", "TC42"],
)
def test_FEAT033_TC41_TC42_a_short_bond_and_one_without_an_end(engine, name, sent, status, counts):
    body = move(engine, name, **{"quantity": 1, "amount": 1_000} | sent).json
    assert (body["status"], states(engine, name)) == (status, counts)


def test_FEAT033_TC43_the_entries_of_the_other_brokers_leave_no_trace(engine):
    gone = engine.bond[OTHER]
    assert gone in everywhere(engine)
    websites = engine.phone.content(*MERGED)
    assert move(engine, "finance").status_code == 200
    assert gone not in everywhere(engine)
    assert engine.phone.content(*MERGED) == websites
    before = stored(engine)
    again = engine.save(isin_of("finance"), broker="Zerodha-Kite", key=SECOND)
    told = refused(engine, again, 409, before=before)["refusal"]
    assert (told["reason"], told["bondId"]) == ("companyBought", engine.bond["finance"])


def everywhere(engine):
    """Every value of every table of the database, as one text."""
    tables = engine.rows("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite%'")
    return repr([engine.rows(f"SELECT * FROM {table}") for (table,) in tables])  # noqa: S608 - names of the database


def test_FEAT033_TC43_nothing_of_the_removed_entry_stays_readable_in_the_log_of_the_database(engine, monkeypatch):
    emptied, real = [], engine.phone.database.__class__.empty_log
    monkeypatch.setattr(
        "backend.src.shared.db.Database.empty_log", lambda one: emptied.append(one._in_together()) or real(one)
    )
    move(engine, "finance")
    assert emptied == [None]  # once, after the transaction was stored
    move(engine, "power", quantity=1, amount=1_000)
    assert emptied == [None]  # no other broker, nothing to forget


def test_FEAT033_TC44_the_broker_is_stored_as_typed_or_stays_empty(engine):
    name = "\"Grip\" & 'தங்கம்' " + "x" * 42
    assert (move(engine, "finance", brokerRef=name).json["brokerRef"], len(name)) == (name, 60)
    assert move(engine, "power", quantity=1, amount=1_000).json["brokerRef"] is None


def test_FEAT033_TC45_no_website_is_asked(engine, monkeypatch):
    def trap(*_, **__):
        raise AssertionError("the Move asks no website")

    monkeypatch.setattr("backend.src.features.sync.gateways.client.Caller.get", trap)
    monkeypatch.setattr("backend.src.app.Websites.look_up", trap)
    monkeypatch.setattr("backend.src.features.sync.market.Market.start", trap)
    assert move(engine, "finance", goalId=GOAL, payouts=TWELVE).status_code == 200


@pytest.mark.parametrize(
    ("name", "amount"), [("infra", 1_000_000), ("finance", 105_000.01)], ids=["TC46", "TC47 one paisa more"]
)
def test_FEAT033_TC46_TC47_above_the_maximum_of_one_company(engine, name, amount):
    before = stored(engine)
    answer = move(engine, name, quantity=1, amount=amount, goalId=GOAL)
    assert refused(engine, answer, 409, before=before)["code"] == "companyLimitExceeded"


def test_FEAT033_TC47_the_maximum_itself(engine):
    assert rupees(move(engine, "finance", amount=105_000).json["amount"]) == 105_000


def test_FEAT033_TC48_a_higher_limit_is_refused(engine):
    before = stored(engine)
    answer = move(engine, "finance", amount=200_000, limitOverride=money(1_000_000))
    refused(engine, answer, 422, "/limitOverride", before=before)
    assert move(engine, "finance", limitOverride=None).status_code == 200


@pytest.mark.parametrize(("name", "day"), [("finance", "2026-12-31"), ("finance", "1989-12-31"), ("old", "2026-11-30")])
def test_FEAT033_TC49_a_wrong_purchase_day(engine, name, day):
    before = stored(engine)
    refused(engine, move(engine, name, quantity=1, amount=1_000, day=day), 422, "/executionDate", before=before)


def test_FEAT033_TC50_the_last_days_that_are_accepted(engine):
    assert move(engine, "finance", day="2026-12-30").status_code == 200
    assert move(engine, "old", quantity=1, amount=1_000, day="2026-11-29").json["payoutsDue"] == 1


@pytest.mark.parametrize(
    ("change", "status", "field"),
    [
        ({"quantity": 0}, 400, "/quantity"),
        ({"quantity": 10_000_001}, 400, "/quantity"),
        ({"quantity": 2.5}, 400, "/quantity"),
        ({"amount": money(0)}, 422, "/amount"),
        ({"brokerRef": "x" * 61}, 400, "/brokerRef"),
        ({"brokerRef": None}, 400, "/brokerRef"),
        ({"creditDay": 0}, 400, "/creditDay"),
        ({"creditDay": 32}, 400, "/creditDay"),
        ({"target": "watching"}, 400, "/target"),
        ({"executionDate": "2026-02-30"}, 400, "/executionDate"),
        ({"goalId": "g" * 31}, 400, "/goalId"),
    ],
)
def test_FEAT033_TC51_a_wrong_value_is_named(engine, change, status, field):
    before = stored(engine)
    answer = engine.ask("moveBond", "POST", f"/bonds/{engine.bond['finance']}/move", form() | change)
    refused(engine, answer, status, field, before=before)


def test_FEAT033_TC51_a_body_without_an_amount(engine):
    before, body = stored(engine), form()
    del body["amount"]
    answer = engine.ask("moveBond", "POST", f"/bonds/{engine.bond['finance']}/move", body)
    assert refused(engine, answer, 400, "/", before=before)["errors"][0]["message"].endswith("required")


def test_FEAT033_TC52_only_an_open_goal_gets_the_bond(engine):
    archived = a_new_goal(engine, "A", status="archived")
    completed = a_new_goal(engine, "C", rupees=1, end_on="2026-07-31")
    engine.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", completed, engine.bond["roads"])
    before = stored(engine)
    for goal in (archived, completed):
        refused(engine, move(engine, "finance", goalId=goal), 422, "/goalId", before=before)
    for goal in ("U" * 26, ""):
        refused(engine, move(engine, "finance", goalId=goal), 404, before=before)


def one_company(engine, name, first):
    """No website had named the company of `name`; a later Fetch gives it the name of the company of `first` (DBC-03)."""
    code = isin_of(name)[3:7]
    engine.phone.run("UPDATE issuer_company SET company_name = NULL WHERE issuer_code = ?", code)
    engine.fetch(replace(website(name), company=company_of(first)), isin=isin_of(name))


def test_FEAT033_TC53_a_later_name_of_a_website_makes_two_companies_one(engine):
    one_company(engine, "bank", "finance")
    assert move(engine, "finance").status_code == 200
    before = stored(engine)
    answer = move(engine, "bank", quantity=1)
    told = refused(engine, answer, 409, before=before)
    assert told["code"] == "conflict"
    told = told["refusal"]
    assert (told["reason"], told["company"], told["isin"]) == (
        "companyBought",
        company_of("finance"),
        isin_of("finance"),
    )
    assert (told["bondId"], told["broker"]) == (engine.bond["finance"], "Grip")
    assert engine.bond["bank"] in [one["id"] for one in engine.bonds().json["items"]]


def test_FEAT033_TC54_a_bond_moves_once_and_an_unknown_one_never(engine):
    move(engine, "finance")
    before = stored(engine)
    told = refused(engine, move(engine, "finance"), 409, before=before)
    assert (told["refusal"]["reason"], told["refusal"]["bondId"]) == ("inPortfolio", engine.bond["finance"])
    refused(engine, move(engine, "0" * 26), 404, before=before)
    assert len(holdings(engine, "finance")) == 1


@pytest.mark.parametrize(
    ("name", "listed", "field"),
    [
        ("finance", [*TWELVE[:2], got("2027-01")], "/payouts/2/month"),
        ("finance", [TWELVE[0], TWELVE[0]], "/payouts/1/month"),
        ("finance", [got("2025-12")], "/payouts/0/month"),
        ("finance", [{"month": "2026-02", "notForMe": True}], "/payouts/0/notForMe"),
        ("old", [{"month": "2026-11", "notForMe": True}], "/payouts/0/notForMe"),
        ("old", [got("2026-11", 9_999.99, "maturityRedemption")], "/payouts/0/amount"),
        ("old", [got("2026-11", 10_810)], "/payouts/0/paymentType"),
        ("finance", [got("2026-01", kind="earlyExit")], "/payouts/0/paymentType"),
        ("finance", [got("2026-01", 0)], "/payouts/0/amount"),
        ("finance", [*TWELVE[:-1], got("2027-01")], "/payouts/11/month"),
    ],
    ids=[f"TC{one}" for one in (55, "55 twice", "55 before", 56, 57, "57 less", "57 kind", 58, "58 zero", "58 last")],
)
def test_FEAT033_TC55_TC56_TC57_TC58_one_wrong_payout_stores_nothing(engine, name, listed, field):
    before = stored(engine)
    sent = {"quantity": 10, "amount": 10_000} if name == "old" else {}
    refused(engine, move(engine, name, goalId=GOAL, payouts=listed, **sent), 422, field, before=before)


def test_FEAT033_TC104_one_move_takes_at_most_500_payouts(engine):
    """Of 500 each one that is no old payout is wrong, and the answer names 50 of them; of 501 none is read."""
    before = stored(engine)
    listed = [got(f"{2026 + at // 12}-{at % 12 + 1:02}") for at in range(501)]
    wrong = [f"/payouts/{at}/month" for at in range(12, 62)]
    told = refused(engine, move(engine, "finance", payouts=listed[:500]), 422, *wrong, before=before)
    assert told["detail"].endswith(" And 438 more.")
    refused(engine, move(engine, "finance", payouts=listed), 400, "/payouts", before=before)


def test_FEAT033_TC59_a_sync_after_the_list_was_read_changes_the_credit_day(engine):
    engine.fetch(replace(website("finance"), credit_day=31), isin=isin_of("finance"))
    before = stored(engine)
    refused(engine, move(engine, "finance", payouts=TWELVE), 422, "/payouts/11/month", before=before)


def test_FEAT033_TC59_the_goal_is_checked_before_the_maximum_and_that_before_the_list(engine):
    """The order of §4, rule 10: entry, values, goal, company, maximum, list."""
    wrong = {"amount": 200_000, "payouts": [got("2027-01")]}
    one_company(engine, "bank", "roads")
    before = stored(engine)
    refused(
        engine, move(engine, "bank", day="2026-12-31", goalId="U" * 26, **wrong), 422, "/executionDate", before=before
    )
    refused(engine, move(engine, "bank", goalId="U" * 26, **wrong), 404, before=before)
    told = refused(engine, move(engine, "bank", goalId=GOAL, **wrong), 409, before=before)
    assert told["refusal"]["reason"] == "companyBought"
    told = refused(engine, move(engine, "finance", goalId=GOAL, **wrong), 409, before=before)
    assert told["code"] == "companyLimitExceeded"


def test_FEAT033_TC67_the_company_of_a_bought_bond_is_refused_at_every_broker(engine):
    move(engine, "finance")
    before = stored(engine)
    for isin in (isin_of("finance"), second_of("finance")):
        told = refused(engine, engine.save(isin, broker="GoldenPi"), 409, before=before)["refusal"]
        assert (told["reason"], told["company"], told["isin"], told["broker"]) == (
            "companyBought",
            company_of("finance"),
            isin_of("finance"),
            "Grip",
        )


def test_FEAT033_TC76_a_move_needs_the_nonce_and_a_known_bond(engine):
    before = stored(engine)
    for nonce in ("", "x" * 43):
        answer = move(engine, "finance", headers={"X-DKBT-Nonce": nonce})
        assert (answer.status_code, stored(engine)) == (401, before)
    refused(engine, move(engine, "U" * 26), 404, before=before)


def test_FEAT033_TC78_no_private_value_in_the_log_of_the_engine(engine):
    move(engine, "finance", amount=99_123, brokerRef=PRIVATE, goalId=GOAL, payouts=TWELVE)
    move(engine, "power", amount=199_123, brokerRef=PRIVATE, goalId=GOAL)
    text = engine.log_text()
    private = ("9912300", "19912300", "71250", PRIVATE, GOAL, "Example Education", company_of("finance"))
    assert [word for word in (*private, isin_of("finance"), isin_of("power")) if word in text] == []


def test_FEAT033_TC81_TC82_the_same_key_moves_once(engine):
    sent = {"goalId": GOAL, "payouts": TWELVE}
    first = move(engine, "finance", key=tap(1), **sent)
    after = stored(engine)
    engine.start()
    again = move(engine, "finance", key=tap(1), **sent)
    assert (again.status_code, again.data, stored(engine)) == (200, first.data, after)
    assert (len(holdings(engine, "finance")), states(engine, "finance")[0]) == (1, 12)
    assert move(engine, "finance", key=tap(1), quantity=99, **sent).status_code == 422
    assert stored(engine) == after


def test_FEAT033_TC81_two_taps_with_one_key_at_the_same_moment(engine):
    asks = [lambda: move(engine, "finance", key=tap(1), payouts=TWELVE)] * 2
    assert at_once(*asks) == [200, 200]
    assert (len(holdings(engine, "finance")), states(engine, "finance")[0]) == (1, 12)


def test_FEAT033_TC83_a_stop_after_any_statement_leaves_the_whole_move_or_nothing(engine):
    row, other = engine.bond["finance"], engine.bond[OTHER]

    def look():
        """Holding, goal, payments, lines of the log, day of the move, the other entry, the kept answers."""
        one = engine.rows(
            "SELECT (SELECT count(*) FROM holding WHERE bond_position_id = ?1),"
            " (SELECT goal_id FROM bond_position WHERE id = ?1),"
            " (SELECT count(*) FROM monthly_payment WHERE holding_id = ?1),"
            " (SELECT count(*) FROM change_log WHERE bond_position_id = ?1 AND action_code <> 'saved'"
            "  AND changed_field IS NOT 'broker_name'),"
            " (SELECT moved_at IS NOT NULL FROM watchlist_entry WHERE bond_position_id = ?1),"
            " (SELECT count(*) FROM bond_position WHERE id = ?2)"
            " + (SELECT count(*) FROM watchlist_entry WHERE bond_position_id = ?2),"
            " (SELECT count(*) FROM saved_answer WHERE instr(answer_body, ?2) > 0),"
            " (SELECT count(*) FROM saved_answer WHERE idempotency_key = ?3)",
            row,
            other,
            tap(1),
        )[0]
        lists = [len(engine.ask("getBonds", "GET", "/bonds", query={"view": name}).json["items"]) for name in VIEWS]
        return one, lists

    nothing, whole = ((0, None, 0, 0, 0, 2, 1, 0), [6, 5]), ((1, GOAL, 12, 14, 1, 0, 0, 1), [4, 6])
    assert look() == nothing
    found = after_each_stop(engine, lambda: move(engine, "finance", key=tap(1), goalId=GOAL, payouts=TWELVE), look)
    assert len(found) > 60
    assert [one for one in found if one not in (nothing, whole)] == []
    assert (found[0], found[-1]) == (nothing, whole)
    assert found == sorted(found, key=lambda one: one == whole)  # once stored, it stays


@pytest.mark.parametrize("part", ["keep", "log", "payment"])
def test_FEAT033_TC84_a_full_phone_stores_nothing(engine, monkeypatch, part):
    def full(*_):
        raise sqlite3.OperationalError("database or disk is full")

    if part == "keep":
        monkeypatch.setattr(answers, "keep", full)
    elif part == "log":
        monkeypatch.setattr("backend.src.features.watchlist.repository.log", full)
    else:
        monkeypatch.setattr(PortfolioService, "_store", full)
    before = stored(engine)
    answer = move(engine, "finance", goalId=GOAL, payouts=TWELVE)
    assert refused(engine, answer, 500, before=before)["code"] == "internalError"
    assert "/" not in answer.json["detail"]


def test_FEAT033_TC85_two_brokers_of_one_bond_at_the_same_moment(engine):
    assert at_once(lambda: move(engine, "finance"), lambda: move(engine, OTHER)) == [200, 404]
    assert engine.rows("SELECT count(*) FROM holding") == [(6,)]


def test_FEAT033_TC85_two_keys_for_one_entry_at_the_same_moment(engine):
    found = []

    def send(number):
        gate.wait(20)
        found.append(move(engine, "finance", key=tap(number), payouts=TWELVE))

    gate = threading.Barrier(2)
    both = [threading.Thread(target=send, args=(number,)) for number in (1, 2)]
    for one in both:
        one.start()
    for one in both:
        one.join(30)
    lost = next(one for one in found if one.status_code != 200)
    assert sorted(one.status_code for one in found) == [200, 409]
    assert lost.json["refusal"]["reason"] == "inPortfolio"
    assert (len(holdings(engine, "finance")), states(engine, "finance")[0]) == (1, 12)


def test_FEAT033_TC87_a_bought_bond_cannot_be_changed_or_removed(engine):
    move(engine, "finance")
    before, row = stored(engine), engine.bond["finance"]
    for answer in (engine.change(row, qty=5), engine.remove(row)):
        assert refused(engine, answer, 409, before=before)["refusal"]["reason"] == "inPortfolio"
    for sql in (
        "UPDATE holding SET quantity = 1 WHERE bond_position_id = ?",
        "DELETE FROM holding WHERE bond_position_id = ?",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            engine.phone.run(sql, row)
    assert stored(engine) == before


def test_FEAT033_TC88_the_facts_and_ratings_of_the_websites_stay(engine):
    engine.fetch(website("finance"), isin=isin_of("finance"))
    before = engine.phone.content(*MERGED, "fetch_run")
    move(engine, "finance", payouts=TWELVE)
    assert engine.phone.content(*MERGED, "fetch_run") == before


def test_FEAT033_TC93_a_goal_of_the_old_app_stays_with_the_bond(engine):
    """An entry of the old app can have a goal before the Move; a bond never changes its goal (DBC-24)."""
    other = a_new_goal(engine, "F")
    for name in ("finance", "power", "bank"):
        link_before(engine, name, GOAL)
    before = stored(engine)
    assert refused(engine, move(engine, "finance", goalId=other), 409, before=before)["code"] == "conflict"
    for name, sent in (("finance", {"goalId": GOAL}), ("power", {}), ("bank", {"goalId": None})):
        assert move(engine, name, quantity=1, amount=1_000, **sent).json["goalId"] == GOAL
        assert "goal_id" not in [line[1] for line in logged(engine, name)]
