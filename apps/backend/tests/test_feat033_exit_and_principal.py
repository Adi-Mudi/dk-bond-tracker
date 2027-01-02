"""Where an early exit stands, and how much principal a bond still has (FEAT-098): the findings of the independent check."""

import pytest
from backend.src.features.portfolio.money import Payout, parts
from move_help import got, move
from portfolio_engine import GOAL, buy, detail, portfolio, rupees
from portfolio_help import d
from watchlist_help import money

TWELVE_PERCENT = '{"coupon_percent":120000}'
QUARTERLY = '{"coupon_percent":120000,"credit_day":12,"payout_cycle":"quarterly","maturity_on":"2029-02-12"}'
ON_THE_12TH = '{"coupon_percent":120000,"credit_day":12}'


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def pay(engine, name, month, amount, kind=None, **more):
    body = {"month": month, "amount": money(amount), "remarksChip": "onTime", "paymentType": kind} | more
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond[name]}/payments", body)


def sell(engine, name, month, on="2026-12-20", proceeds=9_900):
    body = {"month": month, "paymentType": "earlyExit", "exitDate": on, "liquidationProceeds": money(proceeds)}
    body |= {"exitReasonChip": "secondaryMarketSale", "exitRemark": "sold"}
    return engine.ask("createPayment", "POST", f"/bonds/{engine.bond[name]}/payments", body)


def states(engine, name):
    return {one["month"]: one["state"] for one in detail(engine, name).json["payouts"]}


@pytest.fixture
def bought(engine):
    """10 x 1,000 rupees at 12 percent a month, bought on 15 August: September and October came, the next two are due."""
    buy(engine, "finance", "2026-08-15", 10, TWELVE_PERCENT)
    engine.phone.run("UPDATE bond_position SET goal_id = ? WHERE id = ?", GOAL, engine.bond["finance"])
    for month in ("2026-09", "2026-10"):
        assert pay(engine, "finance", month, 90).status_code == 201
    assert list(states(engine, "finance").items())[:4] == [
        ("2026-09", "paid"), ("2026-10", "paid"), ("2026-11", "due"), ("2026-12", "due"),
    ]  # fmt: skip
    return engine


@pytest.mark.parametrize("tapped", ["2026-09", "2026-10", "2026-11", "2026-12", "2027-01"])
def test_FEAT098_TC71_an_exit_never_takes_the_place_of_a_due_payout(bought, tapped):
    """The exit goes past the month of its own day, and the two payouts that were due before it can still be saved."""
    answer = sell(bought, "finance", tapped)
    assert (answer.status_code, answer.json["month"], answer.json["exitDate"]) == (201, "2027-01", "2026-12-20")
    assert states(bought, "finance") == {
        "2026-09": "paid", "2026-10": "paid", "2026-11": "due", "2026-12": "due", "2027-01": "paid",
    }  # fmt: skip
    for month in ("2026-11", "2026-12"):
        assert pay(bought, "finance", month, 90).status_code == 201
    assert pay(bought, "finance", "2027-02", 90).status_code == 409
    told = detail(bought, "finance").json
    assert (told["bond"]["status"], told["payoutCounts"]["due"]) == ("Matured", 0)
    assert rupees(told["returnsOverview"]["received"]) == 4 * 90 + 9_900


def test_FEAT098_TC71_the_exit_in_the_matrix_the_goal_and_the_return(bought):
    def shown(name):
        rows = bought.ask("getCashflowMatrix", "GET", "/portfolio/cashflow").json["rows"]
        row = next(one for one in rows if one["bondId"] == bought.bond["finance"])
        return row["lastMonth"] if name == "lastMonth" else {one["month"]: one["kind"] for one in row["cells"]}

    def goal():
        return rupees(bought.ask("getGoals", "GET", "/goals").json["items"][0]["savedAmount"])

    saved_before, returned = goal(), "SELECT cycle_number FROM monthly_payment WHERE payment_type = 'earlyExit'"
    sell(bought, "finance", "2026-11")
    cells = shown("cells")
    assert [cells[month] for month in ("2026-10", "2026-11", "2026-12", "2027-01", "2027-02")] == [
        "paid", "due", "due", "matured", "none",
    ]  # fmt: skip
    assert (shown("lastMonth"), goal()) == ("2027-01", saved_before)
    assert bought.rows(returned) == [(5,)]  # that of January, in whose place it stands
    early = detail(bought, "finance").json["returnsOverview"]["xirrPercent"]
    for month in ("2026-11", "2026-12"):
        pay(bought, "finance", month, 90)
    assert goal() == saved_before + 180
    assert detail(bought, "finance").json["returnsOverview"]["xirrPercent"] > early


