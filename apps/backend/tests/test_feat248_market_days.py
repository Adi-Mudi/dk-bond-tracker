import datetime as dt
import io
import sqlite3
import threading
import zipfile

import pytest
import web_double
from backend.src.features.sync import market_store
from backend.src.features.sync.gateways.client import is_approved
from backend.src.features.sync.gateways.nse.day_files import DayFiles
from backend.src.features.sync.market_reading import OneRun
from backend.src.shared.jobs import nothing
from market_help import BOND, HEAD, RULES, START, Nse, day_file, read, weekdays
from stored import INDIA, Phone, bond_a, d

FRIDAY = d(18)  # the clock of the tests stands on Sunday 20 December 2026


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


def known(phone):
    with phone.database.read() as conn:
        return market_store.known_days(conn)


def of(market, phone, isin=BOND):
    with phone.database.read() as conn:
        return market.of_bond(conn, isin)


def days_read(phone):
    return sorted((on for on, (outcome, _) in known(phone).items() if outcome == "read"), reverse=True)


def test_FEAT248_AC1_TC1_a_first_reading_takes_30_days_the_newest_first(phone):
    nse = Nse(traded=weekdays(FRIDAY, 15))
    market = nse.market(phone.database)
    read(market)
    assert nse.asked == weekdays(FRIDAY, 30) == days_read(phone)
    found = of(market, phone)
    assert (found.grade, len(found.days), len(found.trades), found.reading) == ("liquid", 30, 15, False)
    assert (found.trades[0].on, found.trades[0].bonds, found.trades[0].price_minor) == (FRIDAY, 10, 100_050)


def test_FEAT248_AC2_TC2_the_pauses_between_the_files(phone):
    nse = Nse()
    read(nse.market(phone.database))
    gaps = [later - earlier for earlier, later in zip(nse.at, nse.at[1:], strict=False)]
    assert gaps == [60 if number % 10 == 0 else 10 for number in range(1, 30)]


def test_FEAT248_AC2_TC3_the_headers_of_a_browser_and_nothing_of_the_owner(phone):
    nse = Nse()
    read(nse.market(phone.database))
    assert all("Mozilla" in one["User-Agent"] and "gzip" in one["Accept-Encoding"] for one in nse.headers)
    assert not [one for one in nse.headers if BOND in str(one) or "X-DKBT" in str(one)]


def test_FEAT248_AC2_TC4_stored_days_are_never_asked_again(phone):
    nse = Nse()
    read(nse.market(phone.database))
    nse.asked.clear()
    read(nse.market(phone.database))
    assert nse.asked == []


def test_FEAT248_AC3_TC5_a_new_trading_day_is_asked_when_it_is_out(phone):
    nse = Nse()
    read(nse.market(phone.database))
    nse.asked.clear()
    phone.now = dt.datetime(2026, 12, 21, 17, 59, tzinfo=INDIA)
    read(nse.market(phone.database))
    assert nse.asked == []
    phone.now = dt.datetime(2026, 12, 21, 18, tzinfo=INDIA)
    read(nse.market(phone.database))
    assert nse.asked == [d(21)]
    assert days_read(phone) == weekdays(d(21), 30)


def test_FEAT248_AC4_TC6_after_12_files_the_next_start_goes_on(phone):
    nse = Nse(traded=[FRIDAY])

    class Killed(BaseException):
        pass

    def stop(_):
        if len(nse.asked) == 13:
            raise Killed

    nse.meanwhile = stop
    market = nse.market(phone.database)
    with pytest.raises(Killed):
        market.reader()._read_all(DayFiles(RULES, web_double.MockTransport(nse)), OneRun(nothing))
    found = of(market, phone)
    assert (len(found.days), found.grade, len(found.trades)) == (12, None, 1)
    nse.meanwhile = None
    nse.asked.clear()
    read(nse.market(phone.database))
    assert nse.asked == weekdays(FRIDAY, 30)[12:]


