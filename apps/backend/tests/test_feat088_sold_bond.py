"""The card, the list and the page of a bond that was sold: its last payout is the sale (FEAT-088, PF-H3, PG-46)."""

import pytest
from portfolio_engine import at, buy, detail, portfolio, rupees
from test_feat088_engine import held
from watchlist_help import money


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """Example Finance pays 72 rupees on the 12th of each month; September and October came."""
    with portfolio(tmp_path, monkeypatch) as one:
        buy(one, "finance", "2026-08-20", 10, '{"coupon_percent":96000,"credit_day":12}')
        for month in ("2026-09", "2026-10"):
            assert pay(one, month, f"{month}-12").status_code == 201
        yield one


def names(engine):
    of = {row: name for name, row in engine.bond.items()}
    return [of[one["id"]] for one in held(engine, status="Matured")["items"]]


def pay(engine, month, on, name="finance"):
    body = {"month": month, "amount": money(72), "remarksChip": "onTime", "creditDate": on}
    body["paymentType"] = "interestAfterTds"
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond[name]}/payments", body)


def sell(engine, month, on, name="finance"):
    body = {"month": month, "paymentType": "earlyExit", "exitDate": on, "liquidationProceeds": money(9_900)}
    body |= {"exitReasonChip": "secondaryMarketSale", "exitRemark": "sold"}
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond[name]}/payments", body)


def block(one):
    found = one["payoutBlock"]
    return found["label"], found["date"], rupees(found["amount"])


@pytest.mark.parametrize(
    ("days", "stands"),
    [
        # sold before the planned day: the sale stands in the next free month
        (("2026-11-06", "2026-11-03", "2026-11-05", "2026-11"), "2026-12"),
        (("2026-11-20", "2026-11-03", "2026-11-05", "2027-03"), "2027-03"),
        (("2026-11-20", "2026-11-12", "2026-11-12", "2026-11"), "2026-12"),  # on the day of the payout
        (("2026-11-20", "2026-11-12", "2026-11-12", "2026-12"), "2026-12"),
        (("2026-11-20", "2026-11-16", "2026-11-13", "2026-11"), "2026-12"),  # the payout came after the sale
        (("2026-10-31", "2026-10-29", "2026-10-30", "2026-10"), "2026-12"),  # the payout of November came in October
    ],
)
def test_FEAT088_TC96_the_last_payout_of_a_sold_bond_is_the_sale(engine, days, stands):
    today, credited, sold, tapped = days
    engine.phone.now = at(today)
    assert pay(engine, "2026-11", credited).status_code == 201
    answer = sell(engine, tapped, sold)
    assert (answer.status_code, answer.json.get("month")) == (201, stands), answer.json
    page, body = detail(engine, "finance").json, held(engine)
    (card,) = [one for one in body["items"] if one["id"] == engine.bond["finance"]]
    assert block(page["bond"]) == block(card) == ("last", sold, 9_900)
    assert (page["payouts"][-1]["month"], page["payouts"][-1]["date"]) == (stands, sold)
    assert [one["month"] for one in page["recentReceipts"]] == [stands, "2026-11", "2026-10"]
    assert [one["month"] for one in page["paymentsMiniLedger"]] == [stands, "2026-11", "2026-10", "2026-09"]
    assert (page["bond"]["status"], page["payoutCounts"]["paid"], page["payoutCounts"]["due"]) == ("Matured", 4, 0)


@pytest.mark.parametrize(
    ("credited", "sold", "tapped", "stands"),
    [
        ("2026-12-03", "2026-12-05", "2026-12", "2027-01"),
        ("2026-12-03", "2026-12-05", "2026-10", "2026-10"),
        ("2026-12-12", "2026-12-12", "2026-12", "2027-01"),
        ("2026-12-12", "2026-12-12", "2026-10", "2026-10"),
    ],
)
def test_FEAT088_TC96_the_sale_in_a_month_without_a_planned_payout(engine, credited, sold, tapped, stands):
    """Example Power pays each quarter: nothing is planned in the month of the sale, and the payout of 12 December came."""
    buy(engine, "power", "2026-08-20", 10, '{"payout_cycle":"quarterly","credit_day":12,"maturity_on":"2029-03-31"}')
    for month, on in (("2026-09", "2026-09-12"), ("2026-12", credited)):
        assert pay(engine, month, on, "power").status_code == 201
    assert sell(engine, tapped, sold, "power").json["month"] == stands
    page = detail(engine, "power").json
    (card,) = [one for one in held(engine)["items"] if one["id"] == engine.bond["power"]]
    assert block(page["bond"]) == block(card) == ("last", sold, 9_900)
    assert [one["month"] for one in page["payouts"]] == ["2026-09", "2026-12", stands]
    assert [one["month"] for one in page["paymentsMiniLedger"]] == [stands, "2026-12", "2026-09"]


