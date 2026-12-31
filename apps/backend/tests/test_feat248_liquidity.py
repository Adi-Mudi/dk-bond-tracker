import datetime as dt
import threading

import pytest
import web_double
from backend.src.features.sync import market as market_module
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.features.sync.liquidity import Trade, average, days_that_count, grade_of
from market_help import BOND, START, Nse, weekdays
from stored import d, rated, whole_bond
from watchlist_help import isin_of

FRIDAY = d(18)
GOOD = rated("AA", "care", d(1))


@pytest.mark.parametrize(
    ("traded", "grade"),
    [(30, "liquid"), (15, "liquid"), (14, "active"), (5, "active"), (4, "thin"), (1, "thin"), (0, "noTrades")],
)
def test_FEAT248_LIQ02_TC30_the_borders_of_the_grades(traded, grade):
    assert (grade_of(traded, 30), grade_of(traded, 29)) == (grade, None)


def test_FEAT248_LIQ01_TC31_a_day_that_was_never_asked_cuts_the_row():
    days = weekdays(FRIDAY, 40)
    whole = dict.fromkeys(days[:30], "read")
    assert days_that_count(whole) == tuple(days[:30])
    assert days_that_count(dict.fromkeys(days[:12], "read") | dict.fromkeys(days[13:20], "read")) == tuple(days[:12])
    assert days_that_count(whole | {days[3]: "noFile", days[30]: "read"}) == (*days[:3], *days[4:31])
    newer = {days[0]: "read"} | dict.fromkeys(days[5:35], "read")
    assert days_that_count(newer) == tuple(days[5:35]), "the old 30 days count until the new ones are whole"
    assert days_that_count({}) == ()


def test_FEAT248_LIQ03_TC32_the_average_of_a_day_with_trades():
    assert [
        average([Trade(FRIDAY, one, 0, 1, None) for one in bonds]) for bonds in ([], [1, 2], [0], [10, 11, 12])
    ] == [
        None,
        2,
        1,
        11,
    ]


@pytest.fixture
def nse(engine, monkeypatch):
    """The engine reads the trading days of a fake NSE."""
    one = Nse(traded=weekdays(FRIDAY, 5))
    monkeypatch.setattr(market_module.Market, "start", START)
    real = market_module.Market.__init__

    def init(market, database, transport=None):
        real(market, database, web_double.MockTransport(one), one.sleep, one.clock)
        one.of_app = market

    monkeypatch.setattr(market_module.Market, "__init__", init)
    engine.start()
    return one


def finished(nse):
    if nse.of_app.worker:
        nse.of_app.worker.join(30)


def liquidity(engine, isin=BOND):
    return engine.ask("getLiquidity", "GET", "/watch/liquidity", query={"isin": isin}).json


def test_FEAT248_AC10_TC33_nothing_is_read_before_a_tap(engine, nse):
    engine.bonds()
    liquidity(engine)
    engine.ask("getWatchMonths", "GET", "/watch/months", query={"isin": BOND})
    assert (nse.asked, nse.of_app.worker) == ([], None)


def test_FEAT248_AC10_TC34_a_fetch_answers_first_and_starts_the_reading(engine, nse):
    go = threading.Event()
    nse.meanwhile = lambda _: go.wait(30)
    body = engine.fetch(whole_bond("nsdl", GOOD, isin=BOND), isin=BOND).json["liquidity"]
    assert (body["reading"], body["grade"], body["daysKnown"], body["asOf"]) == (True, None, 0, None)
    engine.saved(isin=BOND)
    assert engine.bonds().json["items"][0]["liquidityGrade"] is None
    go.set()
    finished(nse)
    found = liquidity(engine)
    assert found | {"latestDays": found["latestDays"][:1]} == {
        "reading": False,
        "grade": "active",
        "daysKnown": 30,
        "daysTraded": 5,
        "lastTradedOn": "2026-12-18",
        "lastPrice": {"amountMinor": 100_050, "currency": "INR"},
        "bondsTraded": 50,
        "valueTraded": {"amountMinor": 5_000_000, "currency": "INR"},
        "trades": 10,
        "bondsPerTradedDay": 10,
        "latestDays": [
            {
                "on": "2026-12-18",
                "bonds": 10,
                "price": {"amountMinor": 100_050, "currency": "INR"},
                "value": {"amountMinor": 1_000_000, "currency": "INR"},
            }
        ],
        "asOf": "2026-12-18",
    }
    assert engine.bonds().json["items"][0]["liquidityGrade"] == "active"


def test_FEAT248_AC10_TC35_three_isins_one_after_the_other_share_one_reading(engine, nse):
    go = threading.Event()
    nse.meanwhile = lambda _: go.wait(30)
    other, third = isin_of("1A1A"), isin_of("2B2B")
    engine.websites()
    for isin in (BOND, other, third):
        assert engine.fetch(isin=isin).json["liquidity"]["reading"] is True
    go.set()
    finished(nse)
    assert len(nse.asked) == 30
    assert (liquidity(engine)["grade"], liquidity(engine, third)["grade"]) == ("active", "noTrades")


def test_FEAT248_AC10_TC36_a_fetch_and_a_sync_share_one_reading(engine, nse):
    engine.saved(whole_bond("nsdl", GOOD, isin=BOND), isin=BOND)
    finished(nse)
    phone = engine.phone
    phone.now += dt.timedelta(days=2)
    go = threading.Event()
    nse.meanwhile = lambda _: go.wait(30)
    nse.asked.clear()
    engine.ask("refreshWatchlist", "POST", "/watch/refresh")
    engine.fetch(isin=BOND)
    for one in threading.enumerate():
        if one.name == "sync":
            one.join(30)
    engine.fetch(isin=BOND)
    go.set()
    finished(nse)
    assert sorted(nse.asked) == sorted(set(nse.asked)) and len(nse.asked) == 1


def test_FEAT248_AC10_TC37_a_sync_starts_the_reading_and_a_refusal_never_makes_it_red(engine, nse):
    nse.special = dict.fromkeys(weekdays(FRIDAY, 3), 403)
    engine.saved(whole_bond("nsdl", GOOD, isin=BOND), isin=BOND)
    finished(nse)
    before = engine.everything()
    engine.phone.now += dt.timedelta(days=1, minutes=1)
    engine.ask("refreshWatchlist", "POST", "/watch/refresh")
    for one in threading.enumerate():
        if one.name in ("sync", "market"):
            one.join(30)
    finished(nse)
    state = engine.ask("getSyncState", "GET", "/sync").json
    assert (len(nse.asked), state["state"], state["failed"]) == (2, "success", 0)
    assert engine.everything()["bond_position"] == before["bond_position"]


def test_FEAT248_AC10_TC38_without_internet_the_stored_days_still_answer(engine, nse):
    engine.websites(whole_bond("nsdl", GOOD, isin=BOND))
    engine.fetch(isin=BOND)
    finished(nse)
    nse.asked.clear()
    engine.phone.now += dt.timedelta(days=3)
    engine.websites(everyone=SourceFailed("unreachable"))
    assert engine.fetch(isin=BOND).status_code == 502
    assert (liquidity(engine)["grade"], nse.asked) == ("active", [])


def test_FEAT248_AC10_TC39_a_bought_bond_and_an_unknown_one_have_an_answer(engine, nse):
    bond = engine.saved(whole_bond("nsdl", GOOD, isin=BOND), isin=BOND)["id"]
    finished(nse)
    engine.buy(bond)
    assert liquidity(engine)["grade"] == "active"
    assert liquidity(engine, isin_of("9Z9Z"))["grade"] == "noTrades"
