"""The settings that are built: the eye of the top bar (PF-A6, decision D-08) and the app lock (FEAT-157)."""

import sqlite3
import time
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from backend.src.features.settings import repository
from backend.src.features.settings.rules import CHANGEABLE, MINUTE_MS, PhoneClock, Prefs, pause_end
from backend.src.shared import logging as log
from backend.src.shared.db import Database, settings_row
from backend.src.shared.db.settings_row import Lock
from backend.src.shared.errors import PreconditionFailed, RuleViolated


class SettingsService:
    def __init__(self, database: Database, boot_count: int | None) -> None:
        self._database, self._starts = database, boot_count

    def get_prefs(self) -> Prefs:
        now = phone_clock(self._starts)
        with self._database.read() as conn:
            found = repository.prefs(conn)
        if found.lock_pause_ends_at is None or pause_end(found, now) is not None:
            return found
        try:
            return self._without_pause()
        except sqlite3.Error:  # a full or busy file: the lock is on all the same, and the next question empties it
            return replace(found, lock_pause_ends_at=None)

    def _without_pause(self) -> Prefs:
        """Empties a pause that is over, so that no clock of a later day brings it back."""
        with self._database.write("none") as conn:
            settings_row.keep_lock(conn, lock_of(repository.prefs(conn), phone_clock(self._starts)))
            return repository.prefs(conn)

    def update_prefs(self, body: Mapping[str, Any], version: str | None) -> Prefs:
        """A setting whose feature is not built yet is refused: the app would show a switch that does nothing."""
        if other := sorted(body.keys() - set(CHANGEABLE)):
            raise RuleViolated(errors=[(f"/{name}", "cannot be changed yet") for name in other])
        with self._database.write() as conn:
            old, now = repository.prefs(conn), phone_clock(self._starts)
            if version is not None and version != etag(old):
                raise PreconditionFailed
            hidden = body.get("hideAmounts", old.hide_amounts)
            settings_row.keep_amounts(conn, hidden, body.get("startupHideAmounts", old.startup_hide_amounts))
            is_asked = bool(body.keys() & {"biometricLock", "lockPauseMinutes"})
            has_changed = settings_row.keep_lock(conn, new_lock(old, body, now) if is_asked else lock_of(old, now))
            new = repository.prefs(conn)
        if is_asked and has_changed:
            log.event("settings_changed", setting="app_lock")  # the name only: the log never says that the lock is off
        return new


def new_lock(old: Prefs, body: Mapping[str, Any], now: PhoneClock) -> Lock:
    """On or off, and the pause. Each change without minutes ends the pause; the lock stays on while it is paused."""
    on, minutes = body.get("biometricLock", bool(old.biometric_lock)), body.get("lockPauseMinutes")
    if minutes is None:
        return Lock(on)
    if not on or now.starts is None:  # without a field: the log would tell that the lock is off
        raise RuleViolated("The app lock cannot be paused now.")
    return Lock(on, now.wall_ms + minutes * MINUTE_MS, now.boot_ms, now.starts)


def lock_of(old: Prefs, now: PhoneClock) -> Lock:
    """The lock as it is, without a pause that is over."""
    if (ends := pause_end(old, now)) is None:
        return Lock(bool(old.biometric_lock))
    return Lock(True, ends, old.lock_pause_boot_at, old.lock_pause_boot_count)


def phone_clock(starts: int | None) -> PhoneClock:
    """CLOCK_BOOTTIME goes on while the phone sleeps; the other clock of its kind stops."""
    return PhoneClock(time.time_ns() // 1_000_000, time.clock_gettime_ns(time.CLOCK_BOOTTIME) // 1_000_000, starts)


def etag(one: Prefs) -> str:
    return f'"{one.version}"'
