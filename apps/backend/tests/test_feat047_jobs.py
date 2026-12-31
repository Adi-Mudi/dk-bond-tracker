"""The one rule of the two jobs: after the commit, one at a time, a lease, tries that end and a place for what failed."""

import contextlib
import dataclasses
import datetime as dt
import socket
import threading
import time
from types import SimpleNamespace

import pytest
import web_double
from backend.src.features.sync import market_store, storing
from backend.src.features.sync import round as rounds
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.features.sync.gateways.nse import day_files
from backend.src.shared import jobs
from backend.src.shared.db import answers, failed_jobs
from backend.src.shared.jobs import Fault, Job
from market_help import RULES, START, Nse, read, weekdays
from stored import ISIN, Phone, d, whole_bond
from test_feat047_sync import GOOD, OTHER, finished, state, sync
from watchlist_help import tap

FRIDAY = d(18)
KEY = tap(41)
DAY_MS = 24 * 60 * 60 * 1000
FAILED = "SELECT job_key, job_type, attempt_number, error_code FROM failed_job ORDER BY job_key"


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


class Hands:
    """A clock that moves by hand."""

    at = 0.0

    def __call__(self):
        return self.at


def job_of(phone):
    hands = Hands()
    return Job(phone.database, "sync", "sync", 100.0, hands), hands


def test_FEAT047_XC6_TC60_the_sync_begins_only_when_the_answer_of_the_tap_is_stored(engine, clock, monkeypatch):
    engine.saved(whole_bond("nsdl", GOOD))
    seen, run = [], rounds.SyncRound._run

    def watched(self, turn, bonds):
        seen.append(engine.rows("SELECT count(*) FROM saved_answer WHERE idempotency_key = ?", KEY))
        return run(self, turn, bonds)

    monkeypatch.setattr(rounds.SyncRound, "_run", watched)
    assert sync(engine, key=KEY).status_code == 200
    finished(engine)
    assert seen == [[(1,)]]


def test_FEAT047_XC6_TC61_without_a_stored_answer_there_is_no_sync(engine, clock, monkeypatch):
    engine.saved(whole_bond("nsdl", GOOD))
    runs = "SELECT count(*) FROM fetch_run WHERE trigger_code = 'refreshIcon'"
    before = state(engine)
    with monkeypatch.context() as patch:
        patch.setattr(answers, "keep", lambda *_: 1 // 0)
        assert sync(engine, key=KEY).status_code == 500
    assert (state(engine), engine.rows(runs)) == (before, [(0,)])
    assert sync(engine, key=KEY).json["state"] == "syncing"
    assert finished(engine)["state"] == "success"


def test_FEAT047_XC7_TC62_one_tap_is_one_sync_and_two_syncs_leave_the_same(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD))
    first = sync(engine, key=KEY)
    finished(engine)
    before, runs = engine.bonds().json, engine.rows("SELECT count(*) FROM fetch_run")
    clock.at += 60
    again = sync(engine, key=KEY)
    finished(engine)
    assert (again.data, engine.rows("SELECT count(*) FROM fetch_run")) == (first.data, runs)
    sync(engine, key=tap(42))
    assert finished(engine)["state"] == "success"
    assert engine.bonds().json == before


def test_FEAT047_XC8_TC63_a_sync_that_hangs_is_given_up_and_the_next_tap_works(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD))
    engine.saved(isin=OTHER)
    asked, go = threading.Event(), threading.Event()

    def hangs():
        asked.set()
        go.wait(20)
        return whole_bond("nsdl", GOOD)

    engine.websites()
    engine.answers["nsdl"] = hangs
    sync(engine, key=KEY)
    assert asked.wait(20)
    [old] = [one for one in threading.enumerate() if one.name == "sync"]
    clock.at += rounds.LEASE_S
    assert state(engine)["state"] == "syncing"
    clock.at += 1
    dead = state(engine)
    assert (dead["state"], dead["failure"], dead["done"]) == ("failure", "internal", 0)
    assert engine.rows(FAILED) == [(KEY, "sync", 1, "tookTooLong")]
    assert '"job_timeout"' in engine.log_text()
    engine.websites(whole_bond("nsdl", GOOD))
    assert sync(engine, key=tap(42)).json["state"] == "syncing"
    go.set()
    done = finished(engine)
    old.join(20)
    assert (done["state"], done["done"], done["total"]) == ("success", 2, 2)
    assert (state(engine), engine.rows(FAILED)) == (done, [])


