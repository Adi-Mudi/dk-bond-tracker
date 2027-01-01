"""The held list and the page of a bond: the running engine with the ten example bonds (FEAT-088)."""

import datetime as dt
import json
import threading
import time

import pytest
from backend.src.features.portfolio import bond_schemas, ledger
from backend.src.features.portfolio.bond_schemas import months_between
from backend.src.features.portfolio.service import PortfolioService
from backend.src.features.sync.market import Market
from backend.src.shared import logging as log
from backend.src.shared.errors import ValidationFailed
from backend.src.shared.ids import new_id
from contract_help import CONTRACTS, answer_place, checker
from portfolio_engine import GOAL, buy, company_of, detail, isin_of, portfolio, rupees, website
from portfolio_help import BOUGHT, d
from stored import rated

HOUSING, CEMENT, ROADS, STEEL, ENERGY = BOUGHT
COUNTS = {"all": 10, "watching": 5, "danger": 0, "maturing": 1, "onGoing": 3, "matured": 1, "newDetails": 0}
NUMBERS = {  # state, reason, label, day, amount, due; received, percent, rest, xirr, interest of 12 months
    "housing": ("Danger", "missedPayout", "missed", "2026-12-15", 720, 1, 2_880, 2.88, 97_120, 7.72, 8_640),
    "cement": ("Maturing", None, "next", "2027-02-20", 50_945, 0, 5_670, 11.34, 44_330, 7.56, 945),
    "roads": ("On-going", None, "next", "2027-01-18", 67.5, 0, 135, 1.35, 9_865, 9.37, 810),
    "steel": ("Matured", None, "last", "2026-11-10", 30_180, 0, 31_980, 106.6, 0, 8.02, None),
    "energy": ("Danger", "ratingLowered", "next", "2027-03-25", 828, 0, 828, 4.14, 19_172, 5.68, 1_656),
}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def held(engine, **query):
    """What getBonds will answer for view=holding: the page of the Portfolio in the shape of the contract."""
    database = engine.phone.database
    service = PortfolioService(database, lambda *_: None, Market(database), lambda *_: None)
    with database.read() as conn:
        page = service.held_page(conn, query)
        assert service.held_counts(conn) == page.page.counts
    watched = {name: COUNTS[name] for name in ("watching", "danger", "maturing", "onGoing", "matured", "newDetails")}
    body = bond_schemas.held_page_body(page, "monthsLeft", watched | {"ratingLowered": 0})
    checker(CONTRACTS / "openapi.yaml", answer_place("getBonds", 200)).validate(body)
    return body


def names(body):
    of = {isin_of(name): name for name in NUMBERS}
    return [of[one["isin"]] for one in body["items"]]


def test_FEAT088_TC58_the_held_list_has_the_numbers_of_the_plan(engine):
    body = held(engine)
    assert names(body) == ["housing", "energy", "cement", "roads", "steel"]
    for one, name in zip(body["items"], names(body), strict=True):
        state, reason, label, day, amount, due, *_ = NUMBERS[name]
        bought, quantity, _ = BOUGHT[name]
        assert (one["status"], one["dangerReason"], one["payoutsDue"]) == (state, reason, due)
        assert one["payoutBlock"]["label"] == label
        assert (one["payoutBlock"]["date"], rupees(one["payoutBlock"]["amount"])) == (day, amount)
        assert (one["purchaseDate"], one["qty"], one["watchState"]) == (bought, quantity, "holding")
        assert (one["company"], one["missing"], one["hasNewDetails"]) == (company_of(name), [], False)
        assert one["ratingLowered"] == (name == "energy")
    assert [rupees(one["amount"]) for one in body["items"]] == [100_000, 20_000, 50_000, 10_000, 30_000]


