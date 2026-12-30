"""The one rule of the two jobs: after the commit, one at a time, a lease, tries that end and a place for what failed."""

import threading

import httpx
import pytest
from backend.src.features.sync import round as rounds
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.shared import jobs
from backend.src.shared.db import answers, failed_jobs
from backend.src.shared.jobs import Fault, Job
from market_help import Nse, read, weekdays
from stored import Phone, d, whole_bond
from test_feat047_sync import GOOD, OTHER, clock, finished, state, sync  # noqa: F401 - a fixture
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


def test_FEAT047_XC6_TC60_the_sync_begins_only_when_the_answer_of_the_tap_is_stored(engine, clock, monkeypatch):  # noqa: F811
    engine.saved(whole_bond("nsdl", GOOD))
    seen, start = [], threading.Thread.start

    def watched(thread):
        if thread.name == "sync":
            seen.append(engine.rows("SELECT count(*) FROM saved_answer WHERE idempotency_key = ?", KEY))
        start(thread)

    monkeypatch.setattr(threading.Thread, "start", watched)
    assert sync(engine, key=KEY).status_code == 200
    finished(engine)
    assert seen == [[(1,)]]


def test_FEAT047_XC6_TC61_without_a_stored_answer_there_is_no_sync(engine, clock, monkeypatch):  # noqa: F811
    engine.saved(whole_bond("nsdl", GOOD))
    runs = "SELECT count(*) FROM fetch_run WHERE trigger_code = 'refreshIcon'"
    before = state(engine)
    with monkeypatch.context() as patch:
        patch.setattr(answers, "keep", lambda *_: 1 // 0)
        assert sync(engine, key=KEY).status_code == 500
    assert (state(engine), engine.rows(runs)) == (before, [(0,)])
    assert sync(engine, key=KEY).json["state"] == "syncing"
    assert finished(engine)["state"] == "success"


def test_FEAT047_XC7_TC62_one_tap_is_one_sync_and_two_syncs_leave_the_same(engine, clock):  # noqa: F811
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


def test_FEAT047_XC8_TC63_a_sync_that_hangs_is_given_up_and_the_next_tap_works(engine, clock):  # noqa: F811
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


def test_FEAT047_XC8_TC64_after_a_stop_nothing_blocks_and_nothing_starts_by_itself(engine, clock):  # noqa: F811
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
def test_FEAT047_XC9_TC65_a_failed_sync_is_kept_until_the_next_good_one(engine, clock, kind, code):  # noqa: F811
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
    nse.special[third] = httpx.ReadTimeout("slow")
    read(nse.market(phone.database))
    first, second = nse.at[-2] - nse.at[-3], nse.at[-1] - nse.at[-2]
    assert 24 <= first <= 36 and 48 <= second <= 72
    assert phone.rows(FAILED) == [(third.isoformat(), "readMarketDays", 3, "timeout")]
    read(nse.market(phone.database))
    assert phone.rows(FAILED) == [(third.isoformat(), "readMarketDays", 6, "timeout")]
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