def test_FEAT047_XC8_TC64_after_a_stop_nothing_blocks_and_nothing_starts_by_itself(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD))
    asked, go = threading.Event(), threading.Event()

    def hangs():
        asked.set()
        go.wait(20)
        return None

    engine.websites()
    engine.answers["nsdl"] = hangs
    sync(engine, key=KEY)
    assert asked.wait(20)
    runs = engine.rows("SELECT count(*) FROM fetch_run")
    engine.start()
    assert (state(engine)["state"], engine.rows("SELECT count(*) FROM fetch_run")) == ("synced", runs)
    engine.websites(whole_bond("nsdl", GOOD))
    assert sync(engine, key=tap(42)).json["state"] == "syncing"
    go.set()
    assert finished(engine)["state"] == "success"


@pytest.mark.parametrize(("kind", "code"), [("unreachable", "noInternet"), ("timeout", "websites")])
def test_FEAT047_XC9_TC65_a_failed_sync_is_kept_until_the_next_good_one(engine, clock, kind, code):
    engine.saved(whole_bond("nsdl", GOOD))
    engine.websites(everyone=SourceFailed(kind))
    sync(engine, key=KEY)
    finished(engine)
    assert engine.rows(FAILED) == [(KEY, "sync", 1, code)]
    engine.start()
    assert engine.rows(FAILED) == [(KEY, "sync", 1, code)]
    clock.at += 60
    engine.websites(whole_bond("nsdl", GOOD))
    sync(engine, key=tap(42))
    assert finished(engine)["state"] == "success"
    assert engine.rows(FAILED) == []


def test_FEAT047_XC9_TC66_a_failed_job_goes_after_30_days(phone):
    now = answers.time_ms()
    ages = {
        "a day old..": DAY_MS,
        "30 days old": 30 * DAY_MS - 60_000,
        "31 days old": 31 * DAY_MS,
        "from later": -31 * DAY_MS,
    }
    with phone.database.write() as conn:
        for key, age in ages.items():
            failed_jobs.keep(conn, failed_jobs.FailedJob(key, "sync", 1, "websites", now - age))
    jobs.clean_up(phone.database)
    assert [row[0] for row in phone.rows(FAILED)] == ["30 days old", "a day old.."]


def test_FEAT248_XC9_TC67_a_reading_that_is_given_up_is_kept_with_its_day_and_its_tries(phone):
    nse = Nse()
    third = weekdays(FRIDAY, 3)[2]
    nse.special[third] = web_double.ReadTimeout("slow")
    read(nse.market(phone.database))
    first, second = nse.at[-2] - nse.at[-3], nse.at[-1] - nse.at[-2]
    assert 24 <= first <= 36 and 48 <= second <= 72
    assert phone.rows(FAILED) == [(third.isoformat(), "readMarketDays", 3, "timeout")]
    read(nse.market(phone.database))
    assert phone.rows(FAILED) == [(third.isoformat(), "readMarketDays", 4, "timeout")], "then one try a tap"
    nse.special.clear()
    read(nse.market(phone.database))
    assert phone.rows(FAILED) == []


@pytest.mark.parametrize(("answer", "code"), [(403, "blocked"), (302, "changed")])
def test_FEAT248_XC9_TC68_a_refusal_and_a_changed_file_are_kept_too(phone, answer, code):
    nse = Nse()
    nse.special[FRIDAY] = answer
    read(nse.market(phone.database))
    assert phone.rows(FAILED) == [(FRIDAY.isoformat(), "readMarketDays", 1, code)]


