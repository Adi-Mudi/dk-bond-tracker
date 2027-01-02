import threading
import uuid

import pytest
from backend.src.features.sync import service
from backend.src.features.sync.gateways.client import SourceFailed
from backend.src.shared.db import answers
from stored import CODES, ISIN, MERGED, OWNER, Listed, d, rated, whole_bond
from watchlist_help import isin_of, tap

GOOD = rated("AA", "care", d(1))
OTHER = isin_of("1A1A")


def sync(engine, **more):
    return engine.ask("refreshWatchlist", "POST", "/watch/refresh", **more)


def state(engine):
    return engine.ask("getSyncState", "GET", "/sync").json


def finished(engine):
    for one in threading.enumerate():
        if one.name == "sync":
            one.join(30)
    return state(engine)


def test_FEAT047_AC1_TC1_a_sync_asks_for_every_watched_bond_once(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD), broker="Grip")
    engine.saved(broker="Zerodha")
    engine.saved(isin=OTHER)
    assert state(engine)["state"] == "synced"
    engine.websites(whole_bond("bondcentral", GOOD, credit_day=7))
    answer = sync(engine)
    assert (answer.status_code, answer.json["state"], answer.json["total"]) == (200, "syncing", 2)
    done = finished(engine)
    assert (done["state"], done["success"], done["done"], done["total"], done["failed"]) == ("success", True, 2, 2, 0)
    assert (done["lastFetched"], done["waitSeconds"]) == ("2026-12-20T06:30:00Z", 60)
    assert engine.rows("SELECT count(*) FROM fetch_run WHERE trigger_code = 'refreshIcon'") == [(2,)]
    assert {one["creditDay"] for one in engine.bonds().json["items"] if one["isin"] == ISIN} == {7}


def test_FEAT047_AC2_TC2_a_second_sync_waits_60_seconds(engine, clock):
    engine.saved()
    sync(engine)
    finished(engine)
    clock.at += 0.5
    early = sync(engine)
    assert (early.status_code, early.headers["Retry-After"]) == (429, "60")
    clock.at += 59
    assert sync(engine).headers["Retry-After"] == "1"
    clock.at += 0.5
    assert state(engine)["waitSeconds"] == 0
    assert sync(engine).status_code == 200


def test_FEAT047_AC3_TC3_without_internet_it_stops_at_the_first_bond(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD))
    engine.saved(isin=OTHER)
    before = engine.bonds().json
    engine.websites(everyone=SourceFailed("unreachable"))
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failure"], done["done"], done["total"]) == ("failure", "noInternet", 1, 2)
    assert (done["error"]["code"], done["success"]) == ("fetchFailed", False)
    assert engine.bonds().json == before


def test_FEAT047_AC3_TC4_websites_that_all_fail_are_named_and_one_good_bond_is_enough(engine, clock):
    engine.saved(whole_bond("nsdl", GOOD))
    engine.saved(isin=OTHER)
    engine.websites(everyone=SourceFailed("timeout"))
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failure"], done["failed"], done["stale"]) == ("failure", "websites", 2, False)
    clock.at += 60
    flags = iter([False, True])

    def turn():
        return whole_bond("nsdl", GOOD) if next(flags, False) else SourceFailed("timeout")

    engine.websites(everyone=SourceFailed("timeout"))
    engine.answers["nsdl"] = turn
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failure"], done["done"], done["failed"]) == ("success", None, 2, 1)


def test_FEAT009_XC48_TC210_a_sync_of_a_bond_nobody_knows_with_one_silent_list_is_red(engine, clock, monkeypatch):
    """Nobody answered fully, so the Sync does not end as a good one; the saved values stay."""
    monkeypatch.setattr(service, "LAST_WEBSITE_S", 0.2)
    engine.saved(whole_bond("nsdl", GOOD))
    before = engine.bonds().json
    over = threading.Event()
    engine.websites()
    engine.answers["bse"] = lambda: over.wait(20) and None
    try:
        sync(engine)
        done = finished(engine)
    finally:
        over.set()
    assert (done["state"], done["failure"], done["failed"]) == ("failure", "websites", 1)
    assert engine.bonds().json == before


