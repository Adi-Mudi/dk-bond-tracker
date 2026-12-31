import json
import re
import sqlite3
from decimal import Decimal

import pytest
from backend.src.features.sync import storing
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.features.sync.service import SyncService
from backend.src.features.watchlist.own_values import UNRATED, written
from sources import ROOT
from stored import ISIN, d, rated, whole_bond, without_clock
from watchlist_help import NO_OWN, TYPED, money, tap

GOOD = rated("AA", "care", d(1))
GRADES = [
    "AAA",
    *(f"{one}{sign}" for one in ("AA", "A", "BBB", "BB", "B", "CCC", "CC", "C") for sign in ("+", "", "-")),
    "D",
]
LONGEST = {
    "company": "A" + "😀" * 119,
    "rating": "CCC-(CE)",
    "agency": "indiaRatings",
    "unrated": False,
    "couponPercent": 99.9999,
    "faceValue": money(1_000_000_000),
    "payoutCycle": "atMaturity",
    "issuerType": "corporate_bond",
    "listingStatus": "unlisted",
    "maturityDate": "2199-12-31",
    "noEndDate": False,
    "creditDay": 31,
    "secured": False,
}


def two_entries(engine, **own):
    engine.fetch(whole_bond("nsdl", GOOD))
    first = engine.saved(broker="Grip", ownValues=NO_OWN | own)
    return first, engine.saved(broker="Zerodha")


def own_of(engine):
    return [one["ownValues"] for one in engine.bonds().json["items"]]


def test_FEAT242_AC8_TC21_a_change_counts_for_every_watched_entry(engine):
    first, second = two_entries(engine, couponPercent=9.6)
    assert (first["couponPercent"], second["couponPercent"]) == (9.6, 9.6)
    changed = engine.change(first["id"], ownValues=NO_OWN | {"couponPercent": 9.7}).json
    assert (changed["couponPercent"], changed["fieldSources"]["couponPercent"]) == (9.7, "user")
    assert [one["couponPercent"] for one in own_of(engine)] == [9.7, 9.7]
    back = engine.change(second["id"], ownValues=NO_OWN).json
    assert (back["couponPercent"], back["fieldSources"]["couponPercent"]) == (9.5, "fetch")
    assert own_of(engine) == [None, None]


def test_FEAT242_AC8_TC22_a_bought_bond_keeps_its_own_values(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"couponPercent": 9.6})["id"]
    engine.buy(bond)
    answer = engine.change(bond, ownValues=NO_OWN | {"couponPercent": 9.7})
    assert (answer.status_code, answer.json["code"], answer.json["refusal"]["reason"]) == (
        409,
        "conflict",
        "inPortfolio",
    )
    with pytest.raises(sqlite3.IntegrityError, match="B7"):
        engine.phone.run("UPDATE bond_position SET own_values = ? WHERE id = ?", '{"coupon_percent":97000}', bond)
    assert engine.rows("SELECT own_values FROM bond_position") == [('{"coupon_percent":96000}',)]


def test_FEAT242_AC8_TC24_remove_takes_only_the_entry_of_its_broker(engine):
    first, second = two_entries(engine, couponPercent=9.6)
    before = engine.detail(second["id"]).json
    assert [one["broker"] for one in before.pop("brokers")] == ["Grip", "Zerodha"]
    assert engine.remove(first["id"]).status_code == 204
    after = engine.detail(second["id"]).json
    assert [one["broker"] for one in after.pop("brokers")] == ["Zerodha"]
    assert after == before
    assert engine.rows("SELECT count(*) FROM change_log WHERE bond_position_id = ?", first["id"]) == [(0,)]