def test_FEAT248_XC9_TC69_a_reading_that_was_given_up_asks_for_nothing_more(phone):
    nse = Nse()
    market = nse.market(phone.database)
    told = []

    def hangs(on):
        if len(nse.asked) == 2:
            nse.seconds += 1000
            told.append(market.reading)

    nse.meanwhile = hangs
    read(market)
    assert told == [False]
    assert nse.asked == weekdays(FRIDAY, 2)
    assert [row[1:] for row in phone.rows(FAILED)] == [("readMarketDays", 1, "tookTooLong")]


def test_FEAT047_XC8_TC72_a_job_runs_once_at_a_time_and_a_fault_frees_it(phone):
    job, hands = job_of(phone)
    begun, go = threading.Event(), threading.Event()

    def work(_):
        begun.set()
        go.wait(20)
        raise ValueError("broken")

    assert job.start(KEY, work)
    assert begun.wait(20)
    assert not job.start(tap(42), lambda _: None)
    go.set()
    job.worker.join(20)
    assert not job.running()
    assert phone.rows(FAILED) == [(KEY, "sync", 1, "internalError")]
    assert job.start(tap(42), lambda _: Fault("websites"))
    job.worker.join(20)
    assert [row[0] for row in phone.rows(FAILED)] == sorted([KEY, tap(42)])


def hanging(day):
    """A website that answers only when it is allowed to: the answer, whether it was asked, and the permission."""
    asked, go = threading.Event(), threading.Event()

    def answer():
        asked.set()
        assert go.wait(20)
        return whole_bond("nsdl", GOOD, credit_day=day)

    return answer, asked, go


def test_FEAT047_XC6_TC73_a_phone_without_a_free_thread_stores_nothing_and_the_next_tap_works(
    engine, clock, monkeypatch
):
    engine.saved(whole_bond("nsdl", GOOD))
    before, start = state(engine), threading.Thread.start

    def full(thread):
        if thread.name == "sync":
            raise RuntimeError("can't start new thread")
        start(thread)

    with monkeypatch.context() as patch:
        patch.setattr(threading.Thread, "start", full)
        assert sync(engine, key=KEY).status_code == 500
    assert state(engine) == before
    assert engine.rows("SELECT count(*) FROM saved_answer WHERE idempotency_key = ?", KEY) == [(0,)]
    assert sync(engine, key=KEY).json["state"] == "syncing"
    assert finished(engine)["state"] == "success"


def test_FEAT047_XC8_TC74_a_late_sync_writes_nothing_over_the_new_one(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD, credit_day=5))
    answer, asked, go = hanging(11)
    engine.websites()
    engine.answers["nsdl"] = answer
    sync(engine, key=KEY)
    assert asked.wait(20)
    [old] = [one for one in threading.enumerate() if one.name == "sync"]
    clock.at += rounds.LEASE_S + 1
    assert state(engine)["state"] == "failure"
    engine.websites(whole_bond("nsdl", GOOD, credit_day=22))
    sync(engine, key=tap(42))
    for one in threading.enumerate():
        if one.name == "sync" and one is not old:
            one.join(20)
    new = engine.everything()
    assert engine.bonds().json["items"][0]["creditDay"] == 22
    go.set()
    old.join(20)
    assert not old.is_alive()
    assert engine.everything() == new


def test_FEAT047_XC8_TC74_a_late_sync_writes_nothing_when_no_new_one_runs(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD, credit_day=5))
    before, runs = engine.everything(), engine.rows("SELECT count(*) FROM fetch_run")
    answer, asked, go = hanging(11)
    engine.websites()
    engine.answers["nsdl"] = answer
    sync(engine, key=KEY)
    assert asked.wait(20)
    [old] = [one for one in threading.enumerate() if one.name == "sync"]
    clock.at += rounds.LEASE_S + 1
    assert state(engine)["state"] == "failure"
    go.set()
    old.join(20)
    assert (engine.everything(), engine.rows("SELECT count(*) FROM fetch_run")) == (before, runs)


