"""The list leaves out what it never shows, and says the same as before (FEAT-242 XC-29)."""

import datetime as dt
import itertools
import re
from dataclasses import replace
from pathlib import Path

import pytest
from backend.src.features.sync import market_store
from backend.src.features.sync.joining import Stored, join
from backend.src.features.sync.liquidity import Trade
from backend.src.features.sync.market import Market
from backend.src.features.sync.payouts import payments_left
from backend.src.features.sync.rating_facts import RatingStory
from backend.src.features.sync.rules import MONTHS, NextInterest, SourceFacts, day_in_month
from backend.src.features.watchlist.needed import missing
from evidence_help import answer, care, end, j, ms
from market_help import weekdays
from stored import ISIN, d
from test_feat022_one_read import hundred
from watchlist_help import isin_of

assert hundred  # the 100 bonds of every kind
SOURCE = Path(__file__).resolve().parents[1] / "src"
ONE, TWO = isin_of("0001"), isin_of("0002")


def test_FEAT242_XC29_TC131_the_list_says_the_same_as_the_details(hundred):
    rows = hundred.bonds(limit=1000).json["items"]
    assert len(rows) > 100
    assert [one for one in rows if hundred.detail(one["id"]).json["bond"] != one] == []


def after(*fetches):
    """A bond of which only the ratings are stored, after these answers of a website."""
    known = Stored(SourceFacts("stored", ISIN), {})
    for number, sent in enumerate(fetches):
        rows = join(known, [sent], j(5 + 3 * number), ms(3 * number)).heard.rows
        known = replace(known, fetched=True, ratings=rows)
    return known


def both(known):
    return [join(known, (), j(20), ms(15), for_list=for_list).answer for for_list in (False, True)]


def test_FEAT242_XC29_TC132_a_bond_with_only_a_past_keeps_its_story():
    known = after(answer("nse", care("AA", j(1))), answer("nse", care("AA-", j(8))), answer("nse", ended=[end(j(11))]))
    whole, listed = both(known)
    assert whole.story.history and not whole.rating and not whole.given_by
    assert listed == whole
    assert missing(listed, {}, 900) == missing(whole, {}, 900)
    assert "rating" in missing(replace(listed, story=RatingStory()), {}, 900), "without the story the list was wrong"


def test_FEAT242_XC29_TC132_a_rated_bond_has_no_story_in_the_list():
    whole, listed = both(after(answer("nse", care("AA", j(1))), answer("nse", care("AA-", j(8)))))
    assert whole.story.history and whole.rating
    assert listed == replace(whole, story=RatingStory())


def test_FEAT242_XC29_TC133_the_payments_are_those_of_the_loop():
    counted = set()
    for cycle, day, first, end_in in itertools.product(MONTHS, (1, 15, 28, 29, 30, 31), (1, 2, 12), range(70)):
        month = 2027 * 12 + first - 1 + end_in
        for end_day in (1, 28, 31):
            last = day_in_month(month, end_day)
            coming = NextInterest(day_in_month(2027 * 12 + first - 1, day), estimated=False)
            facts = SourceFacts("nse", ISIN, coupon_percent=9, payout_cycle=cycle, credit_day=day, maturity_on=last)
            months = range(2027 * 12 + first - 1, month, MONTHS[cycle])
            by_loop = sum(1 for one in months if day_in_month(one, day) < last) + 1
            assert payments_left(facts, coming, last) == by_loop
            counted.add(by_loop)
    assert len(counted) > 50


@pytest.fixture
def market(engine):
    """30 trading days in the database and a Market that already answered for both bonds."""
    days = weekdays(d(18), 31)
    with engine.phone.database.write() as conn:
        for number, on in enumerate(days[1:]):
            market_store.keep_day(conn, on, {ONE: Trade(on, 5, 500, 1, 100)} if number % 2 else {}, 1_000 + number)
    one = Market(engine.phone.database)
    one.days, one.isins = days, [ONE, TWO]
    one.before = asked(engine, one)
    return one


def asked(engine, market):
    with engine.phone.database.read() as conn:
        return market.of_bonds(conn, [ONE, TWO])


def new_day(conn, days):
    market_store.keep_day(conn, days[0], {TWO: Trade(days[0], 7, 700, 2, None)}, 5_000)


def day_read_again(conn, days):
    """A day that had no file, then one with a trade."""
    market_store.keep_day(conn, days[5], {TWO: Trade(days[5], 9, 900, 3, 100)}, 6_000)


def day_without_a_file(conn, days):
    conn.execute("DELETE FROM market_day WHERE trade_on = ?", (days[3].isoformat(),))
    market_store.keep_without_file(conn, [days[3]], 7_000)


def old_days_dropped(conn, days):
    market_store.drop_before(conn, days[20])


WRITES = (new_day, day_read_again, day_without_a_file, old_days_dropped)


@pytest.mark.parametrize("write", WRITES)
def test_FEAT242_XC29_TC134_every_write_of_trades_shows_at_once(engine, market, write):
    with engine.phone.database.write() as conn:
        write(conn, market.days)
    now = asked(engine, market)
    assert now == asked(engine, Market(engine.phone.database))
    assert now != market.before


def test_FEAT242_XC29_TC134_no_other_place_writes_trades():
    word = re.compile(r"(?:INSERT INTO|DELETE FROM|UPDATE|REPLACE INTO) market_(?:day|trade)\b")
    found = [(file.name, *word.findall(file.read_text(encoding="utf-8"))) for file in sorted(SOURCE.rglob("*.py"))]
    assert [one for one in found if len(one) > 1] == [
        ("market_store.py", "DELETE FROM market_day", "INSERT INTO market_day", "INSERT INTO market_trade")
        + ("INSERT INTO market_day", "DELETE FROM market_day")
    ], "a new write needs a case in WRITES"


def test_FEAT242_XC29_TC135_trades_are_read_once_and_never_kept_from_an_older_moment(engine, market, monkeypatch):
    reads = []
    real = market_store.trades_of
    monkeypatch.setattr(
        market_store, "trades_of", lambda conn, isins, days: reads.append(isins) or real(conn, isins, days)
    )
    assert asked(engine, market) == market.before
    assert reads == []
    with engine.phone.database.read() as old:
        assert old.execute("SELECT count(*) FROM market_day").fetchone()[0] == 30
        with engine.phone.database.write() as conn:
            new_day(conn, market.days)
        now = asked(engine, market)
        assert now != market.before
        assert market.of_bonds(old, [ONE, TWO]) == market.before, "a reader that began before the write"
    assert asked(engine, market) == now


def test_FEAT242_XC29_TC135_the_memory_has_a_limit(engine, market, monkeypatch):
    monkeypatch.setattr("backend.src.features.sync.market.MOST_KEPT", 1)
    assert asked(engine, market) == market.before
    assert len(market._kept[1]) == 2
    assert dt.date in {type(on) for on in market._kept[0]}