@pytest.mark.parametrize(
    ("on", "tapped", "stands"),
    [
        ("2026-12-15", "2026-12", "2027-01"),  # a payout of the day itself came before the sale
        ("2026-12-14", "2026-12", "2026-12"),  # this payout is not planned any more
        ("2026-12-14", "2026-11", "2026-12"),
        ("2026-11-14", "2026-11", "2026-11"),
    ],
)
def test_FEAT098_TC72_the_day_of_the_exit_says_which_due_month_is_free(bought, on, tapped, stands):
    assert sell(bought, "finance", tapped, on).json["month"] == stands
    due = [month for month, state in states(bought, "finance").items() if state == "due"]
    assert due == [month for month in ("2026-11", "2026-12") if f"{month}-15" <= on]


def test_FEAT098_TC72_a_payout_of_today_is_not_lost(bought):
    """It is not due before tomorrow, and then it can be saved."""
    bought.phone.now = bought.phone.now.replace(day=15)
    assert sell(bought, "finance", "2026-12", "2026-12-15").json["month"] == "2027-01"
    assert states(bought, "finance")["2026-12"] == "scheduled"
    bought.phone.now = bought.phone.now.replace(day=16)
    assert pay(bought, "finance", "2026-12", 90).status_code == 201


def test_FEAT098_TC73_all_payments_together_never_bring_more_principal_than_the_bond_has(engine):
    buy(engine, "finance", "2026-08-15", 10, TWELVE_PERCENT)
    assert pay(engine, "finance", "2026-09", 6_000, "principalOnly").status_code == 201
    for amount, kind in ((4_000.01, "principalOnly"), (4_090.01, "interestPlusPrincipal")):
        before = engine.everything()
        answer = pay(engine, "finance", "2026-10", amount, kind)
        assert (answer.status_code, [one["field"] for one in answer.json["errors"]]) == (422, ["/amount"])
        assert engine.everything() == before
    assert pay(engine, "finance", "2026-10", 1_090, "interestPlusPrincipal").status_code == 201
    assert pay(engine, "finance", "2026-11", 3_000, "principalOnly").status_code == 201
    assert pay(engine, "finance", "2026-12", 0.01, "principalOnly").status_code == 422


@pytest.mark.parametrize(
    ("came", "amount", "principal", "tds"),
    [(20_000, 30_945, 30_000, 105), (50_000, 945, 0, 105), (49_999.99, 945.01, 0.01, 105)],
)
def test_FEAT098_TC74_a_maturity_after_principal_came_back(engine, came, amount, principal, tds):
    """Example Cement: 50,000 rupees and 1,050 of interest. What is left comes with the last payout and ends the bond."""
    for month in ("2026-12", "2027-02"):
        before = detail(engine, "cement").json["payouts"][-1]
        assert rupees(before["scheduledPrincipal"]) == (50_000 if month == "2026-12" else round(50_000 - came, 2))
        if month == "2026-12":
            assert pay(engine, "cement", month, came, "principalOnly").status_code == 201
    assert pay(engine, "cement", "2027-02", amount, "interestAfterTds").status_code == 422
    body = pay(engine, "cement", "2027-02", amount).json
    assert body["paymentType"] == "maturityRedemption"
    assert (rupees(body["principal"]), rupees(body["tds"]), rupees(body["interest"])) == (principal, tds, 1_050)
    assert detail(engine, "cement").json["bond"]["status"] == "Matured"


def test_FEAT098_TC74_the_last_payout_of_nothing_but_interest():
    last = Payout(7, d("2027-02-20"), 1_050_00, 105_00, 0, is_last=True)
    assert parts("interestAfterTds", 945_00, True, last, 0) == "onlyMaturity"
    assert parts("maturityRedemption", 945_00, True, last, 0).principal_minor == 0


