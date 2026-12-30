"""The pauses of the NSE reading outlive the app, and NSE decides how long a refusal lasts (FEAT-248, audit E62)."""

import datetime as dt
import sqlite3
from email.utils import format_datetime

import pytest
import web_double
from backend.src.features.sync import market_store
from backend.src.features.sync.gateways import client
from market_help import RULES, Nse, read, weekdays
from stored import READY, Phone, d

FRIDAY = d(18)
DAY_S = 86_400
WAITS = READY["nse"].config.waits


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


class Closed(BaseException):
    """The app is closed in the middle: nothing after this line runs."""


def close_at(nse, count, *, while_asking):
    """Reads until the app is closed: in the middle of file `count`, or in the wait after it."""

    def asking(_):
        if while_asking and len(nse.asked) == count:
            raise Closed

    def sleep(seconds):
        if not while_asking and len(nse.asked) == count:
            raise Closed
        nse.seconds += seconds

    nse.meanwhile = asking
    return sleep


def cut_off(phone, nse, count, *, while_asking):
    sleep, nse.sleep = nse.sleep, close_at(nse, count, while_asking=while_asking)
    with pytest.raises(Closed):
        nse.market(phone.database).reader().run()
    nse.sleep, nse.meanwhile = sleep, None
    assert len(nse.asked) == count


def opened_again(phone, nse, seconds):
    """The app starts again after some seconds and the owner taps Fetch."""
    nse.seconds += seconds
    phone.now += dt.timedelta(seconds=seconds)
    market = nse.market(phone.database)
    read(market)
    return market


@pytest.mark.parametrize("while_asking", [True, False], ids=["in the middle of a file", "in the wait"])
@pytest.mark.parametrize("count", [1, 9])
@pytest.mark.parametrize("seconds", [0, 3, 59, 60, 600])
def test_FEAT248_AC2_TC63_a_restart_keeps_the_rest(phone, count, seconds, while_asking):
    nse = Nse()
    cut_off(phone, nse, count, while_asking=while_asking)
    opened_again(phone, nse, seconds)
    gaps = [later - one for one, later in zip(nse.at, nse.at[1:], strict=False)]
    assert gaps[count - 1] == max(60, seconds)
    after = gaps[count:]
    assert [n for n, gap in enumerate(after, 1) if gap == 60] == [n for n in range(1, len(after) + 1) if n % 10 == 0]
    assert min(after) == 10 and len(phone.rows("SELECT 1 FROM market_day")) == 30


@pytest.mark.parametrize(
    "fault", [503, web_double.ReadTimeout("slow"), 404, b"no zip"], ids=["5xx", "time-out", "404", "cut"]
)
def test_FEAT248_AC2_TC63_every_ask_counts_also_one_without_a_file(phone, fault):
    nse = Nse()
    nse.special[FRIDAY] = fault
    cut_off(phone, nse, 1, while_asking=False)
    nse.special.clear()
    opened_again(phone, nse, 3)
    assert nse.at[1] - nse.at[0] == 60


def test_FEAT248_AC2_TC63_the_time_stands_in_the_database_before_the_file_is_asked(phone):
    nse, seen = Nse(), []

    def asking(_):
        with phone.database.read() as conn:
            seen.append(market_store.pause_of(conn))

    nse.meanwhile = asking
    read(nse.market(phone.database))
    now = int(phone.now.timestamp() * 1000)
    assert set(seen) == {market_store.Pause(now, now + 60_000, refused=False)}


def test_FEAT248_AC2_TC63_without_a_place_for_the_time_nothing_is_asked(phone, monkeypatch, log_lines):
    def full(*_, **__):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(market_store, "pause", full)
    nse = Nse()
    read(nse.market(phone.database))
    assert nse.asked == []
    assert '"job_failed"' in log_lines()


@pytest.mark.parametrize("moved", [dt.timedelta(days=-300), dt.timedelta(minutes=-5), dt.timedelta(days=300)])
def test_FEAT248_XC1_TC64_a_changed_clock_never_makes_the_rest_longer(phone, moved):
    nse = Nse()
    cut_off(phone, nse, 1, while_asking=False)
    phone.now += moved
    opened_again(phone, nse, 0)
    assert len(nse.asked) > 1 and nse.at[1] - nse.at[0] in {0, 60}


def test_FEAT248_AC2_TC63_the_box_says_reading_while_it_rests(phone):
    nse, told = Nse(), []
    cut_off(phone, nse, 1, while_asking=False)
    sleep = nse.sleep

    def resting(seconds):
        told.append(market.reading)
        sleep(seconds)

    market = nse.market(phone.database)
    market.reader()._sleep = resting
    read(market)
    assert told and all(told)


def in_time(seconds):
    return format_datetime(dt.datetime.now(dt.UTC) + dt.timedelta(seconds=seconds), usegmt=True)


@pytest.mark.parametrize(
    ("told", "wait"),
    [
        ("172800", 2 * DAY_S),
        (str(30 * DAY_S), 30 * DAY_S),
        (str(400 * DAY_S), 30 * DAY_S),
        ("9" * 30, 30 * DAY_S),
        ("soon", DAY_S),
        (None, DAY_S),
        (lambda: in_time(3 * DAY_S), 3 * DAY_S),
        (lambda: in_time(90 * DAY_S), 30 * DAY_S),
    ],
    ids=["2 days", "30 days", "400 days", "nonsense", "no time", "nothing", "a date", "a far date"],
)
def test_FEAT248_AC6_TC65_the_full_time_of_nse_counts(phone, told, wait):
    nse = Nse()
    told = told() if callable(told) else told
    nse.special[FRIDAY] = [web_double.Response(429, headers={"Retry-After": told} if told else {})]
    read(nse.market(phone.database))
    with phone.database.read() as conn:
        pause = market_store.pause_of(conn)
    assert pause.refused and abs((pause.until - pause.since) / 1000 - wait) <= 2
    phone.now += dt.timedelta(seconds=wait - 5)
    read(nse.market(phone.database))
    assert nse.asked == [FRIDAY]
    phone.now += dt.timedelta(seconds=8)
    read(nse.market(phone.database))
    assert len(nse.asked) == 31


@pytest.mark.parametrize("days", [1, 2, 30])
def test_FEAT248_XC1_TC66_a_clock_set_back_keeps_the_length_of_the_pause(phone, days):
    nse = Nse()
    nse.special[FRIDAY] = [web_double.Response(429, headers={"Retry-After": str(days * DAY_S)})]
    read(nse.market(phone.database))
    phone.now -= dt.timedelta(days=300)
    read(nse.market(phone.database))
    phone.now += dt.timedelta(days=days, seconds=-1)
    read(nse.market(phone.database))
    assert nse.asked == [FRIDAY]
    phone.now += dt.timedelta(seconds=1)
    read(nse.market(phone.database))
    assert len(nse.asked) > 1


def test_FEAT248_AC6_TC65_the_other_websites_keep_their_day():
    assert client.retry_seconds("172800", WAITS.blocked, WAITS.unknown) == WAITS.blocked == DAY_S
    assert RULES.most_pause_s == 30 * DAY_S
    assert weekdays(FRIDAY, 1) == [FRIDAY]