def test_FEAT088_TC58_a_held_bond_shows_its_goal_broker_rating_and_plan(engine):
    of = dict(zip(names(held(engine)), held(engine)["items"], strict=True))
    assert (of["housing"]["goalId"], of["housing"]["goalName"]) == (GOAL, "Example Education")
    assert (of["roads"]["goalId"], of["roads"]["goalName"]) == (None, None)
    assert (of["housing"]["broker"], of["roads"]["brokerRef"]) == ("Zerodha-Kite", "1208160012345678")
    assert (of["energy"]["rating"], of["energy"]["agency"]) == ("A+", "care")
    assert (of["cement"]["payoutPlan"]["maturityDate"], of["cement"]["daysToMaturity"]) == ("2027-02-20", 52)
    assert of["steel"]["daysToMaturity"] < 0
    assert of["housing"]["fieldSources"] == {
        **dict.fromkeys(("amount", "expectedYieldPercent", "qty"), "user"),
        **dict.fromkeys(("couponPercent", "faceValue", "payoutCycle", "creditDay", "rating"), "fetch"),
    }


def test_FEAT088_TC58_the_counts_are_those_of_every_holding(engine):
    told = held(engine, status="Danger")["counts"]
    assert (told["all"], told["holding"], told["heldDanger"], told["heldOnGoing"]) == (2, 5, 2, 1)
    assert (told["activeAccruing"], told["maturingRedeemed"], told["watching"]) == (3, 2, 5)


@pytest.mark.parametrize(
    ("query", "found"),
    [
        ({"status": "Danger"}, ["housing", "energy"]),
        ({"status": "Matured"}, ["steel"]),
        ({"group": "allHoldings"}, ["housing", "energy", "cement", "roads", "steel"]),
        ({"group": "activeAccruing"}, ["housing", "energy", "roads"]),
        ({"group": "maturingRedeemed"}, ["cement", "steel"]),
        ({"q": " example CEM "}, ["cement"]),
        ({"q": isin_of("roads")[3:]}, ["roads"]),
        ({"q": "zerodha"}, ["housing"]),
        ({"q": "12081600"}, ["roads"]),
        ({"q": "education"}, ["housing"]),
        ({"q": "no such word"}, []),
        ({"q": "example", "status": "Danger", "group": "maturingRedeemed"}, []),
    ],
)
def test_FEAT088_TC7_search_and_filter(engine, query, found):
    body = held(engine, **query)
    assert (names(body), body["counts"]["all"]) == (found, len(found))


def test_FEAT088_TC58_the_pages_have_every_bond_once(engine):
    seen, cursor = [], {}
    for _ in range(3):
        body = held(engine, limit=2, **cursor)
        seen += names(body)
        cursor = {"cursor": body["nextCursor"]}
    assert seen == names(held(engine))
    assert cursor == {"cursor": None}


@pytest.mark.parametrize("change", [{"q": "x"}, {"status": "Danger"}, {"cursor": "no cursor"}, {"cursor": "W10="}])
def test_FEAT088_TC58_a_cursor_belongs_to_one_question(engine, change):
    first = held(engine, limit=2)["nextCursor"]
    with pytest.raises(ValidationFailed) as refused:
        held(engine, limit=2, **{"cursor": first, **change})
    assert refused.value.errors == [{"field": "query:/cursor", "message": "is no cursor of this list"}]


def test_FEAT088_TC58_an_empty_portfolio():
    page = ledger.page_of([], {})
    assert (page.rows, page.cursor, page.found, page.counts.holding) == ([], None, 0, 0)


@pytest.mark.parametrize("name", NUMBERS)
def test_FEAT088_TC58_the_page_of_a_bond_has_the_numbers_of_the_plan(engine, name):
    state, _, _, _, _, due, received, percent, rest, xirr, interest = NUMBERS[name]
    body = detail(engine, name).json
    told, counts = body["returnsOverview"], body["payoutCounts"]
    invested = BOUGHT[name][1] * 1_000
    assert (rupees(told["invested"]), rupees(told["received"])) == (invested, received)
    assert (told["percentReturned"], rupees(told["remaining"]), told["xirrPercent"]) == (percent, rest, xirr)
    assert (body["bond"]["status"], counts["due"], counts["notForMe"]) == (state, due, 0)
    coming = body["next12Months"]
    assert (rupees(coming["netInterest"]) if coming else None) == interest