def test_FEAT098_TC75_a_bond_that_is_finished_already_says_so(engine):
    """The guard of a second final payment has its own words; a later month is refused for another reason."""
    assert sell(engine, "housing", "2027-01").status_code == 201
    again = sell(engine, "housing", "2027-02")
    redeemed = pay(engine, "housing", "2026-12", 100_720, "maturityRedemption")
    later = pay(engine, "housing", "2027-02", 720)
    for answer in (again, redeemed):
        assert (answer.status_code, answer.json["detail"]) == (409, "This bond is finished already.")
    assert later.json["detail"] == "This bond is finished. Only an older payout that is still due can be saved."


@pytest.mark.parametrize("turned", [False, True])
def test_FEAT033_TC96_the_old_payouts_bring_no_more_principal_than_the_bond_has(engine, turned):
    parts_of_it = [got("2026-01", 6_000, "principalOnly"), got("2026-02", 4_000.01, "principalOnly")]
    listed = parts_of_it[::-1] if turned else parts_of_it
    before = engine.everything()
    answer = move(engine, "finance", quantity=10, amount=10_000, payouts=listed)
    assert (answer.status_code, [one["field"] for one in answer.json["errors"]]) == (
        422, [f"/payouts/{0 if turned else 1}/amount"],
    )  # fmt: skip
    assert engine.everything() == before


def test_FEAT033_TC96_a_bond_that_gave_a_part_back_before(engine):
    """Example Power, with its end in the past: 400 rupees came a year before the rest."""
    engine.phone.now = engine.phone.now.replace(year=2027, month=3, day=10)
    listed = [got("2027-02", 672.90, "maturityRedemption"), got("2026-02", 472.90, "interestPlusPrincipal")]
    answer = move(engine, "power", quantity=1, amount=1_000, day="2026-01-10", payouts=listed)
    assert answer.status_code == 200, answer.json
    sql = "SELECT payout_month, principal_minor FROM monthly_payment WHERE holding_id = ? ORDER BY payout_month"
    assert engine.rows(sql, engine.bond["power"]) == [("2026-02", 400_00), ("2027-02", 600_00)]


def on_the_12th(engine, *came):
    """Example Finance pays 90 rupees on the 12th of each month; these payouts came on their day."""
    buy(engine, "finance", "2026-08-20", 10, ON_THE_12TH)
    for month in ("2026-09", "2026-10", *came):
        assert pay(engine, "finance", month, 90).status_code == 201


def shown(block):
    return block["label"], block["date"], rupees(block["amount"])


def on_the_cards(engine, **query):
    """Every held bond in the order of the list, with the payout of its card."""
    body = engine.ask("getBonds", "GET", "/bonds", query={"view": "holding"} | query).json
    return {one["id"]: shown(one["payoutBlock"]) for one in body["items"]}


@pytest.mark.parametrize(
    ("came", "sold_on", "month"),
    [
        ((), "2026-11-05", "2026-11"),  # planned on 12 November
        (("2026-11",), "2026-11-20", "2026-12"),  # the next free month, planned on 12 December
        (("2026-11",), "2026-11-12", "2026-12"),  # sold on the day of a payout, which came too
    ],
)
def test_FEAT098_TC80_a_sold_bond_shows_the_day_and_the_proceeds_of_its_sale(engine, came, sold_on, month):
    on_the_12th(engine, *came)
    planned = {one["month"]: one["date"] for one in detail(engine, "finance").json["payouts"]}
    assert planned[month] == f"{month}-12" > sold_on
    assert sell(engine, "finance", sold_on[:7], sold_on).json["month"] == month
    page, sale = detail(engine, "finance").json, (sold_on, 9_900)
    assert on_the_cards(engine)[engine.bond["finance"]] == ("last", *sale)
    assert shown(page["bond"]["payoutBlock"]) == ("last", *sale)
    assert [(one["date"], rupees(one["amount"])) for one in page["payouts"] if one["month"] == month] == [sale]


def test_FEAT098_TC80_a_payout_of_the_day_of_the_sale_is_missed_until_it_is_saved(engine):
    on_the_12th(engine)
    assert sell(engine, "finance", "2026-11", "2026-11-12").json["month"] == "2026-12"
    assert on_the_cards(engine)[engine.bond["finance"]] == ("missed", "2026-11-12", 90)
    assert pay(engine, "finance", "2026-11", 90).status_code == 201
    assert on_the_cards(engine)[engine.bond["finance"]] == ("last", "2026-11-12", 9_900)