@pytest.mark.parametrize(
    ("own", "field"),
    [
        ({"rating": "AA"}, "/ownValues/rating"),
        ({"agency": "care"}, "/ownValues/rating"),
        ({"rating": "AA", "agency": "care", "unrated": True}, "/ownValues/unrated"),
        ({"maturityDate": "2030-01-01", "noEndDate": True}, "/ownValues/noEndDate"),
        ({"maturityDate": "2030-02-30"}, "/ownValues/maturityDate"),
        ({"maturityDate": "1989-12-31"}, "/ownValues/maturityDate"),
        ({"maturityDate": "2200-01-01"}, "/ownValues/maturityDate"),
        ({"maturityDate": "2019-12-31"}, "/ownValues/maturityDate"),
        ({"couponPercent": 9.12345}, "/ownValues/couponPercent"),
        ({"couponPercent": 100.0001}, "/ownValues/couponPercent"),
        ({"couponPercent": -1}, "/ownValues/couponPercent"),
        ({"faceValue": {"amountMinor": 0, "currency": "INR"}}, "/ownValues/faceValue"),
        ({"faceValue": {"amountMinor": 100_000_000_001, "currency": "INR"}}, "/ownValues/faceValue"),
        ({"creditDay": 0}, "/ownValues/creditDay"),
        ({"creditDay": 32}, "/ownValues/creditDay"),
        ({"company": "x" * 121}, "/ownValues/company"),
        ({"payoutCycle": "weekly"}, "/ownValues/payoutCycle"),
        ({"rating": "AAA+", "agency": "care"}, "/ownValues/rating"),
        ({"rating": "D-", "agency": "care"}, "/ownValues/rating"),
        ({"rating": "AAAA", "agency": "care"}, "/ownValues/rating"),
        ({"rating": "AA(XX)", "agency": "care"}, "/ownValues/rating"),
        ({"rating": "AA\n", "agency": "care"}, "/ownValues/rating"),
        ({"rating": "D\n", "agency": "care"}, "/ownValues/rating"),
        ({"maturityDate": "2030-01-31\n"}, "/ownValues/maturityDate"),
    ],
)
def test_FEAT242_XC3_TC27_a_wrong_own_value_names_its_field_and_stores_nothing(engine, own, field):
    bond = engine.saved(whole_bond("nsdl", GOOD, start_on=d(1, 1, 2020)))["id"]
    before = engine.everything()
    answers = [engine.change(bond, ownValues=NO_OWN | own), engine.save(broker="Grip", ownValues=NO_OWN | own)]
    for answer in answers:
        assert answer.status_code == 400
        assert field in [one["field"] for one in answer.json["errors"]]
    assert engine.everything() == before


UNSEEN = ("\u200d", "\u200c \u200d", "\u3164", "\u2800\u115f\u1160\uffa0", "\u200b\u2060", "---", " . ")


@pytest.mark.parametrize("name", UNSEEN)
def test_FEAT242_XC3_TC27_a_name_without_a_letter_or_a_number_is_an_empty_box(engine, name):
    typed = NO_OWN | {one: value for own in TYPED.values() for one, value in own.items()}
    refused = engine.save(ownValues=typed | {"company": name})
    assert (refused.status_code, refused.json["refusal"]["missing"]) == (409, ["company"])
    assert engine.saved(ownValues=typed | {"company": "Example Limited"}, broker=name)["broker"] is None


@pytest.mark.parametrize("name", ["த", "7", "S&P", "क\u094d\u200dष Limited", "A\u200d"])
def test_FEAT242_XC3_TC27_a_name_with_one_letter_or_number_stays(engine, name):
    typed = NO_OWN | {one: value for own in TYPED.values() for one, value in own.items()}
    body = engine.saved(ownValues=typed | {"company": name}, broker=name)
    assert (body["company"], body["broker"]) == (name, name)


def test_FEAT242_AC5_TC14_the_values_on_the_limits_are_stored(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD, start_on=d(1, 1, 2020)))["id"]
    for name, value in (
        ("couponPercent", 0),
        ("couponPercent", 100),
        ("couponPercent", 0.0001),
        ("faceValue", {"amountMinor": 1, "currency": "INR"}),
        ("faceValue", {"amountMinor": 100_000_000_000, "currency": "INR"}),
        ("creditDay", 1),
        ("creditDay", 31),
        ("maturityDate", "2020-01-01"),
        ("maturityDate", "2199-12-31"),
        ("company", "x" * 120),
    ):
        answer = engine.change(bond, ownValues=NO_OWN | {name: value})
        assert (answer.status_code, answer.json["ownValues"][name]) == (200, value), name


def test_FEAT242_XC4_TC28_a_fact_beside_the_own_values_is_refused(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))["id"]
    before = engine.everything()
    assert engine.change(bond, couponPercent=9.7, ownValues=NO_OWN).status_code == 400
    assert engine.save(broker="Grip", couponPercent=9.7, ownValues=NO_OWN).status_code == 400
    assert engine.change(bond, ownValues={"couponPercent": 9.7}).status_code == 400
    assert engine.everything() == before


def test_FEAT242_XC9_TC34_every_change_is_logged_with_the_value_that_counted(engine):
    first, _ = two_entries(engine, couponPercent=9.6)
    engine.phone.now += engine.phone.step
    engine.change(first["id"], ownValues=NO_OWN | {"couponPercent": 9.7})
    engine.phone.now += engine.phone.step
    engine.change(first["id"], ownValues=NO_OWN)
    rows = engine.rows(
        "SELECT p.broker_name, c.old_value, c.new_value FROM change_log c JOIN bond_position p ON p.id = c.bond_position_id"
        " WHERE c.changed_field = 'coupon_percent' ORDER BY p.saved_at, p.broker_name, c.logged_at"
    )
    steps = [("95000", "96000"), ("96000", "97000"), ("97000", "95000")]
    assert sorted(rows) == sorted((broker, *step) for broker in ("Grip", "Zerodha") for step in steps)
    assert not re.search(r"9\.[67]|9[67]000", without_clock(engine.log_text()))


