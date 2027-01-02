"""The switch of the app lock in the running engine: off for good, or a pause that ends by itself (FEAT-157, CR-API-39)."""

import datetime as dt
import sqlite3

import pytest
from backend.src.features.settings import service
from backend.src.features.settings.rules import PhoneClock
from backend.src.shared.db import settings_row
from goals_help import at_once, places
from test_feat009_lookup import events
from test_feat088_eye import change, prefs, row
from watchlist_help import tap

MINUTE = 60_000
DAY = 24 * 60
NOW = 1_798_600_000_000  # a phone that runs for two hours
RUNS = 120 * MINUTE
REFUSED = 422
WRONG_FORM = 400
UNKNOWN = 401


class Phone:
    """The two clocks of the phone: the one the owner can set, and the time since its start."""

    def __init__(self):
        self.wall, self.runs = NOW, RUNS

    def clock(self):
        return PhoneClock(self.wall, self.runs)

    def wait(self, minutes):
        self.wall += round(minutes * MINUTE)
        self.runs += round(minutes * MINUTE)

    def set_clock(self, minutes):
        self.wall += round(minutes * MINUTE)

    def start_again(self, off=0.5):
        self.wall += round(off * MINUTE)
        self.runs = 0


@pytest.fixture
def phone(monkeypatch):
    one = Phone()
    monkeypatch.setattr(service, "phone_clock", one.clock)
    return one


def lock(engine):
    """On, off, or the minute at which the pause ends."""
    found = prefs(engine).json
    return found["lockPausedUntil"] or ("on" if found["biometricLock"] else "off")


