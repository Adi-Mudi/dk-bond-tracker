from dataclasses import dataclass

CHANGEABLE = ("hideAmounts", "startupHideAmounts")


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
    version: int
