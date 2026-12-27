# Topology — bonds.db

```
Flutter UI ──HTTP 127.0.0.1:5000──► Python engine (repository layer) ──sqlite3──► bonds.db (+ -wal, -shm)
                                                                    │                 app-private internal storage
                                                                    └──► Google Drive (owner's account): encrypted backup file
```
- One device, one process writer (NFR-CAP-002), WAL readers.
- No replica, no server, no failover: the database is available whenever the app runs. RPO, RTO and SLO are in `design/db/inputs/inputs_baseline.md` §14.

## Service levels (checklist S10-1.2, S10-2.1, S10-2.3)

Source: NFR **v1.0.6** (signed pack NFR-P4, 2026-12-05; inputs IN-07) as copied into `inputs/inputs_baseline.md` §7 and §14.

| Measure | Target | Source |
|---|---|---|
| Availability | **100 %** clean local database start after an abnormal exit; no server uptime target (local file, available whenever the app runs) | NFR-REL-006 |
| Data loss on crash (RPO, local) | **zero** committed writes lost (WAL, synchronous NORMAL) | NFR-REL-001 |
| Data loss on phone loss (RPO, off-device) | back to the last successful Drive backup; its age is shown | NFR-REL-004 |
| Restart (RTO) | ≤ 10 s | NFR-REL-005 |
| Full restore (RTO) | ≤ 5 min for ≤ 10k ledger rows | NFR-REL-007 |
| Screen latency | ≤ 2.0 s per screen read (database share measured ≤ 13 ms, `physical/P8_measured_baseline.md`); ≤ 3.0 s / ≤ 3.5 s for the heavier screens (inputs §7) | NFR performance rows |

**Error budget:** an SRE error budget needs a running service to burn against; this app has none. The equivalent policy is **fail fast**: any failed startup check stops the app with the restore offer, and any failed release test blocks the release.

## Capacity forecast and review (S10-2.4)

| Resource | 12 months | 10 years (heavy) | Limit / note |
|---|---|---|---|
| Storage | ≈ 0.6 MB table data (+ indexes, < 1.5 MB file) | ≈ 48.6 MB file (measured before CR-031: 11.6 MB, without the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031)) | phone storage; `SQLITE_FULL` runbook below |
| Connections | 1 writer + WAL readers in one process | same | no pool; `busy_timeout` 5000 ms |
| IO | ≤ 50 writes per hour at peak (`physical/P3_indexes.md` §6) | same | far below SQLite limits |

Review: every release re-runs `physical/tools/p8_measure.py` and compares with `P8_measured_baseline.md` (sizes and timings); the forecast is updated when a feature adds a table or the volumes in `coverage/entities.csv` change.

## Connection settings and maintenance (S10-10.1)

Every connection runs `db/on-device/connection_pragmas.sql` (WAL, `busy_timeout = 5000`, foreign keys ON, `secure_delete`, `trusted_schema = OFF`; details `physical/P5_storage_security.md` §2). Planner statistics: `PRAGMA optimize` on close and after the midnight job (P5 §3). Slow-query rule: the engine logs any database call ≥ 50 ms with the query name and time only (no values, no personal data); SQLite has no `pg_stat_statements` / `auto_explain`, so this log plus the per-release baseline replaces them (S10-7.3).

## Platform versions (S10-7.5)

The engine bundles its own Python (pinned in `.python-version`, 3.13) and the `sqlite3` module's SQLite library, which must be ≥ 3.37.0 (STRICT; checked at startup, P0 §2). Each app release takes the current patch release of both; a Python or SQLite end-of-life notice is a release-blocking item. Development uses SQLite 3.46.1.
