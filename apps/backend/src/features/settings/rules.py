from dataclasses import dataclass
from typing import NamedTuple

CHANGEABLE = ("hideAmounts", "startupHideAmounts", "biometricLock", "lockPauseMinutes")
MINUTE_MS = 60_000
LONGEST_PAUSE_MS = 24 * 60 * MINUTE_MS
# The network sets the clock of a phone right by a few seconds. Two starts of a phone never lie so near together.
CLOCK_SLACK_MS = 30_000


@dataclass(frozen=True)
class Prefs:
    """The one row of the App Settings, without what belongs to the Google connection."""

    hide_amounts: bool
    startup_hide_amounts: bool
    biometric_lock: bool
    lock_timeout: str
    alert_payout: bool
    alert_rating: bool
    alert_sync: bool
    email_alert: bool
    email_address: str | None
    notification_retention_days: int | None
    drive_connected: bool
    last_backup_at: int | None
    snapshot_status: str | None
    watchlist_auto_delete_days: int
    lock_pause_ends_at: int | None
    lock_pause_boot_at: int | None
    lock_pause_boot_count: int | None
    version: int


class Lock(NamedTuple):
    """The app lock and its pause: when it ends, when the phone was started, and how often. All three or none."""

    is_on: bool
    pause_ends_at: int | None = None
    boot_at: int | None = None
    boot_count: int | None = None


@dataclass(frozen=True)
class PhoneClock:
    """The clock that the owner can set, the time since the start of the phone, and how often Android started it.

    Nobody can set the last two. The number is None when Android did not tell it."""

    wall_ms: int
    runs_ms: int
    starts: int | None

    @property
    def boot_ms(self) -> int:
        """When the phone was started. It moves when somebody sets the clock, and with each start."""
        return self.wall_ms - self.runs_ms


def pause_end(one: Prefs, now: PhoneClock) -> int | None:
    """The end of the pause that runs, or None: then the lock is on. Whatever does not fit together is no pause."""
    ends, boot = one.lock_pause_ends_at, one.lock_pause_boot_at
    if not one.biometric_lock or ends is None or boot is None or now.starts is None:
        return None
    runs = (
        one.lock_pause_boot_count == now.starts
        and abs(now.boot_ms - boot) <= CLOCK_SLACK_MS
        and now.wall_ms < ends <= now.wall_ms + LONGEST_PAUSE_MS + CLOCK_SLACK_MS
        and now.runs_ms < ends - boot
    )
    return ends if runs else None
