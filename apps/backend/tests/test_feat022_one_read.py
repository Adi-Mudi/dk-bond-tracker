"""The list with 100 bonds of every kind against one kept answer, made by the engine that read one bond at a time."""

import base64
import datetime as dt
import itertools
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from backend.src.features.sync import market_store, saved
from backend.src.features.sync.liquidity import Trade
from market_help import weekdays
from stored import INDIA, d, rated, whole_bond
from watchlist_help import NO_OWN, isin_of, money

KEPT = Path(__file__).parent / "fixtures/watchlist_100_bonds.json"
GOOD = rated("AA", "care", d(1))
NAMES = ("Zeta", "alpha", "Beta", "Gamma", "delta")
TRADED = (0, 2, 9, 20)
ASKED = (
    {},
    {"sort": "monthsLeft"},
    {"sort": "expectedYield"},
    {"sort": "company"},
    {"status": "Danger"},
    {"status": "Maturing"},
    {"status": "On-going"},
    {"status": "Matured"},
    {"q": "beta"},
    {"limit": 40},
)


def bond(number, *ratings, website="nsdl", **more):
    said = {
        "company": f"{NAMES[number % 5]} {number} Limited",
        "coupon_percent": Decimal(700 + number % 9 * 25) / 100,
        "maturity_on": d(19, number % 12 + 1, 2028 + number % 8),
        "start_on": d(1, 1, 2025) if number // 10 % 2 else None,
    }
    return whole_bond(website, *(ratings or (GOOD,)), isin=code(number), **(said | more))


def code(number):
    return isin_of(f"{number:04}")


def save(engine, number, *facts, **more):
    offered = 8 + number % 7 / 4
    return engine.saved(*facts, isin=code(number), **({"expectedYieldPercent": offered} | more))["id"]


def plain(engine, number):
    save(engine, number, bond(number))


def typed(engine, number):
    """No website knows it."""
    engine.answers.clear()
    save(engine, number)


def many_agencies(engine, number):
    first = bond(number, rated("AA", "crisil", d(1, 11)), rated("AA-", "care", d(2, 11)))
    save(engine, number, first, bond(number, rated("A+", "icra", d(3, 10)), website="nse"))


def lowered(engine, number):
    save(engine, number, bond(number, rated("AA", "care", d(1, 1)), rated("A", "care", d(1, 11)), website="nse"))


def old_rating(engine, number):
    """As the old app left it: its text, without a website and without a grade."""
    engine.fetch(replace(bond(number), ratings=()), isin=code(number))
    engine.phone.run(
        "INSERT INTO instrument_rating (id, bond_instrument_id, rating_agency, statement_kind, sent_grade, first_seen_at,"
        " last_seen_at) SELECT ?, id, 'care', 'valid', 'CARE AA-', 1, 1 FROM bond_instrument WHERE isin = ?",
        f"{number:0>26}",
        code(number),
    )
    save(engine, number)


def own_values(engine, number):
    own = NO_OWN | {"couponPercent": 8.1}
    save(engine, number, bond(number), ownValues=own, amount=money(1000 + number), qty=number, sourceNote="mine")


def two_brokers(engine, number):
    save(engine, number, bond(number), broker="Grip")
    save(engine, number, broker="Wint", expectedYieldPercent=10.5)


def changed(engine, number):
    row = save(engine, number, bond(number))
    engine.phone.now += dt.timedelta(hours=1)
    engine.fetch(bond(number, coupon_percent=Decimal("6.50")), isin=code(number))
    return row


def changed_and_seen(engine, number):
    row = changed(engine, number)
    engine.phone.now += dt.timedelta(minutes=1)
    assert engine.ask("markChangesSeen", "POST", f"/watch/bonds/{row}/seen").status_code == 204