def test_FEAT088_TC4_every_payout_of_housing(engine):
    body = detail(engine, "housing").json
    payouts, counts = body["payouts"], body["payoutCounts"]
    assert [one["state"] for one in payouts] == ["paid"] * 4 + ["due"] + ["scheduled"] * 22
    assert [one["cycleNumber"] for one in payouts] == list(range(1, 28))
    assert counts == {"paid": 4, "notForMe": 0, "due": 1, "scheduled": 22, "total": 27, "firstDueDate": "2026-12-15"}
    first, last = payouts[0], payouts[-1]
    assert (first["month"], first["date"], rupees(first["amount"]), rupees(first["tds"])) == (
        "2026-08",
        "2026-08-15",
        720,
        80,
    )
    assert first["paymentId"]
    assert payouts[4]["paymentId"] is None
    assert (last["date"], rupees(last["scheduledPrincipal"]), rupees(last["expectedNet"])) == (
        "2028-10-15",
        100_000,
        100_720,
    )
    assert {name: rupees(one) for name, one in body["eachPayout"].items()} == {"interest": 800, "tds": 80, "net": 720}
    assert body["nextPayout"]["date"] == "2027-01-15"
    assert body["next12Months"]["payouts"] == 12


def test_FEAT088_TC58_the_old_lists_of_the_page(engine):
    body = detail(engine, "housing").json
    assert [one["month"] for one in body["recentReceipts"]] == ["2026-11", "2026-10", "2026-09"]
    ledger_rows = body["paymentsMiniLedger"]
    assert [one["status"] for one in ledger_rows] == ["current", "paid", "paid", "paid"]
    assert ledger_rows[0]["month"] == "2026-11"


def test_FEAT088_TC58_the_goal_of_a_bond(engine):
    body = detail(engine, "housing").json["goal"]
    assert (body["id"], body["name"], body["status"]) == (GOAL, "Example Education", "active")
    assert body["savedAmount"]["amountMinor"] > 0
    assert body["health"]
    assert detail(engine, "cement").json["goal"] is None


def test_FEAT088_TC40_the_lowering_since_the_purchase(engine):
    told = detail(engine, "energy").json
    assert told["ratingSincePurchase"] == {
        "agency": "care",
        "agencyName": None,
        "from": "AA-",
        "to": "A+",
        "changedOn": "2026-11-05",
    }
    assert detail(engine, "housing").json["ratingSincePurchase"] is None


def test_FEAT088_TC40_the_other_agencies(engine):
    engine.phone.now += dt.timedelta(hours=1)
    ratings = (rated("A+", "care", d("2026-11-05")), rated("AA-", "icra", d("2026-11-20")))
    engine.fetch(website("energy", *ratings), isin=isin_of("energy"))
    body = detail(engine, "energy").json
    assert body["otherAgencies"] == [{"agency": "icra", "agencyName": None, "rating": "AA-"}]
    assert body["ratingAudit"] == {"state": "mismatch", "bondRating": "A+", "agencyRating": "AA-", "note": None}
    assert detail(engine, "housing").json["ratingAudit"]["state"] == "match"


def test_FEAT088_TC41_a_finished_bond_has_nothing_to_come(engine):
    body = detail(engine, "steel").json
    empty = ("nextPayout", "eachPayout", "next12Months")
    assert [body[name] for name in empty] == [None] * 3
    assert (body["payoutCounts"]["total"], body["payoutCounts"]["scheduled"]) == (None, 0)
    assert body["payouts"][-1]["date"] == "2026-11-10"


def test_FEAT088_TC18_a_bond_without_a_coupon_has_no_plan_and_no_guessed_number(engine):
    engine.phone.run("UPDATE bond_instrument SET coupon_percent = NULL WHERE isin = ?", isin_of("roads"))
    body = detail(engine, "roads").json
    assert [one["scheduledGross"] for one in body["payouts"]] == [None, None]
    assert [one["cycleNumber"] for one in body["payouts"]] == [None, None]
    assert (body["eachPayout"], body["next12Months"], body["nextPayout"]) == (None, None, None)
    assert body["payoutCounts"]["total"] is None
    assert body["bond"]["payoutBlock"]["label"] == "last"


