"""The switch of the app lock in the running engine: off for good, or a pause that ends by itself (FEAT-157, CR-API-39)."""

import datetime as dt
import sqlite3
import time
from contextlib import closing

import pytest
from backend.src.features.settings import service
from backend.src.features.settings.rules import PhoneClock
from backend.src.shared.db import settings_row
from goals_help import at_once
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
    """The two clocks of the phone: the one the owner can set, and the time since its start. Android counts its starts."""

    def __init__(self, engine):
        self.engine, self.wall, self.runs = engine, NOW, RUNS

    def clock(self, starts):
        return PhoneClock(self.wall, self.runs, starts)

    def wait(self, minutes):
        self.wall += round(minutes * MINUTE)
        self.runs += round(minutes * MINUTE)

    def set_clock(self, minutes):
        self.wall += round(minutes * MINUTE)

    def start_again(self, off=0.5, runs=0.0):
        """The phone is off for a while, and the app opens when it runs again for `runs` minutes."""
        self.wall += round((off + runs) * MINUTE)
        self.runs = round(runs * MINUTE)
        self.engine.starts = str(int(self.engine.starts) + 1)
        self.engine.start()


@pytest.fixture
def phone(engine, monkeypatch):
    one = Phone(engine)
    monkeypatch.setattr(service, "phone_clock", one.clock)
    return one


def lock(engine):
    """On, off, or the minute at which the pause ends."""
    found = prefs(engine).json
    return found["lockPausedUntil"] or ("on" if found["biometricLock"] else "off")


EMPTY = (None, None, None)


def stored(engine):
    (found,) = engine.rows("SELECT lock_pause_ends_at, lock_pause_boot_at, lock_pause_boot_number FROM app_settings")
    return tuple(found)


def logged(folder):
    """All that the engine wrote into its log; no file or an empty one proves nothing."""
    text = "".join(file.read_text(encoding="utf-8") for file in folder.rglob("*.jsonl*"))
    assert text, "the engine wrote no log"
    return text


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
    phone.wait(0.01)
    assert lock(engine) == "on"
    assert stored(engine) == EMPTY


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
    assert stored(engine) == EMPTY


def test_FEAT157_TC7_a_lock_that_is_off_cannot_be_paused(engine, phone, tmp_path):
    """Else a pause would turn a lock on that the owner turned off."""
    change(engine, {"biometricLock": False})
    before = row(engine)
    for body in ({"lockPauseMinutes": 60}, {"lockPauseMinutes": 60, "biometricLock": False}):
        answer = change(engine, body)
        assert (answer.status_code, answer.json["detail"]) == (REFUSED, "The app lock cannot be paused now.")
    assert row(engine) == before
    assert "lockPause" not in logged(tmp_path)  # a field name there would tell that the lock is off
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
        {"lock_pause_boot_number": 0},
        {"lock_pause_boot_number": 8},
    ],
)
def test_FEAT157_TC11_a_damaged_pause_is_no_pause(engine, phone, broken):
    pause(engine, 60)
    for name, value in broken.items():
        engine.phone.run(f"UPDATE app_settings SET {name} = {value}")  # noqa: S608 - names of this file
    assert (lock(engine), stored(engine)) == ("on", EMPTY)


@pytest.mark.parametrize("beside", [-1, -0.1, 0, 0.1, 1])
@pytest.mark.parametrize("minutes", [0.5, 30])
def test_FEAT157_TC46_a_restart_with_the_clock_at_the_old_start_ends_the_pause(engine, phone, minutes, beside):
    """Somebody sets the clock to the old start and the minutes since the restart: both clocks fit, the counter does not."""
    began = phone.wall - phone.runs
    pause(engine, 60)  # short enough that nothing but the counter notices it
    phone.wait(40)
    phone.start_again(runs=minutes)
    phone.wall = began + phone.runs + round(beside * MINUTE)
    phone.runs = max(phone.runs, 1)
    assert (lock(engine), stored(engine)) == ("on", EMPTY)
    phone.wall = began + phone.runs
    assert lock(engine) == "on"  # a pause that is over never comes back