def test_FEAT047_AC1_TC5_a_lowered_rating_found_by_the_sync_alerts(engine, clock):
    engine.saved(whole_bond("nse", rated("AA", "care", d(1, 1))))
    engine.websites(whole_bond("nse", rated("AA", "care", d(1, 1)), rated("BB", "care", d(15))))
    sync(engine)
    finished(engine)
    [alert] = engine.alerts().json["items"]
    assert (alert["title"], alert["ratingChange"]["to"]) == ("Danger: CARE lowered it", "BB")
    assert engine.bonds().json["counts"]["ratingLowered"] == 1


def test_FEAT047_XC1_TC6_a_bond_removed_while_it_is_asked_for_leaves_no_trace(engine, clock):
    bond = engine.saved(whole_bond("nsdl", GOOD))
    asked, removed = threading.Event(), threading.Event()

    def slow():
        asked.set()
        removed.wait(10)
        return whole_bond("nsdl", GOOD)

    engine.websites()
    engine.answers["nsdl"] = slow
    sync(engine)
    assert asked.wait(10)
    assert state(engine)["state"] == "syncing"
    assert sync(engine).json["state"] == "syncing"
    assert engine.remove(bond["id"]).status_code == 204
    removed.set()
    done = finished(engine)
    assert (done["state"], done["failed"]) == ("success", 0)
    assert [rows for rows in engine.everything().values() if rows] == []


def test_FEAT047_AC1_TC7_an_empty_watchlist_is_done_at_once(engine, clock):
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["total"], done["done"]) == ("success", 0, 0)


@pytest.mark.parametrize(("fails", "after"), [(True, "failure"), (False, "synced")])
def test_FEAT047_AC4_TC8_after_a_new_start_the_last_result_is_known(engine, clock, fails, after):
    engine.saved(whole_bond("nsdl", GOOD))
    sync(engine)
    last = finished(engine)["lastFetched"]
    if fails:
        clock.at += 60
        engine.phone.now += engine.phone.step
        engine.websites(everyone=SourceFailed("timeout"))
        sync(engine)
        finished(engine)
    engine.start()
    found = state(engine)
    assert (found["state"], found["lastFetched"], found["waitSeconds"], found["stale"]) == (after, last, 0, fails)


def test_FEAT047_XC2_TC9_a_fault_of_the_app_ends_one_bond_only(engine, clock, monkeypatch):
    engine.saved(whole_bond("nsdl", GOOD))

    def fault(*_):
        raise ValueError(f"broken {ISIN}")

    monkeypatch.setattr("backend.src.features.sync.storing.join", fault)
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failure"], done["error"]["code"]) == ("failure", "internal", "internalError")
    assert ISIN not in engine.log_text()
    assert len(CODES) > 5


KEY = tap(3)


