"""The table of Payout Details: the running engine with the ten example bonds (FEAT-095)."""

import threading

import pytest
from portfolio_engine import buy, company_of, isin_of, portfolio, rupees


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def table(engine, **query):
    return engine.ask("getCashflowMatrix", "GET", "/portfolio/cashflow", query=query)


def row_of(body, name):
    return next(one for one in body["rows"] if one["isin"] == isin_of(name))


def cells(body, name):
    return {one["month"]: one for one in row_of(body, name)["cells"]}


def test_FEAT095_TC6_this_month_the_next_three_and_back_to_january(engine):
    body = table(engine).json
    assert body["cy"] == "2026"
    assert body["months"][:5] == ["2026-12", "2027-01", "2027-02", "2027-03", "2026-11"]
    assert (body["months"][-1], len(body["months"]), len(set(body["months"]))) == ("2026-01", 15, 15)
    december = body["totalInflow"][0]
    assert [rupees(december[name]) for name in ("amount", "tds", "due")] == [67.5, 7.5, 720]


def test_FEAT095_TC6_in_march_the_next_months_are_follow(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch, today="2027-03-02") as engine:
        body = table(engine).json
    assert body["months"] == ["2027-03", "2027-04", "2027-05", "2027-06", "2027-02", "2027-01"]


@pytest.mark.parametrize("year", ["2026", "2027"])
def test_FEAT095_TC18_every_total_is_the_sum_of_its_cells(engine, year):
    body = table(engine, cy=year).json
    assert [one["month"] for one in body["totalInflow"]] == body["months"]
    for place, total in enumerate(body["totalInflow"]):
        column = [one["cells"][place] for one in body["rows"]]
        assert {one["month"] for one in column} == {total["month"]}
        came = [one for one in column if one["kind"] in ("paid", "matured", "sched")]
        due = [one for one in column if one["kind"] == "due"]
        for name, of in (("amount", came), ("tds", came)):
            assert total[name]["amountMinor"] == sum(one[name]["amountMinor"] for one in of)
        assert total["due"]["amountMinor"] == sum(one["amount"]["amountMinor"] for one in due)


def test_FEAT095_TC18_another_year_has_january_to_december(engine):
    body = table(engine, cy="2027").json
    assert body["months"] == [f"2027-{month:02}" for month in range(1, 13)]
    assert [one["kind"] for one in row_of(body, "housing")["cells"]] == ["sched"] * 12
    assert cells(body, "cement")["2027-02"]["amount"]["amountMinor"] == 50_945_00


def test_FEAT095_TC7_every_kind_of_month(engine):
    body = table(engine).json
    housing, steel = cells(body, "housing"), cells(body, "steel")
    assert [housing[f"2026-{month}"]["kind"] for month in ("12", "11", "07")] == ["due", "paid", "none"]
    assert (housing["2027-01"]["kind"], steel["2026-11"]["kind"]) == ("sched", "matured")
    due = housing["2026-12"]
    assert (due["date"], due["cycleNumber"], due["paymentId"]) == ("2026-12-15", 5, None)
    assert [rupees(due[name]) for name in ("amount", "tds", "scheduledGross", "scheduledPrincipal", "expectedNet")] == [
        720,
        80,
        800,
        0,
        720,
    ]
    assert housing["2026-11"]["paymentId"]
    assert rupees(steel["2026-11"]["scheduledPrincipal"]) == 30_000


def test_FEAT095_TC7_a_payout_of_the_seller_counts_0(engine):
    buy(engine, "finance", "2026-11-20")
    answer = engine.ask(
        "createPayment", "POST", f"/bonds/{engine.bond['finance']}/payments", {"month": "2026-12", "notForMe": True}
    )
    assert answer.status_code == 201
    one = cells(table(engine).json, "finance")["2026-12"]
    assert (one["kind"], rupees(one["amount"]), rupees(one["tds"])) == ("notForMe", 0, 0)


def test_FEAT095_TC8_a_month_outside_of_the_time_of_the_owner_is_empty(engine):
    body = table(engine).json
    housing, steel = row_of(body, "housing"), row_of(body, "steel")
    assert (housing["purchaseDate"], housing["lastMonth"]) == ("2026-08-10", "2028-10")
    assert steel["lastMonth"] == "2026-11"
    empty = {name: None for name in cells(body, "housing")["2026-07"]} | {"month": "2026-07", "kind": "none"}
    assert cells(body, "housing")["2026-07"] == empty
    assert cells(body, "steel")["2026-12"] == empty | {"month": "2026-12"}