@pytest.mark.parametrize("midnight", [False, True])
def test_FEAT047_XC8_TC75_an_older_fetch_never_goes_over_a_newer_one(phone, midnight):
    phone.step *= 0
    phone.fetch(whole_bond("nsdl", GOOD, credit_day=5))
    answer, asked, go = hanging(11)
    late = []
    phone.now += dt.timedelta(minutes=1)
    old = threading.Thread(target=lambda: late.append(phone.service({"nsdl": answer}).look_up(ISIN)))
    old.start()
    assert asked.wait(20)
    phone.now += dt.timedelta(seconds=5)
    phone.fetch(whole_bond("nsdl", GOOD, credit_day=22))
    if midnight:  # the raw answers of the newer Fetch are gone already
        phone.run("DELETE FROM source_snapshot")
    stored = phone.content("bond_instrument", "instrument_rating", "instrument_change", "source_snapshot")
    phone.now += dt.timedelta(seconds=5)
    go.set()
    old.join(20)
    assert phone.content(*stored) == stored
    assert late[0].facts.credit_day == 22


def test_FEAT047_XC8_TC75_a_clock_that_was_set_back_never_stops_a_fetch(phone):
    phone.fetch(whole_bond("nsdl", GOOD, credit_day=5))
    phone.now -= dt.timedelta(days=2)
    assert phone.fetch(whole_bond("nsdl", GOOD, credit_day=22)).facts.credit_day == 22
    assert phone.rows("SELECT credit_day FROM bond_instrument") == [(22,)]


def test_FEAT248_XC9_TC76_a_reading_that_was_given_up_never_goes_on_beside_the_new_one(phone):
    nse = Nse()
    market = nse.market(phone.database)
    hung, go, by = threading.Event(), threading.Event(), []

    def meanwhile(on):
        by.append((threading.current_thread(), on))
        if len(by) == 2:
            hung.set()
            assert go.wait(20)
        if len(by) == 5:  # the new reading holds the turn, and the old one wakes up
            go.set()
            by[0][0].join(20)
            assert not by[0][0].is_alive()

    nse.meanwhile = meanwhile
    START(market)
    assert hung.wait(20)
    nse.seconds += 1000
    assert market.reading is False
    read(market)
    first = by[0][0]
    assert [on for thread, on in by if thread is first] == weekdays(FRIDAY, 2)
    assert [on for thread, on in by if thread is not first] == weekdays(FRIDAY, 30)[1:]
    assert phone.rows(FAILED) == []


@pytest.mark.parametrize("starts", [0, 5])
def test_FEAT248_XC9_TC77_a_silent_nse_gets_at_most_two_repeats_however_often_the_owner_taps(phone, starts):
    nse = Nse()
    nse.special = {on: web_double.ReadTimeout("slow") for on in weekdays(FRIDAY, 40)}
    for _ in range(starts):  # after a new start of the app
        read(nse.market(phone.database))
    market = nse.market(phone.database)
    for _ in range(25):  # in the running app: more taps than the twenty calls that earn the whole reserve
        read(market)
    assert len(nse.asked) == starts + 25 + 2


@pytest.mark.parametrize(("good", "repeats"), [(8, 0), (9, 1)])
def test_FEAT248_XC9_TC77_after_a_silence_only_ten_calls_earn_a_repeat(phone, good, repeats):
    nse, days = Nse(), weekdays(FRIDAY, 40)
    nse.special = {on: web_double.ReadTimeout("slow") for on in days}
    read(nse.market(phone.database))
    nse.asked.clear()
    nse.special = {on: web_double.ReadTimeout("slow") for on in days[good:]}
    read(nse.market(phone.database))
    assert nse.asked == [*days[:good], *[days[good]] * (1 + repeats)], "the silent call is the last of the ten"


def test_FEAT248_XC9_TC77_a_file_that_comes_only_with_the_repeat_uses_the_reserve_over_new_starts(phone):
    nse = Nse()
    read(nse.market(phone.database))
    newest = nse.asked[0]
    nse.asked.clear()
    for _ in range(20):  # each time a new start, and the first try gets no answer
        with phone.database.write() as conn:
            conn.execute("DELETE FROM market_day WHERE trade_on = ?", (newest.isoformat(),))
        nse.special = {newest: [web_double.ReadTimeout("slow")]}
        read(nse.market(phone.database))
        read(nse.market(phone.database))  # the owner taps once more
    files = 20 * 2 - 1  # the first start had its repeat, so nothing was missing for the second tap
    assert len(nse.asked) <= files + files // 10 + 2


