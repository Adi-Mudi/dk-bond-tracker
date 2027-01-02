import datetime as dt
from typing import Any

from backend.src.features.settings.rules import Prefs

# The features of these values are not built yet: nothing is connected, sent, fetched or collected.
NOT_BUILT = {
    "autoFetch": False,
    "autoFetchComingSoon": True,
    "autoFetchLastSyncedAt": None,
    "systemInformation": None,
    "gmailConnected": False,
    "extraLockOn": False,
    "driveEmailAddress": None,
    "lastEmailSentAt": None,
}


def prefs_body(one: Prefs) -> dict[str, Any]:
    return NOT_BUILT | {
        "hideAmounts": bool(one.hide_amounts),
        "startupHideAmounts": bool(one.startup_hide_amounts),
        "biometricLock": bool(one.biometric_lock),
        "lockTimeout": one.lock_timeout,
        "lockPausedUntil": utc(one.lock_pause_ends_at),
        "alertPayout": bool(one.alert_payout),
        "alertRating": bool(one.alert_rating),
        "alertSync": bool(one.alert_sync),
        "emailAlert": bool(one.email_alert),
        "emailAddress": one.email_address,
        "notificationRetentionDays": one.notification_retention_days,
        "driveConnected": bool(one.drive_connected),
        "lastBackupAt": utc(one.last_backup_at),
        "snapshotStatus": one.snapshot_status,
        "watchlistAutoDeleteDays": one.watchlist_auto_delete_days,
    }


def utc(at_ms: int | None) -> str | None:
    if at_ms is None:
        return None
    return dt.datetime.fromtimestamp(at_ms / 1000, dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
