"""A Sync without NSE says so (FEAT-047 AC-9, AC-10): the engine names the silence and the day of the liquidity."""

import datetime as dt
import sqlite3
import threading

import pytest
import web_double
from backend.src.features.sync import market_store
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.features.sync.market import Market
from backend.src.features.sync.market_reading import MarketReading
from market_help import START, Nse, weekdays
from stored import whole_bond
from test_feat047_sync import GOOD, finished, state, sync

FRIDAY, THURSDAY = weekdays(dt.date(2026, 12, 18), 2)  # the clock of the engine stands on Sunday, the 20th
SILENCE = web_double.ReadTimeout("slow")


@pytest.fixture
def nse(engine, monkeypatch):
    """The engine with a fake NSE; a reading of a tap runs to its end."""
    engine.saved(whole_bond("nsdl", GOOD))  # a Fetch would start a reading too
    fake = Nse()
    monkeypatch.setattr(Market, "start", START)
    monkeypatch.setattr("backend.src.app.Market", lambda database, transport: fake.market(database))
    engine.start()
    return fake


def one_sync(engine, clock):
    """What the page knows when the Sync and the reading that it started are over."""
    clock.at += 60
    assert sync(engine).status_code == 200
    done = finished(engine)
    for one in threading.enumerate():
        if one.name == "market":
            one.join(30)
    told = state(engine)
    assert not told["nseReading"]
    return done, told


def nse_of(told):
    return told["nseSilent"], told["latestTradingDay"]


def test_FEAT047_AC9_TC76_a_sync_without_NSE_brings_the_other_facts_and_names_the_day_of_the_liquidity(
    engine, clock, nse
):
    nse.special[FRIDAY] = 404  # its file is not out yet
    assert nse_of(one_sync(engine, clock)[1]) == (False, THURSDAY.isoformat())
    engine.phone.now += dt.timedelta(days=1)
    nse.special = {on: SILENCE for on in weekdays(dt.date(2026, 12, 21), 40)}
    engine.websites(whole_bond("nsdl", GOOD, credit_day=7))
    done, told = one_sync(engine, clock)
    assert (done["state"], done["failure"], told["state"]) == ("success", None, "success"), "Sync is not red"
    assert engine.bonds().json["items"][0]["creditDay"] == 7, "the other facts are new"
    assert nse_of(told) == (True, THURSDAY.isoformat())


def test_FEAT047_AC9_TC76_without_trading_data_no_day_is_named(engine, clock, nse):
    nse.special = dict.fromkeys(weekdays(FRIDAY, 40), SILENCE)
    assert nse_of(one_sync(engine, clock)[1]) == (True, None)


@pytest.mark.parametrize("answer", [403, 302, SILENCE, b"<html>closed</html>"])
def test_FEAT047_AC9_TC76_no_file_that_can_be_read_is_no_answer(engine, clock, nse, answer):
    nse.special[FRIDAY] = answer
    assert nse_of(one_sync(engine, clock)[1]) == (True, None)


def test_FEAT047_AC9_TC76_a_reading_that_stops_after_the_newest_day_is_no_silence(engine, clock, nse):
    """The liquidity is of the newest day then; only older days are still missing."""
    nse.special[THURSDAY] = SILENCE
    assert nse_of(one_sync(engine, clock)[1]) == (False, FRIDAY.isoformat())


def test_FEAT047_AC9_TC76_the_end_of_a_sync_already_says_that_NSE_is_read(engine, clock, nse):
    """So the app looks again, and never misses how the reading ends."""
    waits = threading.Event()
    nse.meanwhile = lambda on: waits.wait(30)
    clock.at += 60
    sync(engine)
    assert finished(engine)["nseReading"]
    waits.set()


def test_FEAT047_AC10_TC77_the_silence_of_NSE_is_known_after_a_new_start_and_ends_with_its_next_answer(
    engine, clock, nse
):
    nse.special[FRIDAY] = SILENCE
    one_sync(engine, clock)
    engine.start()
    assert nse_of(state(engine)) == (True, None)
    assert nse_of(one_sync(engine, clock)[1]) == (True, None), "still silent"
    nse.special.clear()
    assert nse_of(one_sync(engine, clock)[1]) == (False, FRIDAY.isoformat())
    engine.start()
    assert nse_of(state(engine)) == (False, FRIDAY.isoformat())


def test_FEAT047_AC10_TC77_a_fault_of_the_phone_is_not_the_silence_of_NSE(engine, clock, nse):
    nse.special[FRIDAY] = ZeroDivisionError("own fault")
    assert nse_of(one_sync(engine, clock)[1]) == (False, None)


def test_FEAT047_AC9_TC76_a_sync_without_internet_does_not_ask_NSE(engine, clock, nse):
    engine.websites(everyone=SourceFailed("unreachable"))
    done, told = one_sync(engine, clock)
    assert (done["failure"], told["nseSilent"], nse.asked) == ("noInternet", False, [])


@pytest.mark.parametrize("days", [0, 1])
def test_FEAT047_AC10_TC77_a_fault_of_the_phone_does_not_end_the_silence(engine, clock, nse, monkeypatch, days):
    nse.special[FRIDAY] = SILENCE
    one_sync(engine, clock)
    nse.special.clear()
    engine.phone.now += dt.timedelta(days=days)

    def full(*_):
        raise sqlite3.OperationalError("database or disk is full")

    with monkeypatch.context() as phone:
        phone.setattr(market_store, "keep_day", full)
        assert nse_of(one_sync(engine, clock)[1]) == (True, None)
    with monkeypatch.context() as phone:
        phone.setattr(MarketReading, "_read_all", full)
        assert nse_of(one_sync(engine, clock)[1]) == (True, None)
    assert nse_of(one_sync(engine, clock)[1])[0] is False, "a file ends it"


def test_FEAT047_AC9_TC76_no_file_for_five_trading_days_is_no_answer(engine, clock, nse):
    """So it looks when NSE moves its files, with one long pause and with a Sync each day."""
    one_sync(engine, clock)
    found = []
    for _ in range(8):  # Monday the 21st to Monday the 28th
        engine.phone.now += dt.timedelta(days=1)
        nse.special = dict.fromkeys(weekdays(engine.phone.now.date(), 6), 404) | {FRIDAY: None}
        found.append(one_sync(engine, clock)[1]["nseSilent"])
    assert found == [False] * 5 + [True] * 3, "from Saturday the 26th on"
    assert state(engine)["latestTradingDay"] == FRIDAY.isoformat()
    nse.special.clear()
    engine.phone.now += dt.timedelta(days=1)
    assert one_sync(engine, clock)[1]["nseSilent"] is False


def test_FEAT047_AC9_TC76_after_a_long_pause_five_days_without_a_file_are_enough(engine, clock, nse):
    one_sync(engine, clock)
    engine.phone.now += dt.timedelta(days=14)
    nse.special = dict.fromkeys(weekdays(engine.phone.now.date(), 11), 404)
    assert nse_of(one_sync(engine, clock)[1]) == (True, FRIDAY.isoformat())


def test_FEAT047_AC9_TC76_a_database_that_cannot_be_read_never_makes_a_sync_fail(engine, clock, nse, monkeypatch):
    monkeypatch.setattr(market_store, "known_days", lambda conn: 1 / 0)
    done, told = one_sync(engine, clock)
    assert (done["state"], nse_of(told)) == ("success", (False, None))