def test_FEAT248_XC9_TC77_a_refusal_stays_a_refusal(phone):
    now_ms = storing.in_ms(storing.now())
    with phone.database.write() as conn:
        market_store.pause(conn, now_ms, now_ms + 9000, refused=True)
        market_store.note_repeats(conn, "nse", now_ms + 5, used=True)
    with phone.database.read() as conn:
        assert market_store.pause_of(conn) == market_store.Pause(now_ms, now_ms + 9000, refused=True)
        assert market_store.asked_again(conn)["nse"]


def test_FEAT248_XC9_TC77_a_noted_repeat_is_no_refusal(phone):
    now_ms = storing.in_ms(storing.now())
    with phone.database.write() as conn:
        market_store.note_repeats(conn, "nse", now_ms, used=True)
        market_store.pause(conn, now_ms, now_ms + 9000, refused=False)
    with phone.database.read() as conn:
        assert market_store.pause_of(conn).refused is False
        assert market_store.asked_again(conn)["nse"]


def test_FEAT248_XC9_TC77_repeats_between_good_files_are_few_too(phone):
    nse = Nse()
    nse.special = {on: [web_double.ReadTimeout("slow")] for on in weekdays(FRIDAY, 30)}
    read(nse.market(phone.database))
    assert nse.asked == [day for on in weekdays(FRIDAY, 3) for day in (on, on)][:5]


def test_FEAT248_XC9_TC78_a_file_that_drips_has_a_whole_time(phone, monkeypatch):
    seconds = [0.0]

    def drip():
        while True:
            seconds[0] += 7
            yield b"x"

    monkeypatch.setattr(day_files, "time", SimpleNamespace(monotonic=lambda: seconds[0]))
    files = day_files.DayFiles(RULES, web_double.MockTransport(lambda _: web_double.Response(200, content=drip())))
    with pytest.raises(day_files.TryAgain, match="too slow"):
        files.read(FRIDAY)
    assert RULES.whole_s < seconds[0] <= RULES.whole_s + RULES.timeout_s


def test_FEAT248_XC9_TC78_a_head_that_drips_has_the_same_whole_time_and_the_next_try_works():
    slow = [True, False]

    def answers(server):
        for drips in slow:
            line, _ = server.accept()
            with line:
                line.recv(4096)
                line.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nX-A: ")
                with contextlib.suppress(OSError):
                    for _ in range(100 * drips):
                        line.sendall(b"x")
                        time.sleep(0.1)
                    line.sendall(b"x\r\n\r\nok")

    with socket.create_server(("127.0.0.1", 0)) as server:
        threading.Thread(target=answers, args=(server,), daemon=True).start()
        files = day_files.DayFiles(dataclasses.replace(RULES, timeout_s=2, whole_s=1))
        address = web_double.URL(f"http://127.0.0.1:{server.getsockname()[1]}/file")
        began = time.monotonic()
        with pytest.raises(day_files.TryAgain):
            files._ask(address)
        assert time.monotonic() - began < 4
        assert files._ask(address)[::2] == (200, b"ok")


def test_FEAT009_XC45_TC194_the_housekeeping_after_a_fetch_waits_for_nobody(phone, monkeypatch):
    waits, connect = [], type(phone.database).connect

    def watched(self, read_only=False):
        conn = connect(self, read_only)
        conn.set_trace_callback(lambda text: waits.append(text) if "busy_timeout" in text else None)
        return conn

    monkeypatch.setattr(type(phone.database), "connect", watched)
    phone.fetch(whole_bond("nsdl", GOOD))
    assert waits[0].endswith("= 3000")
    assert waits[1:] and all(one.endswith("= 0") for one in waits[1:])
