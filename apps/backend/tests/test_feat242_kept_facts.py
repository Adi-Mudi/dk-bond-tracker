"""What was worked out of a bond is kept for the list, and no list ever shows an old value (FEAT-242 XC-32)."""

import datetime as dt
import threading
from dataclasses import replace
from decimal import Decimal

import pytest
from backend.src.features.sync import kept, market_store, storing
from backend.src.features.sync.kept import Kept
from backend.src.features.sync.liquidity import Trade
from market_help import weekdays
from stored import INDIA, d, rated
from test_feat022_one_read import (
    ASKED,
    GOOD,
    bond,
    changed,
    code,
    ending,
    lowered,
    many_agencies,
    old_rating,
    own_values,
    pages,
    plain,
    save,
    two_brokers,
    typed,
)
from watchlist_help import NO_OWN

LAST_DAY = d(28)  # of bond 20
KINDS = {0: plain, 1: typed, 2: many_agencies, 3: lowered, 4: old_rating, 5: own_values, 6: two_brokers, 7: changed}
KINDS |= {10: ending, 20: ending}


def lists(engine):
    return [body for asked in ASKED for body in pages(engine, asked)]


def without_memory(engine, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(Kept, "of", lambda self, isin, rows, day: self._work(rows, day))
        return lists(engine)


@pytest.fixture
def watched(engine):
    """Bonds of every kind, one at two brokers, and a list that was already asked."""
    for number, kind in KINDS.items():
        kind(engine, number)
    lists(engine)
    return engine


@pytest.fixture
def works(monkeypatch):
    """The bonds of which something was really worked out."""
    done, real = [], Kept.of

    def noted(self, isin, rows, day):
        work = self._work
        self._work = lambda *of: done.append(isin) or work(*of)
        try:
            return real(self, isin, rows, day)
        finally:
            self._work = work

    monkeypatch.setattr(Kept, "of", noted)
    return done


def row_of(engine, number):
    return next(one["id"] for one in engine.bonds(limit=1000).json["items"] if one["isin"] == code(number))


def a_save(engine):
    save(engine, 30, bond(30))


def an_own_value(engine):
    answer = engine.change(row_of(engine, 0), ownValues=NO_OWN | {"couponPercent": 5.5, "maturityDate": "2027-01-10"})
    assert answer.status_code == 200


def an_own_note(engine):
    assert engine.change(row_of(engine, 0), qty=77, sourceNote="new").status_code == 200


def a_remove(engine):
    assert engine.remove(row_of(engine, 2)).status_code == 204


def a_look_at_the_details(engine):
    assert engine.ask("markChangesSeen", "POST", f"/watch/bonds/{row_of(engine, 7)}/seen").status_code == 204


def a_fetch_with_another_fact(engine):
    engine.fetch(bond(0, coupon_percent=Decimal("3.25"), payout_cycle="annual"), isin=code(0))


def a_fetch_with_a_lower_rating(engine):
    engine.fetch(bond(0, rated("BB", "care", d(19))), isin=code(0))


def a_fetch_without_its_rating(engine):
    engine.fetch(replace(bond(0), ratings=(), ended_ratings=(GOOD,)), isin=code(0))


def a_fetch_without_a_word_on_ratings(engine):
    engine.fetch(replace(bond(4, coupon_percent=Decimal("3.25"), payout_cycle="annual"), ratings=()), isin=code(4))


def a_sync(engine):
    engine.websites(bond(0, coupon_percent=Decimal("4.75")), bond(0, rated("A", "icra", d(18)), website="nse"))
    engine.ask("refreshWatchlist", "POST", "/watch/refresh")
    for _ in range(400):
        if engine.ask("getSyncState", "GET", "/sync").json["state"] != "syncing":
            return
        threading.Event().wait(0.02)
    raise AssertionError("the Sync did not end")


def a_buy(engine):
    engine.buy(row_of(engine, 0))


def trading_days(engine):
    with engine.phone.database.write() as conn:
        for on in weekdays(d(18), 30):
            market_store.keep_day(conn, on, {code(0): Trade(on, 50, 5000, 9, 99_000)}, engine.now_ms())


WRITES = (
    a_save,
    an_own_value,
    an_own_note,
    a_remove,
    a_look_at_the_details,
    a_fetch_with_another_fact,
    a_fetch_with_a_lower_rating,
    a_fetch_without_its_rating,
    a_fetch_without_a_word_on_ratings,
    a_sync,
    a_buy,
    trading_days,
)


@pytest.mark.parametrize("write", WRITES)
def test_FEAT242_XC32_TC148_after_each_write_the_list_is_the_one_without_memory(watched, monkeypatch, write):
    before = lists(watched)
    watched.phone.now += dt.timedelta(minutes=5)
    write(watched)
    now = lists(watched)
    assert now == without_memory(watched, monkeypatch)
    assert now != before


def test_FEAT242_XC32_TC148_a_clean_up_changes_no_list(watched, monkeypatch):
    watched.fetch(bond(40), isin=code(40))
    before = lists(watched)
    storing.clean_up(watched.phone.database, watched.phone.now + dt.timedelta(hours=25))
    assert watched.rows("SELECT count(*) FROM bond_instrument WHERE isin = ?", code(40)) == [(0,)]
    assert lists(watched) == before == without_memory(watched, monkeypatch)


def test_FEAT242_XC32_TC149_only_a_changed_bond_is_worked_out_again(watched, works):
    lists(watched)
    assert works == []
    an_own_note(watched)
    a_look_at_the_details(watched)
    lists(watched)
    assert works == [], "the rows of the websites are the same"
    a_fetch_without_a_word_on_ratings(watched)
    lists(watched)
    assert works == [code(4)], "its ratings are the same, so its danger stays"
    a_fetch_with_a_lower_rating(watched)
    lists(watched)
    assert works == [code(4), code(0), code(0)]


def test_FEAT242_XC32_TC149_only_the_list_uses_the_memory(watched, monkeypatch):
    row = row_of(watched, 0)

    def forbidden(self, isin, rows, day):
        raise AssertionError("only the list may ask the memory")

    monkeypatch.setattr(Kept, "of", forbidden)
    assert watched.detail(row).status_code == 200
    a_fetch_with_another_fact(watched)
    assert watched.change(row, qty=5).status_code == 200
    save(watched, 30, bond(30))
    assert watched.remove(row).status_code == 204
    assert watched.bonds().status_code == 500, "the list does ask it"


def at(engine, day, hour=12, minute=0, second=0):
    engine.phone.now = dt.datetime.combine(day, dt.time(hour, minute, second), INDIA)


def status_of(engine, number):
    return {one["status"] for one in engine.bonds(limit=1000).json["items"] if one["isin"] == code(number)}


def test_FEAT242_XC32_TC150_at_midnight_in_India_everything_is_new(watched, monkeypatch, works):
    at(watched, LAST_DAY, 23, 59, 59)
    evening = lists(watched)
    assert status_of(watched, 20) == {"Maturing"}
    works.clear()
    watched.phone.now += dt.timedelta(seconds=1)
    night = lists(watched)
    assert status_of(watched, 20) == {"Matured"}
    assert {code(number) for number in KINDS} == set(works)
    assert night == without_memory(watched, monkeypatch)
    assert night != evening
    watched.phone.now -= dt.timedelta(seconds=1)
    assert lists(watched) == evening, "the clock was set back"


def test_FEAT242_XC32_TC150_a_rating_gets_too_old(watched, monkeypatch):
    save(
        watched, 31, bond(31, rated("BBB", "care", d(20, 12, 2024))), bond(31, rated("AA", "icra", d(1)), website="nse")
    )

    def rating():
        return next(one["rating"] for one in watched.bonds(limit=1000).json["items"] if one["isin"] == code(31))

    at(watched, d(20))
    assert rating() == "BBB"
    at(watched, d(21))
    assert rating() == "AA"
    assert lists(watched) == without_memory(watched, monkeypatch)
    at(watched, d(20))
    assert rating() == "BBB"


def test_FEAT242_XC32_TC151_one_answer_has_one_day(watched, monkeypatch):
    """Midnight comes while the list is being made."""
    at(watched, LAST_DAY, 23, 59, 59)
    evening = watched.bonds(limit=1000).json
    first = watched.phone.now
    moments = iter([first])
    monkeypatch.setattr(storing, "now", lambda: next(moments, first + dt.timedelta(seconds=1)))
    assert watched.bonds(limit=1000).json == evening
    assert watched.bonds(limit=1000).json != evening


def test_FEAT242_XC32_TC152_readers_beside_a_writer_never_see_an_old_list(watched):
    """Each coupon is stored once and higher than the one before, so an old value shows as a step back."""
    stored, faults, ended = [0], [], threading.Event()
    client, sent = watched.app, watched.nonce

    def read():
        last = 0
        while not ended.is_set() and not faults:
            least = stored[0]
            items = client.test_client().get("/bonds?view=watching&limit=1000", headers=sent).json["items"]
            coupon = next(one["couponPercent"] for one in items if one["isin"] == code(0))
            if not max(least, last) <= coupon:
                faults.append((least, last, coupon))
            last = coupon

    a_fetch = bond(0, coupon_percent=Decimal(10))
    watched.fetch(a_fetch, isin=code(0))
    readers = [threading.Thread(target=read) for _ in range(2)]
    for one in readers:
        one.start()
    for step in range(1, 26):
        watched.fetch(replace(a_fetch, coupon_percent=10 + Decimal(step) / 100), isin=code(0))
        stored[0] = 10 + step / 100
    ended.set()
    for one in readers:
        one.join(30)
    assert faults == []


def test_FEAT242_XC32_TC153_what_is_kept_is_never_changed_and_has_a_limit(watched, monkeypatch):
    before, memories, real = lists(watched), set(), Kept.of
    monkeypatch.setattr(Kept, "of", lambda self, *of: memories.add(self) or real(self, *of))
    lists(watched)
    told = {one: repr(one._kept) for one in memories}
    assert len(told) == 2
    for _ in range(1000 // len(ASKED)):
        for asked in ASKED:
            query = "&".join(f"{name}={value}" for name, value in asked.items())
            answer = watched.app.test_client().get(f"/bonds?view=watching&{query}", headers=watched.nonce)
            assert answer.status_code == 200
    assert {one: repr(one._kept) for one in memories} == told
    monkeypatch.setattr(kept, "MOST_KEPT", 3)
    a_fetch_with_another_fact(watched)
    assert lists(watched) != before
    assert lists(watched) == without_memory(watched, monkeypatch)
    assert all(len(one._kept[1]) <= 3 for one in memories)


def other_day(engine):
    at(engine, d(25, 1, 2027))


PLANTED = {
    "the day is left out": (other_day, lambda rows, day: (rows, d(1))),
    "the ratings are left out": (a_fetch_with_a_lower_rating, lambda rows, day: (without_ratings(rows), day)),
    "the facts are left out": (a_fetch_without_a_word_on_ratings, lambda rows, day: (only_ratings(rows), day)),
}


def without_ratings(rows):
    return () if isinstance(rows, tuple) else replace(rows, ratings=())


def only_ratings(rows):
    return rows if isinstance(rows, tuple) else rows.ratings


@pytest.mark.parametrize("fault", PLANTED)
def test_FEAT242_XC32_TC154_a_planted_fault_is_found(watched, monkeypatch, fault):
    write, less = PLANTED[fault]
    memories = {}

    def faulty(self, isin, rows, day):
        key = (self, isin)
        found = memories.get(key)
        if found is None or found[0] != less(rows, day):
            memories[key] = found = (less(rows, day), self._work(rows, day))
        return found[1]

    monkeypatch.setattr(Kept, "of", faulty)
    assert lists(watched) == without_memory(watched, monkeypatch)
    write(watched)
    assert lists(watched) != without_memory(watched, monkeypatch)
