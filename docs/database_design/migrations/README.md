# Migrations — change process (step 7)

Policy version: **1.1.0** (2026-12-05)
Owner: PM · Reviewer: AGY MIG-SOT-STD · Approver: Developer

## Boundary (F-MIG-08)
- **This tab = how schema changes ship only.**
- Index/type/query-plan design lives in `physical_design.json` (Physical).
- Do not put EXPLAIN or index redesign notes here.

## 1. Versioned files (Group 1)
| Rule | Detail |
|------|--------|
| Location | `docs/database_design/migrations/` + `docs/database_design/liquibase/` (in git) |
| Naming | `NNNN_name.sql` sequential (`0001_init.sql`, next `0002_*.sql`) |
| One concern | Prefer add-table / add-column / add-index per file when possible |
| **Immutability** | **Never edit a migration after it has been applied anywhere.** Fix = new `0002_*.sql`. Liquibase MD5SUM fails deploy if an applied file changes. |
| No ad-hoc prod DDL | Schema changes only via these files + Liquibase (or documented interim runtime path below) |
| SSOT authoring | Design shape authored in `schema.sql`; **frozen apply file** is `migrations/0001_init.sql` |

## 2. Tool and history (Group 2)
| Rule | Detail |
|------|--------|
| Tool | **Liquibase 5.0.4 only** (Flyway/Alembic/goose not used) |
| Config | `liquibase/liquibase.properties` + `liquibase/db.changelog-master.yaml` |
| Driver | Pinned `liquibase/lib/sqlite-jdbc-3.47.1.0.jar` |
| History | `DATABASECHANGELOG` + `DATABASECHANGELOGLOCK` (tool-native) |
| Also | `PRAGMA user_version` set to 1 after 0001 (app startup check) |
| Order | Master includes `0001_init.yaml` in order; out-of-order rejected by tool |
| **Rollback posture** | **Forward-only for app user DBs** + corrective next migration. Liquibase `rollback` exists on 0001 for **design-check only**, not routine prod undo. |
| **Baseline (existing installs)** | See § Baseline bridge below |

## Baseline bridge — existing phones (F-MIG-03)
Existing `data/bonds.db` may be **user_version=0** with legacy shape (REAL money, 6 tables, no DATABASECHANGELOG).

| Phase | Path | When |
|-------|------|------|
| A Interim (today) | `legacy/src/db.py` `_ensure` additive `ALTER ADD` at startup — **documented interim**, not the long-term tool | Current shipped app until JSON API wave |
| B Design-check | `liquibase update` on empty scratch DB (evidence: `liquibase/empty_db_apply_test.json`) | Continuous |
| C App DB (step 8) | 1) **Backup** bonds.db 2) `liquibase update` with **baseline**: if no DATABASECHANGELOG and schema matches known v1 → `changelogSync` / marked-applied 0001 3) else run expand changesets for missing columns only 4) verify integrity + row counts 5) bump `user_version` | **Developer GO only** |
| Cutover sunset | Replace Phase A with versioned migrations in app startup **before** dropping `_ensure` | JSON API / Flutter wave |

**Rule:** Phase A never DROPs user data. Phase C never runs without backup.

## 3. Pipeline and review (Group 3)
| Rule | Detail |
|------|--------|
| CI | `.github/workflows/db-migrate.yml` — `liquibase validate` + empty-DB `update` + integrity (F-MIG-04) |
| Review | PR required for any change under `migrations/` or `liquibase/` (CODEOWNERS `/docs/`) |
| Same artifact | Same changelog files promote design-check → app DB; only `--url` differs |
| Post-apply | `liquibase status` + `PRAGMA integrity_check` + row counts (Step 9) |
| Audit line | Record: date, changelog git SHA, duration, approver (template below) |
| Freeze | **N/A for local-first single-file DB** until multi-user sync exists — explicit none |
| Risk tier | Low = additive column/index PR; High = DROP/rename/backfill = **extra developer approval** |
| Emergency | **None** (no hot prod DDL path); emergency = next normal PR + post-hoc review |

### Apply audit template (F-MIG-07)
```
date | git_sha | changeset ids | duration_s | rows_before/after | integrity | approver
```

## 4. Safe change (Group 4)
| Rule | Detail |
|------|--------|
| Backup | Mandatory before destructive; tested restore = `backup_restore_test.json` |
| Expand → contract | **Never same release**; observation window between |
| Backfill | Resumable batches; no single giant UPDATE in one transaction |
| Volume rehearsal | Before prod apply: seed **NFR-CAP-001** scale (500 bonds / 10k ledger), measure duration |
| Locks | SQLite: `PRAGMA busy_timeout=5000`; migration script fails fast on busy — no silent pile-up |
| Index on large data | Size gate: if ledger >10k rows, schedule index change in maintenance window (app update) |
| Dual-read | If column backfill required: dual-read old+new until parity, then contract in later release |
| FK order | Parents first: financial_goals → bonds → payment_ledger (already in 0001) |
| Pre-contract gate | Row-count + null-check + sample hash green before any DROP in a future 000N |

## 5. Output (Group 5)
| Item | Status |
|------|--------|
| Folder + README | This file |
| Tool config | `liquibase.properties`, master changelog, pinned jar |
| Traceability | `0001_init` ← full Physical `schema.sql` snapshot; future files map in changelog comments |
| Reviewer + date | AGY MIG-SOT-STD 2026-12-05; Developer baseline sign-off 2026-12-05 |
| No index redesign here | Boundary noted § Boundary |
| Policy version | 1.1.0 / 2026-12-05 |

## EXPLAIN / index evidence
**Lives in** `physical_design.json` (`query_plan_evidence`, `index_plan`) — not here (F-MIG-08).