@pytest.mark.parametrize(
    "fault",
    [web_double.ConnectError("no internet"), web_double.ReadTimeout("slow"), 503, b"PK\x03\x04half", "cut", "no line"],
    ids=["no internet", "time-out", "server fault", "half a file", "a cut line", "no line"],
)
def test_FEAT248_AC4_TC7_a_fault_is_tried_again_twice_and_leaves_the_rest(phone, fault):
    nse = Nse()
    third = weekdays(FRIDAY, 3)[2]
    texts = {"cut": f"{','.join(HEAD)}\n{third},{BOND},1000,10", "no line": ",".join(HEAD)}
    nse.special[third] = packed(texts[fault]) if isinstance(fault, str) else fault
    read(nse.market(phone.database))
    assert nse.asked == [*weekdays(FRIDAY, 2), third, third, third]
    assert 24 <= nse.at[-2] - nse.at[-3] <= 36 and 48 <= nse.at[-1] - nse.at[-2] <= 72, "each wait is longer"
    assert days_read(phone) == weekdays(FRIDAY, 2)
    nse.special.clear()
    nse.asked.clear()
    read(nse.market(phone.database))
    assert nse.asked == weekdays(FRIDAY, 30)[2:]


def packed(plain):
    whole = io.BytesIO()
    with zipfile.ZipFile(whole, "w") as one:
        one.writestr("day.csv", plain)
    return whole.getvalue()


def test_FEAT248_AC4_TC8_one_fault_and_then_a_good_file_goes_on(phone):
    nse = Nse()
    nse.special[FRIDAY] = [503]
    read(nse.market(phone.database))
    assert nse.asked[:2] == [FRIDAY, FRIDAY] and len(days_read(phone)) == 30


@pytest.mark.parametrize("change", ["column", "another day", "a word for a number", "status"])
def test_FEAT248_AC4_TC9_a_changed_file_stores_nothing_and_is_not_tried_again(phone, change, log_lines):
    nse = Nse()
    nse.special[FRIDAY] = {
        "column": day_file(FRIDAY, head=("TradDt", "BOND", "LastPric", "Volume", "TtlTrfVal", "TtlNbOfTxsExctd")),
        "another day": day_file(d(17)),
        "a word for a number": day_file(FRIDAY, (BOND, 1, "many")),
        "status": 302,
    }[change]
    read(nse.market(phone.database))
    assert (nse.asked, known(phone)) == ([FRIDAY], {})
    assert "source_drift" in log_lines()


def test_FEAT248_AC5_TC10_a_holiday_is_no_day_without_trades(phone):
    """25 November 2026 has no file; the reading goes one weekday further back."""
    nse = Nse(traded=weekdays(FRIDAY, 31))
    holiday = d(25, 11)
    nse.special[holiday] = 404
    market = nse.market(phone.database)
    read(market)
    found = of(market, phone)
    assert (len(found.days), len(found.trades), found.grade) == (30, 30, "liquid")
    assert holiday not in found.days and known(phone)[holiday][0] == "noFile"
    assert nse.asked == weekdays(FRIDAY, 31)


def test_FEAT248_AC5_TC11_a_missing_new_file_is_asked_again_and_an_old_one_not(phone):
    nse = Nse()
    old = d(9)
    nse.special |= {FRIDAY: 404, old: 404}
    market = nse.market(phone.database)
    read(market)
    assert len(days_read(phone)) == 30
    nse.special.clear()
    nse.asked.clear()
    read(market)
    assert nse.asked == [], "not again within the hour"
    phone.now += dt.timedelta(hours=1)
    read(market)
    assert nse.asked == [FRIDAY]
    assert of(market, phone).days[0] == FRIDAY
    phone.now = dt.datetime(2026, 12, 21, 12, tzinfo=INDIA)
    nse.asked.clear()
    read(market)
    assert old not in nse.asked


def test_FEAT248_AC5_TC12_without_any_file_it_stops_after_five(phone):
    nse = Nse()
    nse.special = dict.fromkeys(weekdays(FRIDAY, 60), 404)
    read(nse.market(phone.database))
    assert nse.asked == weekdays(FRIDAY, 5)
    assert {outcome for outcome, _ in known(phone).values()} == {"noFile"}


@pytest.mark.parametrize(
    ("answer", "hours"),
    [
        (401, 24),
        (403, 24),
        (429, 24),
        (web_double.Response(429, headers={"Retry-After": "7200"}), 2),
        (b"<html><title>Access Denied</title></html>", 24),
    ],
    ids=["401", "403", "429", "Retry-After", "block page"],
)
def test_FEAT248_AC6_TC13_when_nse_refuses_nothing_is_asked_until_the_pause_is_over(phone, answer, hours):
    nse = Nse()
    nse.special[d(17)] = answer
    read(nse.market(phone.database))
    assert nse.asked == [FRIDAY, d(17)]
    nse.special.clear()
    nse.asked.clear()
    phone.now += dt.timedelta(hours=hours, seconds=-1)
    read(nse.market(phone.database))
    assert nse.asked == []
    phone.now += dt.timedelta(seconds=1)
    read(nse.market(phone.database))
    assert len(days_read(phone)) == 30
    with phone.database.read() as conn:
        assert market_store.pause_of(conn).refused is False


