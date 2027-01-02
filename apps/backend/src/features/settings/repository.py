"""Reads the one row of the App Settings; shared/db/settings_row.py writes it. Each function runs inside the caller's transaction."""

import sqlite3

from backend.src.features.settings.rules import Prefs

PREFS = (
    "SELECT is_amounts_hidden, is_startup_amounts_hidden, is_biometric_lock_on, lock_timeout, is_payout_alert_on,"
    " is_rating_alert_on, is_sync_alert_on, is_email_alert_on, email_address, notification_retention_days,"
    " is_drive_connected, last_backup_at, snapshot_status, watchlist_auto_delete_days, lock_pause_ends_at,"
    " lock_pause_boot_at, lock_pause_boot_number, row_version FROM app_settings"
)


def prefs(conn: sqlite3.Connection) -> Prefs:
    return Prefs(*conn.execute(PREFS).fetchone())
