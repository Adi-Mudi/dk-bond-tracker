"""The payouts that the Move asks for (FEAT-030): the running engine with the ten example bonds."""

import pytest
from portfolio_engine import portfolio, rupees


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with portfolio(tmp_path, monkeypatch) as one:
        yield one


def planned(engine, name, **query):
    asked = {"purchaseDate": "2026-01-10", "quantity": 1, **query}
    path = f"/bonds/{engine.bond.get(name, 'nothing')}/planned-payouts"
    return engine.ask("getPlannedPayouts", "GET", path, query=asked)


@pytest.mark.parametrize(
    ("name", "number", "first", "net"),
    [
        ("finance", 12, "2026-01-15", 7.13),
        ("power", 1, "2026-02-27", 72.9),
        ("infra", 0, None, None),
        ("bank", 1, "2026-08-20", 7_875),
    ],
)
def test_FEAT088_TC13_the_payouts_since_the_purchase(engine, name, number, first, net):
    body = planned(engine, name).json
    assert (len(body["payouts"]), rupees(body["maximumAmount"])) == (number, 105_000)
    if number:
        one = body["payouts"][0]
        assert (one["cycleNumber"], one["date"], one["month"], rupees(one["net"])) == (1, first, first[:7], net)
        assert one["net"]["amountMinor"] == one["interest"]["amountMinor"] - one["tds"]["amountMinor"]


def test_FEAT088_TC13_a_bond_that_ended_brings_its_principal(engine):
    (one,) = planned(engine, "old", quantity=10).json["payouts"]
    assert (one["date"], rupees(one["principal"]), rupees(one["net"])) == ("2026-11-30", 10_000, 10_810)


def test_FEAT088_TC14_quantity_and_day_of_the_form_count(engine):
    one = planned(engine, "finance", quantity=10, creditDay=31).json["payouts"][1]
    assert (one["date"], rupees(one["interest"])) == ("2026-02-28", 79.17)


def test_FEAT088_TC85_a_higher_limit_of_the_owner_counts(engine):
    engine.phone.run(
        "UPDATE bond_position SET limit_override_minor = 20000000, limit_override_acknowledged_at = 1 WHERE id = ?",
        engine.bond["finance"],
    )
    assert rupees(planned(engine, "finance").json["maximumAmount"]) == 205_000


def test_FEAT088_TC18_without_a_coupon_nothing_can_be_planned(engine):
    engine.phone.run("UPDATE bond_instrument SET coupon_percent = NULL")
    assert planned(engine, "finance").json["payouts"] == []


@pytest.mark.parametrize(
    ("query", "status", "field"),
    [
        ({"purchaseDate": "2026-12-31"}, 422, "query:/purchaseDate"),
        ({"purchaseDate": "2029-03-31"}, 422, "query:/purchaseDate"),
        ({"purchaseDate": "1970-01-01"}, 422, "query:/purchaseDate"),
        ({"purchaseDate": "2026-02-30"}, 400, "query:/purchaseDate"),
        ({"purchaseDate": "soon"}, 400, "query:/purchaseDate"),
        ({"quantity": 0}, 400, "query:/quantity"),
        ({"creditDay": 32}, 400, "query:/creditDay"),
    ],
)
def test_FEAT088_TC86_a_wrong_box_is_named(engine, query, status, field):
    answer = planned(engine, "finance", **query)
    assert (answer.status_code, [one["field"] for one in answer.json["errors"]]) == (status, [field])


def test_FEAT088_TC87_the_day_of_the_end_is_no_day_to_buy(engine):
    assert planned(engine, "old", purchaseDate="2026-11-29").status_code == 200
    assert planned(engine, "old", purchaseDate="2026-11-30").status_code == 422


@pytest.mark.parametrize("name", ["housing", "nobody"])
def test_FEAT088_TC88_only_a_bond_of_the_watchlist(engine, name):
    assert planned(engine, name).status_code == 404


def test_FEAT088_TC89_nothing_is_stored_and_no_website_is_asked(engine):
    before, downloads = engine.everything(), engine.phone.downloads
    planned(engine, "finance")
    assert (engine.everything(), engine.phone.downloads) == (before, downloads)