def test_FEAT088_TC35_a_bond_without_a_payment_has_no_yearly_return(engine):
    engine.phone.run("DROP TRIGGER tr_monthly_payment_bd_b16")
    engine.phone.run("DELETE FROM monthly_payment WHERE holding_id = ?", engine.bond["roads"])
    told = detail(engine, "roads").json["returnsOverview"]
    assert (rupees(told["received"]), told["percentReturned"], told["xirrPercent"]) == (0, 0, None)


def test_FEAT088_TC75_own_values_of_the_owner_come_first(engine):
    own = '{"company_name":"Own Name","coupon_percent":120000,"rating":{"grade":"AA+","agency":"icra"}}'
    buy(engine, "finance", "2026-11-05", 10, own)
    body = detail(engine, "finance").json
    bond = body["bond"]
    assert (bond["company"], bond["couponPercent"], bond["rating"], bond["agency"]) == ("Own Name", 12, "AA+", "icra")
    assert (bond["fieldSources"]["rating"], bond["fieldSources"]["couponPercent"]) == ("user", "user")
    assert bond["ownValues"]["couponPercent"] == 12
    assert (body["facts"]["couponPercent"], body["facts"]["rating"]) == (9.5, "AA")  # what the websites say
    assert rupees(body["eachPayout"]["interest"]) == 100


@pytest.mark.parametrize("grade", ["AA+", "unrated"])
def test_FEAT088_TC76_own_end_and_own_rating(engine, grade):
    own = json.dumps({"maturity_on": "noEndDate", "rating": {"grade": grade, "agency": None}})
    buy(engine, "finance", "2026-11-05", 10, own)
    body = detail(engine, "finance").json
    bond = body["bond"]
    assert (bond["noEndDate"], bond["maturityDate"], bond["daysToMaturity"]) == (True, None, None)
    assert (bond["payoutPlan"]["noEndDate"], bond["ownValues"]["noEndDate"]) == (True, True)
    assert (bond["unrated"], body["payoutCounts"]["total"]) == (grade == "unrated", None)


@pytest.mark.parametrize("headers", [{"X-DKBT-Nonce": ""}, {"X-DKBT-Nonce": "wrong"}])
def test_FEAT088_TC53_no_answer_without_the_nonce(engine, headers):
    before = engine.everything()
    for path in (f"/bonds/{engine.bond['housing']}/detail", "/bonds"):
        answer = engine.app.test_client().get(path, headers=headers)
        assert answer.status_code == 401
        assert "Example" not in answer.text
    assert engine.everything() == before


@pytest.mark.parametrize("row", ["nothing", "0" * 26])
def test_FEAT088_TC53_an_unknown_bond(engine, row):
    answer = engine.ask("getBondDetail", "GET", f"/bonds/{row}/detail")
    assert answer.status_code == 404
    assert "SELECT" not in answer.text


def test_FEAT088_TC53_a_watched_bond_is_not_in_the_portfolio(engine):
    assert detail(engine, "finance").status_code == 404


def test_FEAT088_TC18_a_bond_that_no_website_was_asked_for_has_no_facts(engine):
    engine.phone.run("UPDATE bond_instrument SET last_fetched_at = NULL WHERE isin = ?", isin_of("roads"))
    assert detail(engine, "roads").json["facts"] is None
    told = detail(engine, "housing").json["facts"]
    assert (told["company"], told["source"], told["couponPercent"]) == (company_of("housing"), "nse", 9.6)


def test_FEAT088_TC19_the_credit_day_of_the_holding_comes_first(engine):
    buy(engine, "finance", "2026-10-20")
    engine.phone.run("UPDATE holding SET credit_day = 31 WHERE bond_position_id = ?", engine.bond["finance"])
    told = detail(engine, "finance").json
    assert [one["date"] for one in told["payouts"][:2]] == ["2026-10-31", "2026-11-30"]
    assert told["bond"]["fieldSources"]["creditDay"] == "user"