def test_FEAT157_TC46_five_days_later_it_does_not_come_back(engine, phone):
    began = phone.wall - phone.runs
    pause(engine, DAY)
    phone.start_again(off=5 * DAY, runs=130)
    phone.wall = began + phone.runs
    assert lock(engine) == "on"


@pytest.mark.parametrize("minutes", [1, 120, 121])
def test_FEAT157_TC46_a_phone_that_starts_at_the_same_date_each_time(engine, phone, minutes):
    """No network and no battery for the clock: after each start it is the same day and minute."""
    began = phone.wall - phone.runs
    for _ in range(2):
        pause(engine, 60)
        assert lock(engine) != "on"
        phone.start_again(runs=minutes)
        phone.wall = began + phone.runs
        assert lock(engine) == "on"


@pytest.mark.parametrize("starts", ["", "-1", "1.5", "x", " 7", "٧", "9" * 30])
def test_FEAT157_TC53_without_the_number_of_starts_no_pause_runs(engine, phone, tmp_path, starts):
    pause(engine, 60)
    engine.starts = starts
    engine.start()
    assert (lock(engine), stored(engine)) == ("on", EMPTY)
    before = row(engine)
    assert pause(engine, 60).status_code == REFUSED
    assert row(engine) == before
    assert change(engine, {"biometricLock": False}).status_code == 200  # the rest of the switch works
    assert lock(engine) == "off"


def test_FEAT157_TC53_the_number_zero_is_a_number(engine, phone):
    engine.starts = "0"
    engine.start()
    pause(engine, 60)
    assert lock(engine) == utc(NOW + 60 * MINUTE)


def test_FEAT157_TC53_the_number_is_never_in_the_log(engine, phone, tmp_path):
    engine.starts = "1735197351"  # so long that no time and no id holds it by chance
    engine.start()
    pause(engine, 60)
    phone.start_again()
    lock(engine)
    assert "173519735" not in logged(tmp_path)


def test_FEAT157_TC54_a_full_phone_cannot_empty_it_and_is_locked(engine, phone, monkeypatch):
    def stop(*_):
        raise sqlite3.OperationalError("database or disk is full")

    pause(engine, 60)
    phone.wait(60)
    with monkeypatch.context() as full:
        full.setattr(settings_row, "keep_lock", stop)
        assert lock(engine) == "on"
    assert stored(engine) != EMPTY
    assert (lock(engine), stored(engine)) == ("on", EMPTY)


def test_FEAT157_TC54_a_busy_file_cannot_empty_it_and_is_locked(engine, phone):
    """Another save holds the file: the lock is on at once, and the next question empties the pause."""
    pause(engine, 60)
    phone.wait(60)
    with closing(sqlite3.connect(engine.folder / "bonds.db", isolation_level=None)) as other:
        other.execute("BEGIN IMMEDIATE")
        began = time.monotonic()
        assert lock(engine) == "on"
        assert time.monotonic() - began < 1
        other.execute("ROLLBACK")
    assert stored(engine) != EMPTY
    assert (lock(engine), stored(engine)) == ("on", EMPTY)


def test_FEAT157_TC54_another_setting_empties_a_pause_that_is_over(engine, phone, tmp_path):
    pause(engine, 60)
    phone.wait(61)
    assert change(engine, {"hideAmounts": True}).json["lockPausedUntil"] is None
    assert stored(engine) == EMPTY
    assert len(events(tmp_path, "settings_changed")) == 1  # the end of a pause leaves no line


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


def test_FEAT157_TC55_the_clock_that_goes_on_while_the_phone_sleeps(engine, monkeypatch):
    """Ten minutes awake and an hour asleep: a clock that stops in the sleep would make the pause longer."""
    clocks = {time.CLOCK_BOOTTIME: 70, time.CLOCK_MONOTONIC: 10}
    monkeypatch.setattr(service.time, "clock_gettime_ns", lambda one: clocks[one] * MINUTE * 1_000_000)
    assert service.phone_clock(7).runs_ms == 70 * MINUTE


def test_FEAT157_TC19_the_real_clocks_of_this_machine(engine):
    """No clock of a test here: the time since the start of the machine is read, and the pause runs."""
    clock = service.phone_clock(7)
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