@pytest.mark.parametrize("back", [0, 3_600_000])
def test_FEAT242_XC9_TC40_a_clock_that_stands_still_or_goes_back_keeps_the_order(engine, back):
    bond = engine.saved(whole_bond("nsdl", GOOD))["id"]
    for value in (9.6, 9.7):
        engine.phone.now -= back * (storing.now() - storing.now()) if back == 0 else engine.phone.step * 60
        assert engine.change(bond, ownValues=NO_OWN | {"couponPercent": value}).status_code == 200
    times = engine.rows("SELECT logged_at, new_value FROM change_log WHERE changed_field = 'coupon_percent' ORDER BY 1")
    assert [value for _, value in times] == ["96000", "97000"]
    assert times[0][0] < times[1][0]


def test_FEAT242_AC8_TC41_the_longest_values_fit_and_come_back(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD, secured=True), ownValues=LONGEST)
    assert bond["ownValues"] == LONGEST
    assert engine.rows("SELECT length(own_values) <= 1000 FROM bond_position") == [(1,)]
    assert engine.detail(bond["id"]).json["bond"]["ownValues"] == LONGEST


def test_FEAT242_XC12_TC38_the_26_grades_and_unrated_are_stored(engine):
    shared = json.loads((ROOT / "contracts/shared-conventions.json").read_text(encoding="utf-8"))["$defs"]
    assert (len(GRADES), shared["RatingGrade"]["enum"]) == (26, GRADES)
    bond = engine.saved(whole_bond("nsdl", rated("AA(CE)", "care", d(1))))["id"]
    for grade in GRADES:
        answer = engine.change(bond, ownValues=NO_OWN | {"rating": grade, "agency": "care"}).json
        assert (answer["rating"], answer["unrated"], answer["fieldSources"]["rating"]) == (grade, False, "user")
    answer = engine.change(bond, ownValues=NO_OWN | {"unrated": True}).json
    assert (answer["rating"], answer["agency"], answer["unrated"]) == (None, None, True)


def test_FEAT242_AC3_TC8_the_value_of_the_website_is_no_own_value(engine):
    same = {
        "company": "Example Finance Limited",
        "rating": "AA",
        "agency": "care",
        "couponPercent": 9.5,
        "faceValue": money(100000),
        "payoutCycle": "monthly",
        "maturityDate": "2032-01-19",
        "creditDay": 19,
    }
    body = engine.saved(whole_bond("nsdl", GOOD, credit_day=19), ownValues=NO_OWN | same)
    assert body["ownValues"] is None
    body = engine.change(body["id"], ownValues=NO_OWN | same | {"couponPercent": 9.5001}).json
    assert body["ownValues"] == NO_OWN | {"couponPercent": 9.5001}


def test_FEAT242_AC4_TC51_a_later_fetch_keeps_the_own_value_and_never_sends_it(engine):
    engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"couponPercent": 9.6, "rating": "A", "agency": "icra"})
    again = engine.fetch(whole_bond("nsdl", GOOD, coupon_percent=Decimal("9.55"))).json
    assert (again["couponPercent"], again["rating"]) == (9.55, "AA")
    assert again["ownValues"] == NO_OWN | {"couponPercent": 9.6, "rating": "A", "agency": "icra"}
    [row] = engine.bonds().json["items"]
    assert (row["couponPercent"], row["rating"], row["agency"]) == (9.6, "A", "icra")


def test_FEAT242_AC8_TC52_a_second_save_without_own_values_keeps_them_and_with_them_replaces_them(engine):
    _, second = two_entries(engine, couponPercent=9.6)
    assert second["ownValues"]["couponPercent"] == 9.6
    third = engine.saved(broker="Wint", ownValues=NO_OWN | {"creditDay": 5})
    assert third["ownValues"] == NO_OWN | {"creditDay": 5}
    assert own_of(engine) == [NO_OWN | {"creditDay": 5}] * 3


def test_FEAT242_AC8_TC53_the_next_interest_date_follows_the_own_values(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD, credit_day=19))["id"]
    assert engine.detail(bond).json["facts"]["nextInterestDate"] == "2027-01-19"
    engine.change(bond, ownValues=NO_OWN | {"payoutCycle": "atMaturity"})
    assert engine.detail(bond).json["facts"]["nextInterestDate"] is None
    engine.change(bond, ownValues=NO_OWN | {"payoutCycle": "annual", "maturityDate": "2030-05-07", "creditDay": 7})
    assert engine.detail(bond).json["facts"]["nextInterestDate"] == "2027-05-07"