def test_FEAT088_TC18_a_bond_without_plan_and_payment_shows_no_payout(engine):
    buy(engine, "finance", "2026-10-20")
    engine.phone.run("UPDATE bond_instrument SET coupon_percent = NULL WHERE isin = ?", isin_of("finance"))
    (row,) = [one for one in held(engine)["items"] if one["id"] == engine.bond["finance"]]
    assert row["payoutBlock"] is None


@pytest.mark.parametrize(("end", "months"), [("2027-01-10", 24), ("2027-01-09", 23), ("2025-02-09", None)])
def test_FEAT088_TC77_the_whole_months_of_a_bond(end, months):
    assert months_between(d("2025-01-10"), d(end)) == months
    assert months_between(None, d(end)) is None


def test_FEAT088_TC62_a_save_beside_the_list_never_gives_a_mix(engine):
    found, before = [], held(engine)
    reader = threading.Thread(target=lambda: found.extend(held(engine) for _ in range(50)))
    reader.start()
    body = {"month": "2026-12", "amount": {"amountMinor": 72_000, "currency": "INR"}, "remarksChip": "onTime"}
    path = f"/bonds/{engine.bond['housing']}/payments"
    assert engine.ask("createPayment", "POST", path, body).status_code == 201
    reader.join()
    after = held(engine)
    assert (before != after, len(found)) == (True, 50)
    assert all(one in (before, after) for one in found)


def test_FEAT088_TC63_a_stop_during_the_list_stores_nothing(engine, monkeypatch):
    before, page_of = engine.everything(), ledger.page_of

    def stopped(*_):
        raise SystemExit

    monkeypatch.setattr(ledger, "page_of", stopped)
    with pytest.raises(SystemExit):
        held(engine)
    monkeypatch.setattr(ledger, "page_of", page_of)
    engine.start()
    assert engine.everything() == before
    assert len(held(engine)["items"]) == 5


@pytest.mark.parametrize(
    ("own", "website_day", "first"),
    [('{"credit_day":20}', 15, "2026-04-20"), (None, 15, "2026-04-15"), (None, None, "2026-04-01")],
)
def test_FEAT088_TC65_eight_open_payouts_of_the_old_app(engine, own, website_day, first):
    """An open row of the old app says nothing: the plan gives its payouts."""
    buy(engine, "finance", "2026-03-25", own=own)
    engine.phone.run("UPDATE bond_instrument SET credit_day = ? WHERE isin = ?", website_day, isin_of("finance"))
    for month in range(4, 12):
        engine.phone.run(
            "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type)"
            " VALUES (?, ?, ?, ?, 'interestAfterTds')",
            new_id(month),
            engine.bond["finance"],
            f"2026-{month:02}",
            month - 3,
        )
    payouts = detail(engine, "finance").json["payouts"]
    due = [one["month"] for one in payouts if one["state"] == "due"]
    assert (payouts[0]["date"], due[:8]) == (first, [f"2026-{month:02}" for month in range(4, 12)])


def test_FEAT088_TC66_the_saved_payments_page_by_page(engine):
    def payments(**query):
        return engine.ask("getPayments", "GET", f"/bonds/{engine.bond['housing']}/payments", query=query)

    first = payments(limit=3).json
    rest = payments(limit=3, cursor=first["nextCursor"]).json
    assert [one["month"] for one in first["items"] + rest["items"]] == ["2026-08", "2026-09", "2026-10", "2026-11"]
    assert (rest["nextCursor"], first["items"][1]["cycleNumber"]) == (None, 2)
    assert rupees(first["items"][0]["scheduledGross"]) == 800
    assert payments(cursor="wrong").status_code == 400
    assert engine.ask("getPayments", "GET", f"/bonds/{engine.bond['finance']}/payments").status_code == 404


def test_FEAT088_XC1_TC53_a_very_long_text_is_cleaned_for_the_log_at_once():
    began = time.perf_counter()
    told = log.clean("a.b@mail.com " + "x" * 40_000)
    assert (told[:4], time.perf_counter() - began < 2) == ("*** ", True)