def test_FEAT095_TC1_the_rows_have_name_state_and_rating(engine):
    rows = table(engine).json["rows"]
    assert [one["isin"] for one in rows] == [
        isin_of(name) for name in ("housing", "energy", "cement", "roads", "steel")
    ]
    assert [one["bondId"] for one in rows] == [
        engine.bond[name] for name in ("housing", "energy", "cement", "roads", "steel")
    ]
    energy = rows[1]
    assert (energy["issuer"], energy["status"], energy["rating"]) == (company_of("energy"), "Danger", "A+")
    assert [one["ratingLowered"] for one in rows] == [False, True, False, False, False]


def test_FEAT095_TC2_the_years_go_from_the_first_purchase_to_the_last_payout(engine):
    buy(engine, "bank", "2022-05-01")
    buy(engine, "finance", "2026-06-01", own='{"maturity_on":"2033-03-31"}')
    assert table(engine).json["years"] == [str(year) for year in range(2022, 2034)]


def test_FEAT095_TC3_no_year_before_2024_and_none_after_2030(engine):
    assert table(engine).json["years"] == [str(year) for year in range(2024, 2031)]


def test_FEAT095_TC3_an_end_after_hundreds_of_years_gives_two_hundred(engine):
    buy(engine, "power", "1990-06-01", own='{"maturity_on":"2199-12-31"}')
    years = table(engine).json["years"]
    assert (years[0], years[-1], len(years)) == ("1990", "2189", 200)


def test_FEAT095_TC24_a_bond_without_an_end_has_no_last_month(engine):
    buy(engine, "bank", "2026-05-01")
    assert row_of(table(engine).json, "bank")["lastMonth"] is None


@pytest.mark.parametrize("headers", [{"X-DKBT-Nonce": ""}, {"X-DKBT-Nonce": "wrong"}])
def test_FEAT095_TC13_no_table_without_the_nonce(engine, headers):
    before = engine.everything()
    answer = engine.app.test_client().get("/portfolio/cashflow", headers=headers)
    assert (answer.status_code, "Example" in answer.text) == (401, False)
    assert engine.everything() == before


@pytest.mark.parametrize("year", ["1989", "2200", "20x6"])
def test_FEAT095_TC17_a_wrong_year_names_the_field_and_not_the_value(engine, year):
    answer = table(engine, cy=year)
    assert (answer.status_code, answer.json["code"]) == (400, "validationError")
    assert [one["field"] for one in answer.json["errors"]] == ["query:/cy"]
    assert year not in answer.text


def test_FEAT095_TC25_an_empty_portfolio_has_columns_and_no_row(engine, monkeypatch):
    monkeypatch.setattr("backend.src.features.portfolio.repository.holdings", lambda _: [])
    body = table(engine).json
    assert (body["rows"], len(body["months"]), body["years"][0]) == ([], 15, "2024")


def test_FEAT095_TC20_a_saved_payout_stands_in_the_table_at_once(engine):
    assert cells(table(engine).json, "housing")["2026-12"]["kind"] == "due"
    body = {"month": "2026-12", "amount": {"amountMinor": 72_000, "currency": "INR"}, "remarksChip": "onTime"}
    path = f"/bonds/{engine.bond['housing']}/payments"
    assert engine.ask("createPayment", "POST", path, body).status_code == 201
    told = table(engine).json
    assert cells(told, "housing")["2026-12"]["kind"] == "paid"
    assert [one["kind"] for row in told["rows"] for one in row["cells"]].count("due") == 0


def test_FEAT095_TC22_the_table_needs_no_internet(engine, monkeypatch):
    def trap(*_, **__):
        raise AssertionError("a connection to the outside")

    before = table(engine).json
    monkeypatch.setattr("socket.socket.connect", trap)
    engine.start()
    assert table(engine).json == before


def test_FEAT095_TC20_a_save_beside_the_table_never_gives_a_mix(engine):
    """Every total is the sum of its cells, also in the tables that are read while a payment is stored."""
    found, before = [], table(engine).json
    reader = threading.Thread(target=lambda: found.extend(table(engine).json for _ in range(40)))
    reader.start()
    body = {"month": "2026-12", "amount": {"amountMinor": 72_000, "currency": "INR"}, "remarksChip": "onTime"}
    path = f"/bonds/{engine.bond['housing']}/payments"
    assert engine.ask("createPayment", "POST", path, body).status_code == 201
    reader.join()
    after = table(engine).json
    assert (before != after, len(found)) == (True, 40)
    assert all(one in (before, after) for one in found)
