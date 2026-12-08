#!/usr/bin/env python3
"""TP-DB-01 design-check volume benchmark (schema-level; screen p95 waits for app wave)."""
from __future__ import annotations

import json
import sqlite3
import statistics
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

NFR = {"bonds": 500, "ledger": 10_000, "alerts": 1_000, "master": 5_000}
OUT = Path(__file__).resolve().parents[1] / "tp_db_01_volume_bench.json"
SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"


def _iso(base: datetime, days: int) -> str:
    return (base + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def seed(conn: sqlite3.Connection) -> dict:
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    conn.execute(
        "INSERT INTO financial_goals (name,monthly_amount_minor,start_date,end_date,total_months,target_amount_minor,created_at) "
        "VALUES ('G',1000,'2026-01-01','2026-12-31',12,12000,'2026-01-01')"
    )
    goal_id = conn.execute("SELECT id FROM financial_goals").fetchone()[0]
    for i in range(NFR["master"]):
        isin = f"INE{i:08d}M"
        conn.execute(
            "INSERT INTO bond_master (isin,company,source,fetched_at) VALUES (?,?,?,?)",
            (isin, f"Co{i}", "bench", _iso(now, 0)),
        )
    for i in range(NFR["bonds"]):
        isin = f"INE{i:08d}B"
        conn.execute(
            "INSERT INTO bonds (isin,company,name,watch_state,credit_day,amount_minor,created_at,goal_id) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (isin, f"Co{i}", f"Bond{i}", "holding" if i % 2 else "watching",
             (i % 28) + 1, 1000 + i, _iso(now, -(i % 400)), goal_id if i % 3 == 0 else None),
        )
    bond_ids = [r[0] for r in conn.execute("SELECT id FROM bonds")]
    # ledger ~10k: unique (bond_id, month) — spread months across bonds
    months = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 13)]
    n = 0
    for bid in bond_ids:
        for mi, month in enumerate(months):
            if n >= NFR["ledger"]:
                break
            conn.execute(
                "INSERT INTO payment_ledger (bond_id,month,amount_minor,paid) VALUES (?,?,?,?)",
                (bid, month, 10 + (n % 90), n % 2),
            )
            n += 1
        if n >= NFR["ledger"]:
            break
    for i in range(NFR["alerts"]):
        created = _iso(now, -(i % 120))
        conn.execute(
            "INSERT INTO notifications (severity,message,read,created_at,updated_at) VALUES (?,?,?,?,?)",
            (("Danger", "Mismatch", "Reminder")[i % 3], f"alert {i}", i % 2, created, created),
        )
    conn.commit()
    return {
        "bonds": conn.execute("SELECT count(*) FROM bonds").fetchone()[0],
        "ledger": conn.execute("SELECT count(*) FROM payment_ledger").fetchone()[0],
        "alerts": conn.execute("SELECT count(*) FROM notifications").fetchone()[0],
        "master": conn.execute("SELECT count(*) FROM bond_master").fetchone()[0],
    }


def timed(conn: sqlite3.Connection, label: str, sql: str, params=(), rounds: int = 25) -> dict:
    # warm
    conn.execute(sql, params).fetchall()
    samples = []
    for _ in range(rounds):
        t0 = time.perf_counter()
        rows = conn.execute(sql, params).fetchall()
        samples.append((time.perf_counter() - t0) * 1000)
    samples.sort()
    return {
        "label": label,
        "sql": sql.strip().splitlines()[0][:120],
        "rows": len(rows),
        "p50_ms": round(statistics.median(samples), 3),
        "p95_ms": round(samples[max(0, int(len(samples) * 0.95) - 1)], 3),
        "max_ms": round(max(samples), 3),
    }


def main() -> int:
    fd, path = tempfile.mkstemp(suffix="_tpdb01.db")
    import os
    os.close(fd)
    os.unlink(path)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA.read_text())
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    t_seed0 = time.perf_counter()
    counts = seed(conn)
    seed_s = round(time.perf_counter() - t_seed0, 3)
    assert counts["ledger"] == NFR["ledger"], counts
    assert counts["bonds"] == NFR["bonds"], counts
    assert counts["alerts"] == NFR["alerts"], counts
    assert counts["master"] == NFR["master"], counts

    plans = []
    for label, sql in [
        ("watchlist_active", "SELECT id,isin,name,status FROM bonds WHERE watch_state='watching' ORDER BY created_at DESC LIMIT 50"),
        ("ledger_by_month", "SELECT bond_id,amount_minor FROM payment_ledger WHERE month='2026-01' ORDER BY bond_id"),
        ("goal_with_bonds", "SELECT b.id,b.isin FROM bonds b JOIN financial_goals g ON b.goal_id=g.id WHERE g.id=1"),
        ("alerts_feed", "SELECT id,severity,message FROM notifications WHERE read=0 ORDER BY created_at DESC LIMIT 50"),
        ("bond_search", "SELECT id,isin,name FROM bonds WHERE isin LIKE 'INE00001%'"),
        ("totals_by_goal", "SELECT goal_id, COUNT(*), SUM(amount_minor) FROM bonds WHERE goal_id IS NOT NULL GROUP BY goal_id"),
    ]:
        plans.append(timed(conn, label, sql))

    # EXPLAIN QUERY PLAN on named queries — index usage evidence
    explain = []
    for label, sql in [
        ("ledger_by_month", "SELECT bond_id,amount_minor FROM payment_ledger WHERE month='2026-01'"),
        ("alerts_feed", "SELECT id FROM notifications WHERE read=0 ORDER BY created_at DESC"),
        ("watchlist_active", "SELECT id FROM bonds WHERE watch_state='watching'"),
    ]:
        rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()
        explain.append({"label": label, "plan": [r[-1] for r in rows]})

    # indexes present
    idx = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%' ORDER BY name")]
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    conn.close()
    try:
        os.unlink(path)
    except OSError:
        pass

    p95s = [p["p95_ms"] for p in plans]
    # NFR-P4 warm screen-open is app-level; schema query p95 budget for design-check: <50ms each
    schema_budget_ok = all(p < 50 for p in p95s)
    result = {
        "id": "TP-DB-01-DESIGN",
        "kind": "volume_benchmark",
        "title": "TP-DB-01 design-check volume benchmark (NFR-CAP-001 seed)",
        "version": "1.0.0",
        "date": str(date.today()),
        "nfr_seed": NFR,
        "seeded": counts,
        "seed_seconds": seed_s,
        "journal_mode": "WAL",
        "integrity_check": integrity,
        "index_count": len(idx),
        "indexes": idx,
        "query_latency": plans,
        "explain_query_plan": explain,
        "schema_query_p95_budget_ms": 50,
        "schema_query_p95_ok": schema_budget_ok,
        "app_screen_open_p95": {
            "status": "PENDING",
            "reason": "Requires JSON API + Flutter build (test plan TP-DB-01 L3)",
            "target_ms": 2000,
        },
        "verdict": "PASS-DESIGN" if schema_budget_ok and integrity == "ok" else "FAIL",
        "note": "Full TP-DB-01 (screen-open p95 + scroll) remains PENDING app wave; this proves schema at max seed size",
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"verdict": result["verdict"], "seeded": counts, "p95": p95s}, indent=2))
    return 0 if result["verdict"].startswith("PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