def utc(ms):
    return dt.datetime.fromtimestamp(ms // 1000, dt.UTC).isoformat().replace("+00:00", "Z")


def pause(engine, minutes, **more):
    return change(engine, {"lockPauseMinutes": minutes, **more})


def test_FEAT157_TC1_the_lock_is_on_at_the_first_start(engine):
    assert lock(engine) == "on"


@pytest.mark.parametrize("minutes", [1, 60, 330, DAY])
def test_FEAT157_TC2_a_pause_says_its_end_and_ends_by_itself(engine, phone, minutes):
    answer = pause(engine, minutes)
    end = utc(NOW + minutes * MINUTE)
    assert (answer.status_code, answer.json["lockPausedUntil"], answer.json["biometricLock"]) == (200, end, True)
    phone.wait(minutes - 0.01)
    assert lock(engine) == end
    written = row(engine)
    phone.wait(0.01)
    assert lock(engine) == "on"
    assert row(engine) == written  # the end needs no write, so nothing can go wrong there


@pytest.mark.parametrize("minutes", [0, -1, DAY + 1, 1.5, "60", True])
def test_FEAT157_TC3_a_pause_is_1_minute_to_24_hours(engine, phone, minutes):
    before = row(engine)
    assert pause(engine, minutes).status_code == WRONG_FORM
    assert row(engine) == before


def test_FEAT157_TC4_a_pause_lives_when_the_app_is_closed(engine, phone):
    pause(engine, 60)
    engine.start()
    phone.wait(59)
    assert lock(engine) == utc(NOW + 60 * MINUTE)
    phone.wait(1)
    assert lock(engine) == "on"


def test_FEAT157_TC5_resume_ends_the_pause_at_once(engine, phone):
    pause(engine, 60)
    assert pause(engine, None).json["lockPausedUntil"] is None
    assert lock(engine) == "on"
    before = row(engine)
    pause(engine, None)  # a second tap finds nothing to do
    assert row(engine) == before


def test_FEAT157_TC6_off_stays_off_until_it_is_turned_on(engine, phone):
    change(engine, {"biometricLock": False})
    phone.wait(40 * DAY)
    phone.start_again()
    engine.start()
    assert lock(engine) == "off"
    change(engine, {"biometricLock": True})
    assert lock(engine) == "on"


@pytest.mark.parametrize("on", [True, False])
def test_FEAT157_TC6_on_and_off_end_a_pause(engine, phone, on):
    pause(engine, 60)
    change(engine, {"biometricLock": on})
    assert lock(engine) == ("on" if on else "off")
    assert engine.rows("SELECT lock_pause_ends_at, lock_pause_boot_at FROM app_settings") == [(None, None)]


def test_FEAT157_TC7_a_lock_that_is_off_cannot_be_paused(engine, phone):
    """Else a pause would turn a lock on that the owner turned off."""
    change(engine, {"biometricLock": False})
    before = row(engine)
    for body in ({"lockPauseMinutes": 60}, {"lockPauseMinutes": 60, "biometricLock": False}):
        answer = change(engine, body)
        assert (answer.status_code, places(answer)) == (REFUSED, ["/lockPauseMinutes"])
    assert row(engine) == before
    assert pause(engine, 60, biometricLock=True).json["lockPausedUntil"] == utc(NOW + 60 * MINUTE)


@pytest.mark.parametrize("moved", [-10_000, -60, -5, -1, 1, 5, 59, 61, 10_000])
def test_FEAT157_TC8_a_clock_that_somebody_sets_ends_the_pause(engine, phone, moved):
    pause(engine, 60)
    phone.wait(1)
    phone.set_clock(moved)
    assert lock(engine) == "on"


def test_FEAT157_TC8_many_small_steps_back_never_make_it_longer(engine, phone):
    pause(engine, 60)
    for _ in range(59):
        phone.wait(1)
        phone.set_clock(-0.008)
    assert lock(engine) != "on"
    phone.wait(1)
    assert lock(engine) == "on"


@pytest.mark.parametrize("seconds", [-20, -2, 2, 20])
def test_FEAT157_TC9_a_correction_by_the_network_keeps_the_pause(engine, phone, seconds):
    pause(engine, 60)
    phone.wait(10)
    phone.set_clock(seconds / 60)
    assert lock(engine) == utc(NOW + 60 * MINUTE)


@pytest.mark.parametrize("runs", [1, 120, 20 * DAY])
def test_FEAT157_TC10_a_restart_of_the_phone_ends_the_pause(engine, phone, runs):
    phone.runs = runs * MINUTE
    pause(engine, DAY)
    phone.start_again()
    assert lock(engine) == "on"
    phone.wait(5)
    assert lock(engine) == "on"


def test_FEAT157_TC10_a_restart_with_a_clock_set_back_ends_it_too(engine, phone):
    pause(engine, DAY)
    phone.wait(30)
    phone.start_again()
    phone.set_clock(-31)
    assert lock(engine) == "on"


@pytest.mark.parametrize(
    "broken",
    [
        {"lock_pause_ends_at": NOW + 30 * DAY * MINUTE},
        {"lock_pause_ends_at": 1},
        {"lock_pause_boot_at": 1},
        {"lock_pause_boot_at": NOW + DAY * MINUTE},
    ],
)
def test_FEAT157_TC11_a_damaged_pause_is_no_pause(engine, phone, broken):
    pause(engine, 60)
    for name, value in broken.items():
        engine.phone.run(f"UPDATE app_settings SET {name} = {value}")  # noqa: S608 - names of this file
    assert lock(engine) == "on"


def test_FEAT157_TC13_a_change_on_an_older_state_is_refused(engine, phone):
    old = prefs(engine).headers["ETag"]
    pause(engine, 60)
    assert change(engine, {"biometricLock": False}, old).status_code == 412
    assert lock(engine) == utc(NOW + 60 * MINUTE)


def test_FEAT157_TC14_the_log_names_the_setting_and_never_its_value(engine, phone, tmp_path):
    change(engine, {"hideAmounts": True})
    assert not events(tmp_path, "settings_changed")
    for body in (
        {"lockPauseMinutes": 77},
        {"lockPauseMinutes": None},
        {"biometricLock": False},
        {"biometricLock": True},
    ):
        change(engine, body)
        change(engine, {"biometricLock": True} if body == {"biometricLock": True} else {})  # no change, no line
    found = events(tmp_path, "settings_changed")
    assert [(line["level"], line["setting"]) for line in found] == [("INFO", "app_lock")] * 4
    usual = {"ts", "level", "severityNumber", "event", "service", "logSchema", "requestId"}
    assert all(set(line) - usual == {"setting"} for line in found)


def test_FEAT157_TC17_a_double_tap_and_two_changes_at_once(engine, phone):
    first = change(engine, {"lockPauseMinutes": 60}, key=tap(1))
    phone.wait(5)
    assert change(engine, {"lockPauseMinutes": 60}, key=tap(1)).data == first.data
    assert lock(engine) == utc(NOW + 60 * MINUTE)
    both = [lambda: change(engine, {"biometricLock": False}), lambda: change(engine, {"hideAmounts": True})]
    assert at_once(*both) == [200, 200]
    assert (lock(engine), prefs(engine).json["hideAmounts"]) == ("off", True)


def test_FEAT157_TC18_a_full_phone_keeps_the_lock_as_it_was(engine, phone, monkeypatch, tmp_path):
    def stop(*_):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(settings_row, "keep_lock", stop)
    for body in ({"biometricLock": False}, {"lockPauseMinutes": 60}):
        assert change(engine, {"hideAmounts": True, **body}).status_code == 500
    assert (lock(engine), prefs(engine).json["hideAmounts"]) == ("on", False)
    assert not events(tmp_path, "settings_changed")


def test_FEAT157_TC19_the_real_clocks_of_this_machine(engine):
    """No clock of a test here: the time since the start of the machine is read, and the pause runs."""
    clock = service.phone_clock()
    assert 0 < clock.runs_ms < clock.wall_ms
    assert pause(engine, 1).json["lockPausedUntil"]
    assert lock(engine) != "on"


@pytest.mark.parametrize("headers", [{}, {"X-DKBT-Nonce": "x" * 43}])
def test_FEAT157_TC33_without_the_key_of_the_engine_nothing_is_told(engine, headers):
    before, client = row(engine), engine.app.test_client()
    assert client.get("/prefs", headers=headers).status_code == UNKNOWN
    for body in ({"lockPauseMinutes": 60}, {"biometricLock": False}):
        assert client.patch("/prefs", json=body, headers=headers).status_code == UNKNOWN
    assert row(engine) == before


def test_FEAT157_TC41_the_row_of_the_lock_cannot_go_and_without_it_nothing_is_told(engine, phone):
    """A new row names no lock and is locked (TC1). A lost one is an error, and the app takes an error for a lock that is on."""
    with pytest.raises(sqlite3.IntegrityError, match="never deleted"):
        engine.phone.run("DELETE FROM app_settings")
    engine.phone.run("DROP TRIGGER tr_app_settings_bd_single_row")
    engine.phone.run("DELETE FROM app_settings")
    answer = prefs(engine)
    assert answer.status_code == 500
    assert "biometricLock" not in answer.text