@pytest.mark.parametrize(
    ("sold", "order"), [("2026-11-05", ["finance", "steel"]), ("2026-11-11", ["steel", "finance"])]
)
def test_FEAT088_TC97_the_list_is_ordered_by_the_day_of_the_sale(engine, sold, order):
    """Example Steel came back on 10 November: a bond sold on the 5th stands before it, one sold on the 11th behind it."""
    engine.phone.now = at("2026-11-20")
    pay(engine, "2026-11", "2026-11-03")
    sell(engine, "2026-11", sold)
    assert names(engine) == order
    rows = engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow").json["rows"]
    assert [one["bondId"] for one in rows][-2:] == [engine.bond[name] for name in order]


def test_FEAT088_TC98_a_missed_payout_comes_before_the_sale(engine):
    """The card shows the first missed payout, also of a sold bond; when it is saved, the card shows the sale."""
    engine.phone.now = at("2026-12-28")
    buy(engine, "power", "2026-08-20", 10, '{"payout_cycle":"monthly","coupon_percent":96000,"credit_day":12}')
    assert sell(engine, "2026-12", "2026-11-15", "power").status_code == 201
    for month, left in (("2026-09", 3), ("2026-10", 2), ("2026-11", 1)):
        told = detail(engine, "power").json["bond"]
        assert (told["status"], block(told), told["payoutsDue"]) == ("Matured", ("missed", f"{month}-12", 72), left)
        assert pay(engine, month, f"{month}-12", "power").status_code == 201
    told = detail(engine, "power").json["bond"]
    assert (block(told), told["payoutsDue"]) == (("last", "2026-11-15", 9_900), 0)


def test_FEAT088_TC98_a_missed_payout_comes_before_the_maturity(engine):
    engine.phone.now = at("2026-12-28")
    terms = '{"payout_cycle":"monthly","coupon_percent":96000,"credit_day":12,"maturity_on":"2026-11-12"}'
    buy(engine, "power", "2026-09-20", 10, terms)
    body = {"month": "2026-11", "amount": money(10_072), "remarksChip": "onTime", "creditDate": "2026-11-14"}
    path = f"/bonds/{engine.bond['power']}/payments"
    body["paymentType"] = "maturityRedemption"
    assert engine.ask("createPayment", "POST", path, body).status_code == 201
    assert block(detail(engine, "power").json["bond"]) == ("missed", "2026-10-12", 72)
    assert pay(engine, "2026-10", "2026-10-12", "power").status_code == 201
    assert block(detail(engine, "power").json["bond"]) == ("last", "2026-11-14", 10_072)


def test_FEAT095_TC27_the_years_reach_the_month_in_which_the_sale_stands(engine):
    """Sold on 20 December 2030 behind the payout of December: the sale stands in January 2031."""
    engine.phone.now = at("2030-12-28")
    buy(engine, "power", "2030-08-20", 10, '{"payout_cycle":"quarterly","credit_day":12,"maturity_on":"2031-06-30"}')
    assert sell(engine, "2030-12", "2030-12-20", "power").json["month"] == "2031-01"
    assert engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow").json["years"][-1] == "2031"


def test_FEAT098_TC84_no_exit_before_the_month_in_which_money_came(engine):
    """The payout of November came in October, so the sale can be in October too, but not in September."""
    engine.phone.now = at("2026-10-31")
    pay(engine, "2026-11", "2026-10-29")
    refused = sell(engine, "2026-12", "2026-09-30")
    assert (refused.status_code, [one["field"] for one in refused.json["errors"]]) == (422, ["/exitDate"])
    assert sell(engine, "2026-12", "2026-10-28").status_code == 201
