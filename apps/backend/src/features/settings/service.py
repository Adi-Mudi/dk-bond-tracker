"""The settings that are built: the eye of the top bar (PF-A6, decision D-08) and the app lock (FEAT-157)."""

import time
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from backend.src.features.settings import repository
from backend.src.features.settings.rules import CHANGEABLE, MINUTE_MS, PhoneClock, Prefs, pause_end
from backend.src.shared import logging as log
from backend.src.shared.db import Database, settings_row
from backend.src.shared.errors import PreconditionFailed, RuleViolated


class SettingsService:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get_prefs(self) -> Prefs:
        with self._database.read() as conn:
            return of_now(repository.prefs(conn))

    def update_prefs(self, body: Mapping[str, Any], version: str | None) -> Prefs:
        """A setting whose feature is not built yet is refused: the app would show a switch that does nothing."""
        if other := sorted(body.keys() - set(CHANGEABLE)):
            raise RuleViolated(errors=[(f"/{name}", "cannot be changed yet") for name in other])
        with self._database.write() as conn:
            old = repository.prefs(conn)
            if version is not None and version != etag(old):
                raise PreconditionFailed
            hidden = body.get("hideAmounts", old.hide_amounts)
            settings_row.keep_amounts(conn, hidden, body.get("startupHideAmounts", old.startup_hide_amounts))
            lock_changed = body.keys() & {"biometricLock", "lockPauseMinutes"} and settings_row.keep_lock(
                conn, *new_lock(old, body, phone_clock())
            )
            new = repository.prefs(conn)
        if lock_changed:
            log.event("settings_changed", setting="app_lock")  # the name only: the log never says that the lock is off
        return of_now(new)


def new_lock(old: Prefs, body: Mapping[str, Any], now: PhoneClock) -> tuple[bool, int | None, int | None]:
    """On or off, and the pause. Each change without minutes ends the pause; the lock stays on while it is paused."""
    on, minutes = body.get("biometricLock", bool(old.biometric_lock)), body.get("lockPauseMinutes")
    if minutes is None:
        return on, None, None
    if not on:
        raise RuleViolated(errors=[("/lockPauseMinutes", "the lock is off")])
    return on, now.wall_ms + minutes * MINUTE_MS, now.boot_ms


def of_now(one: Prefs) -> Prefs:
    """What is told outside: a pause that is over is none."""
    return replace(one, lock_pause_ends_at=pause_end(one, phone_clock()))


def phone_clock() -> PhoneClock:
    return PhoneClock(time.time_ns() // 1_000_000, time.clock_gettime_ns(time.CLOCK_BOOTTIME) // 1_000_000)


def etag(one: Prefs) -> str:
    return f'"{one.version}"'