@pytest.mark.parametrize(("sold_on", "first"), [("2026-11-05", "finance"), ("2026-11-11", "steel")])
def test_FEAT088_TC96_finished_bonds_stand_in_the_order_of_the_day_on_their_cards(engine, sold_on, first):
    """Example Steel ended on 10 November. The planned day, 12 November, would put Example Finance behind it both times."""
    on_the_12th(engine)
    assert sell(engine, "finance", "2026-11", sold_on).status_code == 201
    cards = on_the_cards(engine, status="Matured")
    wanted = [
        (engine.bond["finance"], ("last", sold_on, 9_900)),
        (engine.bond["steel"], ("last", "2026-11-10", 30_180)),
    ]
    assert list(cards.items()) == (wanted if first == "finance" else wanted[::-1])


def sold_after_an_early_payout(engine, sold_on):
    """The payout of 12 November came on 3 November, before the sale; December has no payout of its own."""
    buy(engine, "finance", "2026-08-10", 10, QUARTERLY)
    assert pay(engine, "finance", "2026-08", 270).status_code == 201
    assert pay(engine, "finance", "2026-11", 270, creditDate="2026-11-03").status_code == 201
    assert sell(engine, "finance", "2026-11", sold_on).json["month"] == "2026-12"


def test_FEAT098_TC81_the_sale_is_the_last_payout_also_after_a_payout_that_came_early(engine):
    sold_after_an_early_payout(engine, "2026-11-05")
    told = detail(engine, "finance").json
    assert on_the_cards(engine)[engine.bond["finance"]] == ("last", "2026-11-05", 9_900)
    assert shown(told["bond"]["payoutBlock"]) == ("last", "2026-11-05", 9_900)
    assert [(one["date"], rupees(one["amount"])) for one in told["payouts"]] == [
        ("2026-08-12", 270), ("2026-11-03", 270), ("2026-11-05", 9_900),
    ]  # fmt: skip
    newest_first = [("2026-12", 9_900), ("2026-11", 270), ("2026-08", 270)]
    for name in ("recentReceipts", "paymentsMiniLedger"):
        assert [(one["month"], rupees(one["amount"])) for one in told[name]] == newest_first
    assert [one["status"] for one in told["paymentsMiniLedger"]] == ["current", "paid", "paid"]


def test_FEAT098_TC81_a_bond_sold_on_its_payout_day_shows_the_sale_on_this_day_already(engine):
    """The payout of today is not missed before tomorrow (PF-H3: a finished bond has no next payout)."""
    engine.phone.now = engine.phone.now.replace(month=11, day=12)
    on_the_12th(engine)
    assert sell(engine, "finance", "2026-11", "2026-11-12").json["month"] == "2026-12"
    assert on_the_cards(engine)[engine.bond["finance"]] == ("last", "2026-11-12", 9_900)
    engine.phone.now = engine.phone.now.replace(day=13)
    assert on_the_cards(engine)[engine.bond["finance"]] == ("missed", "2026-11-12", 90)


def test_FEAT088_TC98_the_order_of_the_list_follows_the_sale_and_not_the_early_payout(engine):
    """Example Steel ended on 10 November, after the early payout and before the sale."""
    sold_after_an_early_payout(engine, "2026-11-11")
    cards = on_the_cards(engine, status="Matured")
    assert [(row, block[1]) for row, block in cards.items()] == [
        (engine.bond["steel"], "2026-11-10"), (engine.bond["finance"], "2026-11-11"),
    ]  # fmt: skip


def test_FEAT095_TC27_the_payout_table_offers_the_year_in_which_a_sale_stands(engine):
    """Sold on 20 December 2030 after the payout of that month: the sale stands in January 2031, a month without a payout."""
    engine.phone.now = engine.phone.now.replace(year=2030)
    buy(engine, "finance", "2030-08-10", 10, QUARTERLY.replace("2029", "2032"))
    assert pay(engine, "finance", "2030-12", 5, "grossInterest").status_code == 201
    assert sell(engine, "finance", "2030-12", "2030-12-20").json["month"] == "2031-01"
    years = engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow").json["years"]
    assert years[-1] == "2031"