def test_FEAT248_XC1_TC14_a_clock_set_back_makes_no_endless_pause(phone):
    nse = Nse()
    nse.special[FRIDAY] = 403
    read(nse.market(phone.database))
    phone.now -= dt.timedelta(days=300)
    read(nse.market(phone.database))
    nse.special.clear()
    nse.asked.clear()
    phone.now += dt.timedelta(hours=24)
    read(nse.market(phone.database))
    assert len(nse.asked) == 30


def test_FEAT248_XC1_TC15_a_clock_set_back_keeps_the_days(phone):
    nse = Nse(traded=[FRIDAY])
    market = nse.market(phone.database)
    read(market)
    nse.asked.clear()
    phone.now -= dt.timedelta(days=400)
    read(market)
    assert nse.asked == []
    assert (of(market, phone).days[0], len(of(market, phone).days)) == (FRIDAY, 30)


def test_FEAT248_AC7_TC16_two_taps_at_once_make_one_reading(phone):
    nse, ready, go = Nse(), threading.Event(), threading.Event()

    def wait(_):
        ready.set()
        assert go.wait(30)

    nse.meanwhile = wait
    market = nse.market(phone.database)
    START(market)
    first = market.worker
    assert ready.wait(30)
    assert of(market, phone).reading is True
    taps = [threading.Thread(target=START, args=(market,)) for _ in range(5)]
    for one in taps:
        one.start()
    for one in taps:
        one.join(30)
    assert market.worker is first
    go.set()
    first.join(30)
    assert len(nse.asked) == 30 and of(market, phone).reading is False


def test_FEAT248_XC2_TC17_a_full_phone_ends_only_the_reading(phone, monkeypatch, log_lines):
    nse = Nse()
    market = nse.market(phone.database)

    def full(*_):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(market_store, "keep_day", full)
    read(market)
    assert (nse.asked, known(phone), market.reading) == ([FRIDAY], {}, False)
    assert '"job_failed"' in log_lines()
    monkeypatch.undo()


def test_FEAT248_AC8_TC18_shares_and_funds_are_not_kept_and_two_series_are_one_bond(phone):
    nse = Nse()
    nse.special[FRIDAY] = day_file(
        FRIDAY,
        ("INF109K01BL4", 5, 5),
        ("INE002A01018", 5, 5),
        (BOND, 0, 0),
        ("INE2B2B07013", 4, 1),
        ("INE2B2B07013", 6, 3),
    )
    market = nse.market(phone.database)
    read(market)
    rows = phone.rows("SELECT isin, bonds_traded, trades FROM market_trade WHERE trade_on = '2026-12-18'")
    assert rows == [("INE2B2B07013", 10, 4)]
    assert of(market, phone).grade == "noTrades"


def test_FEAT248_AC9_TC19_the_days_are_apart_from_the_bonds_of_the_owner(phone):
    nse = Nse(traded=[FRIDAY])
    read(nse.market(phone.database))
    before = phone.content("market_day", "market_trade")
    phone.fetch(bond_a("nsdl"))
    assert phone.content("market_day", "market_trade") == before
    columns = {row[1] for table in ("market_day", "market_trade") for row in phone.rows(f"PRAGMA table_info({table})")}
    assert not {name for name in columns if name.endswith("_id")}


def test_FEAT248_AC2_TC20_the_numbers_and_the_address_stand_in_the_source_file():
    assert (RULES.gap_s, RULES.rest_after_files, RULES.rest_s, RULES.retry_wait_s, RULES.retries) == (10, 10, 60, 30, 2)
    assert RULES.pause_s == 86_400 and is_approved(web_double.URL(RULES.address.format(day="20261218")))


@pytest.mark.parametrize(
    ("column", "value"),
    [("trade_on", "2026-02-30"), ("isin", "abc"), ("bonds_traded", -1), ("trades", -1), ("last_price_minor", 0)],
)
def test_FEAT248_XC3_TC21_the_database_refuses_a_broken_trade(phone, column, value):
    read(Nse(traded=[FRIDAY]).market(phone.database))
    with pytest.raises(sqlite3.IntegrityError):
        phone.run(f"UPDATE market_trade SET {column} = ?", value)  # noqa: S608 - names of the test