def test_FEAT242_XC11_TC36_no_end_date_of_the_owner_counts(engine):
    body = engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"noEndDate": True})
    assert (body["maturityDate"], body["noEndDate"], body["daysToMaturity"], body["status"]) == (
        None,
        True,
        None,
        "On-going",
    )
    assert body["ownValues"]["noEndDate"] is True
    assert written({"rating": {"grade": UNRATED, "agency": None}}) == '{"rating":{"agency":null,"grade":"unrated"}}'
    assert engine.rows("SELECT isin FROM bond_instrument") == [(ISIN,)]


def test_FEAT242_AC8_TC23_a_finished_bond_keeps_its_values_when_the_bond_is_watched_again(engine):
    old = engine.saved(whole_bond("nsdl", GOOD), ownValues=NO_OWN | {"couponPercent": 9.6})["id"]
    engine.buy(old)
    engine.finish(old)
    new = engine.saved(ownValues=NO_OWN | {"couponPercent": 9.8})
    assert new["couponPercent"] == 9.8
    values = dict(engine.rows("SELECT id, own_values FROM bond_position"))
    assert values == {old: '{"coupon_percent":96000}', new["id"]: '{"coupon_percent":98000}'}
    assert engine.remove(new["id"]).status_code == 204
    assert engine.rows("SELECT id FROM bond_position") == [(old,)]
    assert engine.rows("SELECT count(*) FROM bond_instrument") == [(1,)]


def test_FEAT242_XC1_TC25_without_the_nonce_nothing_changes(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD))["id"]
    before = engine.everything()
    key = {"Idempotency-Key": tap(4)}
    client = engine.app.test_client()
    sent = {"ownValues": NO_OWN | {"couponPercent": 9.7}}
    assert client.patch(f"/bonds/{bond}", json=sent, headers=key).status_code == 401
    assert client.delete(f"/bonds/{bond}").status_code == 401
    assert client.get("/bonds?view=watching").status_code == 401
    assert engine.everything() == before


def test_FEAT242_XC5_TC29_no_website_is_told_an_own_value(engine, monkeypatch):
    asked = []
    real = SyncService.ask

    def ask(self, name, subject, deadline):
        asked.append(repr(subject))
        return real(self, name, subject, deadline)

    monkeypatch.setattr(SyncService, "ask", ask)
    own = NO_OWN | {"company": "Own Words Limited", "couponPercent": 9.6123}
    engine.websites()
    engine.saved(ownValues=own)
    kept = engine.rows("SELECT own_values FROM bond_position")
    engine.fetch(whole_bond("nsdl", GOOD))
    engine.websites(everyone=SourceFailed("layout_changed"))
    assert engine.fetch().status_code == 502
    assert engine.rows("SELECT own_values FROM bond_position") == kept
    assert asked
    assert not [one for one in asked if "Own Words" in one or "9.6123" in one]


FACT_OF_THE_WEBSITE = re.compile(
    r"\bb\.(?:issuer_type|listing_status|is_secured|face_value_minor|coupon_percent|payout_cycle|credit_day|maturity_on)\b"
    r"|\bc\.company_name\b"
)


def reads_past_the_view(folder):
    """Pages read a fact from v_bond_fact, so that no page can forget an own value."""
    files = [one for name in ("watchlist", "alerts") for one in sorted((folder / name).glob("*.py"))]
    return [one.name for one in files if FACT_OF_THE_WEBSITE.search(one.read_text(encoding="utf-8"))]


def test_FEAT242_XC11_TC37_no_page_reads_a_fact_past_the_view(tmp_path):
    assert reads_past_the_view(ROOT / "apps/backend/src/features") == []
    planted = tmp_path / "watchlist/repository.py"
    planted.parent.mkdir()
    planted.write_text('SQL = "SELECT b.coupon_percent FROM bond_instrument b"\n', encoding="utf-8")
    assert reads_past_the_view(tmp_path) == ["repository.py"]


def test_FEAT011_AC2_TC38_a_second_broker_without_own_values_takes_them_away(engine):
    engine.saved(whole_bond("nsdl", GOOD), broker="Grip", ownValues=NO_OWN | {"couponPercent": 9.6})
    assert engine.save(broker="Wint", ownValues=NO_OWN).status_code == 201
    assert [(one["ownValues"] or {}).get("couponPercent") for one in engine.bonds().json["items"]] == [None, None]