def test_FEAT118_AC1_TC1_a_repeat_with_the_same_key_gets_the_same_answer(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    first, again = engine.save(key=KEY), engine.save(key=KEY)
    assert (first.status_code, first.data, first.headers["ETag"]) == (201, again.data, again.headers["ETag"])
    assert engine.rows("SELECT count(*) FROM bond_position") == [(1,)]


def test_FEAT118_AC2_TC2_one_key_for_two_requests_is_422(engine):
    bond = engine.saved(whole_bond("nsdl", GOOD), key=KEY)
    other = engine.save(key=KEY, broker="Grip")
    assert (other.status_code, other.json["code"]) == (422, "validationError")
    assert engine.change(bond["id"], key=KEY, qty=3).status_code == 422
    assert engine.rows("SELECT count(*) FROM bond_position") == [(1,)]


@pytest.mark.parametrize("key", ["", "x", str(uuid.UUID(int=3, version=1)), KEY + "0"])
def test_FEAT118_AC2_TC3_a_write_without_a_right_key_is_400(engine, key):
    answer = engine.ask("createBond", "POST", "/bonds", {"isin": ISIN}, headers={"Idempotency-Key": key})
    assert answer.status_code == 400
    assert engine.rows("SELECT count(*) FROM bond_position") == [(0,)]


def test_FEAT118_AC1_TC4_a_refusal_is_not_remembered(engine):
    engine.fetch(whole_bond("nsdl", rated("BB", "care", d(1))))
    assert engine.save(key=KEY, risk="raised").status_code == 409
    engine.websites(whole_bond("nsdl", rated("BBB", "care", d(2))))
    engine.fetch()
    assert engine.save(key=KEY, risk="raised").status_code == 201


def test_FEAT118_XC1_TC5_every_answer_of_the_day_stays_however_many_there_are(engine):
    engine.fetch(whole_bond("nsdl", GOOD))
    first = engine.save(key=KEY)
    now = answers.time_ms()
    with engine.phone.database.write() as conn:
        for n in range(1000):
            answers.keep(conn, tap(100 + n), answers.SavedAnswer("a" * 64, 204, None), now)
    assert engine.save(broker="Grip").status_code == 201
    again = engine.save(key=KEY)
    assert (again.status_code, again.data) == (201, first.data)
    assert engine.rows("SELECT count(*) FROM saved_answer") == [(1002,)]


BOTH = {"exchange": "BSE, NSE"}
KEPT = tuple(table for table in (*MERGED, *OWNER) if table != "source_snapshot")


def with_a_list(engine):
    """A good Fetch of two watched bonds; NSE gave its list, which stays in memory."""
    engine.saved(whole_bond("bse", GOOD, **BOTH))
    engine.saved(isin=OTHER)
    engine.websites(whole_bond("bse", GOOD, **BOTH))
    engine.answers["nse"] = Listed(whole_bond("nse", exchange="NSE"))


def only_the_list(engine, *kinds):
    """The line is gone; NSE is read from its list."""
    engine.websites(everyone=SourceFailed(kinds[0]))
    engine.answers.update({name: SourceFailed(kind) for name, kind in zip(CODES, kinds, strict=False)})
    engine.answers["nse"] = Listed(whole_bond("nse", exchange="NSE", credit_day=9))


@pytest.mark.parametrize("kinds", [("unreachable",), ("unreachable", "timeout"), ("unreachable", "blocked")])
def test_FEAT047_AC3_TC10_a_kept_list_is_no_internet_and_changes_nothing(engine, clock, kinds):
    with_a_list(engine)
    sync(engine)
    good = finished(engine)
    assert (good["state"], engine.phone.downloads) == ("success", 1)
    before, bonds = engine.phone.content(*KEPT), engine.bonds().json
    clock.at += 60
    engine.phone.now += engine.phone.step
    only_the_list(engine, *kinds)
    sync(engine)
    done = finished(engine)
    assert engine.phone.downloads == 1
    assert (done["state"], done["failure"], done["done"], done["total"]) == ("failure", "noInternet", 1, 2)
    assert done["lastFetched"] == good["lastFetched"]
    assert (engine.phone.content(*KEPT), engine.bonds().json) == (before, bonds)
    assert engine.rows("SELECT count(*) FROM source_snapshot WHERE credit_day = 9") == [(0,)]


def test_FEAT047_AC3_TC11_a_kept_list_is_no_success_when_every_asked_website_failed(engine, clock):
    with_a_list(engine)
    sync(engine)
    good = finished(engine)
    before = engine.phone.content(*KEPT)
    clock.at += 60
    engine.phone.now += engine.phone.step
    only_the_list(engine, "server_error")
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failure"], done["failed"]) == ("failure", "websites", 2)
    assert done["lastFetched"] == good["lastFetched"]
    assert engine.phone.content(*KEPT) == before


def test_FEAT047_AC3_TC12_one_website_that_answers_is_enough_and_the_kept_list_counts_with_it(engine, clock):
    with_a_list(engine)
    sync(engine)
    finished(engine)
    clock.at += 60
    engine.phone.now += engine.phone.step
    only_the_list(engine, "unreachable")
    engine.answers["bse"] = whole_bond("bse", GOOD, **BOTH)
    sync(engine)
    done = finished(engine)
    assert (done["state"], done["failed"], engine.phone.downloads) == ("success", 1, 1)
    assert {one["creditDay"] for one in engine.bonds().json["items"] if one["isin"] == ISIN} == {9}


@pytest.mark.parametrize("kind", ["unreachable", "server_error"])
def test_FEAT042_AC4_TC4_a_fetch_with_only_a_kept_list_is_a_failed_fetch(engine, clock, kind):
    with_a_list(engine)
    assert engine.fetch().status_code == 200
    before = engine.phone.content(*KEPT)
    engine.phone.now += engine.phone.step
    only_the_list(engine, kind)
    answer = engine.fetch()
    assert (answer.status_code, answer.json["code"]) == (502, "fetchFailed")
    assert engine.phone.content(*KEPT) == before
