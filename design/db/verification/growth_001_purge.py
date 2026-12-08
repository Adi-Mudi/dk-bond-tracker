#!/usr/bin/env python3
"""GROWTH-001 maintenance purge — notifications older than 90 days only.

ZERO DESTRUCTIVE PURGE: never touches bonds, payment_ledger, financial_goals, bond_master.
"""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "growth_001_purge_test.json"
SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"
ALERT_RETENTION_DAYS = 90
PROTECTED = ("bonds", "payment_ledger", "financial_goals", "bond_master", "app_meta", "alert_prefs", "feedback_outbox")


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def purge_notifications(conn: sqlite3.Connection, retention_days: int = ALERT_RETENTION_DAYS) -> int:
    cutoff = _iso(datetime.now(timezone.utc) - timedelta(days=retention_days))
    cur = conn.execute("DELETE FROM notifications WHERE created_at < ?", (cutoff,))
    conn.commit()
    return cur.rowcount


def main() -> int:
    fd, path = tempfile.mkstemp(suffix="_purge.db")
    os.close(fd)
    os.unlink(path)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA.read_text())

    now = datetime.now(timezone.utc)
    # seed: 10 old alerts, 5 fresh alerts, 1 bond + ledger that must survive
    for i in range(10):
        created = _iso(now - timedelta(days=100 + i))
        conn.execute(
            "INSERT INTO notifications (severity,message,read,created_at,updated_at) VALUES ('Reminder',?,0,?,?)",
            (f"old-{i}", created, created),
        )
    for i in range(5):
        created = _iso(now - timedelta(days=1))
        conn.execute(
            "INSERT INTO notifications (severity,message,read,created_at,updated_at) VALUES ('Reminder',?,0,?,?)",
            (f"fresh-{i}", created, created),
        )
    conn.execute(
        "INSERT INTO bonds (isin,company,name,watch_state,credit_day,amount_minor,created_at) VALUES ('INE000A00001','A','A','holding',1,100,?)",
        (_iso(now - timedelta(days=200)),),
    )
    bid = conn.execute("SELECT id FROM bonds").fetchone()[0]
    conn.execute("INSERT INTO payment_ledger (bond_id,month,amount_minor,paid) VALUES (?,'2026-01',10,0)", (bid,))
    conn.commit()

    before = {
        "notifications": conn.execute("SELECT count(*) FROM notifications").fetchone()[0],
        "bonds": conn.execute("SELECT count(*) FROM bonds").fetchone()[0],
        "ledger": conn.execute("SELECT count(*) FROM payment_ledger").fetchone()[0],
    }
    deleted = purge_notifications(conn)
    after = {
        "notifications": conn.execute("SELECT count(*) FROM notifications").fetchone()[0],
        "bonds": conn.execute("SELECT count(*) FROM bonds").fetchone()[0],
        "ledger": conn.execute("SELECT count(*) FROM payment_ledger").fetchone()[0],
    }
    fresh_left = conn.execute("SELECT count(*) FROM notifications WHERE message LIKE 'fresh-%'").fetchone()[0]
    old_left = conn.execute("SELECT count(*) FROM notifications WHERE message LIKE 'old-%'").fetchone()[0]

    checks = {
        "deleted_10_old": deleted == 10,
        "fresh_kept_5": fresh_left == 5,
        "old_gone": old_left == 0,
        "bonds_untouched": after["bonds"] == before["bonds"] == 1,
        "ledger_untouched": after["ledger"] == before["ledger"] == 1,
        "notifications_after_5": after["notifications"] == 5,
    }
    conn.close()
    try:
        os.unlink(path)
    except OSError:
        pass

    out = {
        "id": "GROWTH-001-PURGE",
        "kind": "retention_test",
        "title": "GROWTH-001 alert purge (>90d) — zero destructive purge",
        "version": "1.0.0",
        "date": str(date.today()),
        "retention_days": ALERT_RETENTION_DAYS,
        "before": before,
        "after": after,
        "deleted_rows": deleted,
        "checks": checks,
        "protected_tables": list(PROTECTED),
        "verdict": "PASS" if all(checks.values()) else "FAIL",
        "note": "Maintenance pass only; product paths remain ZERO DESTRUCTIVE PURGE (no factory reset / bond deletes)",
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": out["verdict"], "checks": checks}, indent=2))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