def ending(engine, number):
    """No end date, soon, or a few days after the Save."""
    ends = (None, d(20, 2, 2027), d(28))[number // 10 % 3]
    save(engine, number, bond(number, maturity_on=ends, no_end_date=True if ends is None else None))


KINDS = (
    plain,
    typed,
    many_agencies,
    lowered,
    old_rating,
    own_values,
    two_brokers,
    changed,
    changed_and_seen,
    ending,
)


def trades(place, on):
    """How often a bond was traded goes in four steps, so every grade is there."""
    return {
        code(number): Trade(on, number + 1, 1000 * number, place + 1, 100_050 if number % 3 else None)
        for number in range(100)
        if place < TRADED[number % 4]
    }


@pytest.fixture
def hundred(engine):
    """100 watched bonds, one bought bond and one that was only looked up."""
    with engine.phone.database.write() as conn:
        for place, on in enumerate(weekdays(d(18), 30)):
            market_store.keep_day(conn, on, trades(place, on), engine.now_ms())
    for number in range(100):
        KINDS[number % 10](engine, number)
    engine.buy(save(engine, 100, bond(100)))
    engine.fetch(bond(101), isin=code(101))
    engine.phone.now = dt.datetime(2026, 12, 31, 12, tzinfo=INDIA)
    return engine


def pages(engine, asked):
    cursor = None
    while True:
        body = engine.bonds(**asked, **({"cursor": cursor} if cursor else {})).json
        yield body
        cursor = body["nextCursor"]
        if cursor is None:
            return


def whole_answer(engine):
    """Every page of every question, then every bond once; an id made by chance is told by its bond.

    The database takes the real time for `updatedAt`, so only TC-14 compares it."""
    names, bonds, lines = {}, {}, []
    for asked in ASKED:
        for body in pages(engine, asked):
            keys = []
            for one in body["items"]:
                key = f"{one['isin']} {one['broker']}"
                assert bonds.setdefault(key, one) == one
                names |= {one["id"]: f"id of {key}", one["companyKey"]: f"company of {one['isin']}"}
                keys.append(key)
            cursor = body["nextCursor"] and json.loads(base64.urlsafe_b64decode(body["nextCursor"]))
            lines.append({"asked": asked, **body, "items": keys, "nextCursor": cursor})
    lines += [bonds[key] | {"updatedAt": "real time"} for key in sorted(bonds)]
    text = "[\n" + ",\n".join(json.dumps(line, ensure_ascii=False, sort_keys=True) for line in lines) + "\n]\n"
    for made, name in names.items():
        text = text.replace(made, name)
    return text


def test_FEAT022_AC2_TC13_the_whole_answer_with_100_bonds_of_every_kind_stays(hundred):
    now = whole_answer(hundred)
    kept = KEPT.read_text(encoding="utf-8")
    other = [pair for pair in itertools.zip_longest(now.splitlines(), kept.splitlines()) if pair[0] != pair[1]]
    assert other[:2] == []
    assert now == kept


def test_FEAT022_AC2_TC14_each_bond_of_the_list_is_the_one_of_its_details(hundred):
    rows = [one for body in pages(hundred, {}) for one in body["items"]]
    assert len(rows) == 110, "ten bonds stand at two brokers"
    for one in rows:
        assert hundred.detail(one["id"]).json["bond"] == one
    assert {one["status"] for one in rows} == {"Danger", "Maturing", "On-going", "Matured"}
    assert {one["liquidityGrade"] for one in rows} == {"liquid", "active", "thin", "noTrades"}
    assert {one["hasNewDetails"] for one in rows} == {True, False}
    assert {one["noEndDate"] for one in rows} == {True, False}
    assert {code(100), code(101)}.isdisjoint(one["isin"] for one in rows)


def test_FEAT022_AC2_TC49_only_the_bonds_that_are_sent_are_worked_out_in_full(hundred, monkeypatch):
    full, work_out = [], saved.worked_out

    def noted(stored, moments, **more):
        full.append(stored.facts.isin)
        return work_out(stored, moments, **more)

    monkeypatch.setattr(saved, "worked_out", noted)
    for asked in ({"limit": 10}, {"limit": 10, "sort": "company"}, {"q": "beta"}, {"q": "no bond has this name"}):
        full.clear()
        body = hundred.bonds(**asked).json
        assert sorted(full) == sorted({one["isin"] for one in body["items"]}), asked
        assert body["counts"]["watching"] == 110
