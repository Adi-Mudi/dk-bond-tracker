"""The eye of the top bar: the two amounts settings in the running engine (FEAT-088 XC-6, PF-A6, decision D-08)."""

import sqlite3

import pytest
from backend.src.shared.db import answers, settings_row
from goals_help import at_once, places
from watchlist_help import tap

FIRST = {  # the defaults of ST-X4; what belongs to a feature that is not built yet is off or empty
    "hideAmounts": False,
    "startupHideAmounts": False,
    "biometricLock": True,
    "lockTimeout": "immediate",
    "alertPayout": True,
    "alertRating": True,
    "alertSync": True,
    "emailAlert": False,
    "emailAddress": None,
    "autoFetch": False,
    "autoFetchComingSoon": True,
    "autoFetchLastSyncedAt": None,
    "lastBackupAt": None,
    "snapshotStatus": None,
    "notificationRetentionDays": None,
    "systemInformation": None,
    "watchlistAutoDeleteDays": 3,
    "gmailConnected": False,
    "driveConnected": False,
    "extraLockOn": False,
    "driveEmailAddress": None,
    "lastEmailSentAt": None,
}


def prefs(engine):
    return engine.ask("getPrefs", "GET", "/prefs")


def change(engine, body, version=None, key=None):
    sent = {"If-Match": version} if version else None
    return engine.ask("updatePrefs", "PATCH", "/prefs", body, headers=sent, key=key)


def row(engine):
    return engine.phone.content("app_settings")


def test_FEAT088_XC6_TC59_the_amounts_show_at_first_and_stay_hidden_after_a_new_start(engine):
    assert prefs(engine).json == FIRST
    assert change(engine, {"hideAmounts": True}).json == FIRST | {"hideAmounts": True}
    engine.start()
    assert prefs(engine).json == FIRST | {"hideAmounts": True}


def test_FEAT088_XC6_TC59_each_of_the_two_changes_alone(engine):
    change(engine, {"startupHideAmounts": True})
    assert change(engine, {"hideAmounts": True}).json["startupHideAmounts"] is True
    answer = change(engine, {"startupHideAmounts": False, "hideAmounts": False})
    assert answer.json == FIRST


def test_FEAT088_XC6_TC59_the_stored_values_of_the_other_settings_are_told(engine):
    engine.phone.run(
        "UPDATE app_settings SET is_biometric_lock_on = 0, lock_timeout = 'oneMinute', is_payout_alert_on = 0,"
        " is_rating_alert_on = 0, is_sync_alert_on = 0, is_email_alert_on = 1, email_address = 'owner@example.com',"
        " notification_retention_days = 90, last_backup_at = 1798614000000, snapshot_status = 'stale',"
        " watchlist_auto_delete_days = 0, is_drive_connected = 1"
    )
    found = prefs(engine).json
    changed = {name: value for name, value in found.items() if value != FIRST[name]}
    assert changed == {
        "biometricLock": False,
        "lockTimeout": "oneMinute",
        "alertPayout": False,
        "alertRating": False,
        "alertSync": False,
        "emailAlert": True,
        "emailAddress": "owner@example.com",
        "notificationRetentionDays": 90,
        "lastBackupAt": "2026-12-30T07:00:00Z",
        "snapshotStatus": "stale",
        "watchlistAutoDeleteDays": 0,
        "driveConnected": True,
    }


@pytest.mark.parametrize(
    "body",
    [
        {"lockTimeout": "never"},
        {"biometricLock": False},
        {"emailAddress": None},
        {"watchlistAutoDeleteDays": 3},
        {"autoFetch": False},
    ],
)
def test_FEAT088_XC6_TC60_another_setting_is_refused_with_its_name(engine, body):
    before = row(engine)
    answer = change(engine, {"hideAmounts": True, **body})
    assert (answer.status_code, places(answer)) == (422, [f"/{name}" for name in body])
    assert row(engine) == before


@pytest.mark.parametrize("body", [{"hideAmounts": 1}, {"hideAmounts": None}, {"gmailConnected": True}, {"x": 1}])
def test_FEAT088_XC6_TC60_a_value_of_the_wrong_form_is_refused(engine, body):
    before = row(engine)
    assert change(engine, body).status_code == 400
    assert row(engine) == before


def test_FEAT088_XC6_TC59_nothing_new_changes_nothing(engine):
    before = row(engine)
    for body in ({}, {"hideAmounts": False}):
        assert change(engine, body).json == FIRST
    assert row(engine) == before


def test_FEAT088_XC6_TC60_a_change_on_an_older_state_is_refused(engine):
    old = prefs(engine).headers["ETag"]
    new = change(engine, {"hideAmounts": True}, old)
    assert (new.status_code, new.headers["ETag"]) == (200, prefs(engine).headers["ETag"])
    assert new.headers["ETag"] != old
    assert change(engine, {"hideAmounts": False}, old).status_code == 412
    assert prefs(engine).json["hideAmounts"] is True


def test_FEAT088_XC6_TC59_two_taps_and_two_changes_at_the_same_moment(engine):
    first = change(engine, {"hideAmounts": True}, key=tap(1))
    change(engine, {"hideAmounts": False})
    assert change(engine, {"hideAmounts": True}, key=tap(1)).data == first.data
    assert prefs(engine).json["hideAmounts"] is False
    both = [lambda: change(engine, {"hideAmounts": True}), lambda: change(engine, {"startupHideAmounts": True})]
    assert at_once(*both) == [200, 200]
    found = prefs(engine).json
    assert (found["hideAmounts"], found["startupHideAmounts"]) == (True, True)


@pytest.mark.parametrize(("module", "name"), [(settings_row, "keep_amounts"), (answers, "keep")])
def test_FEAT088_XC6_TC60_a_full_phone_changes_nothing(engine, monkeypatch, module, name):
    before = row(engine)

    def stop(*_):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(module, name, stop)
    assert change(engine, {"hideAmounts": True}).status_code == 500
    assert row(engine) == before


def test_FEAT088_XC6_TC60_without_the_key_of_the_engine_nothing_is_told(engine):
    before, client = row(engine), engine.app.test_client()
    for headers in ({}, {"X-DKBT-Nonce": "x" * 43}):
        assert client.get("/prefs", headers=headers).status_code == 401
        assert client.patch("/prefs", json={"hideAmounts": True}, headers=headers).status_code == 401
    assert row(engine) == before


def test_FEAT088_XC6_TC59_the_eye_and_the_order_of_the_watchlist_do_not_disturb_each_other(engine):
    engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"})
    change(engine, {"hideAmounts": True})
    assert engine.rows("SELECT watchlist_sort, is_amounts_hidden FROM app_settings") == [("company", 1)]
