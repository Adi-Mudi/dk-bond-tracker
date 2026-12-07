# Migrations — change process (step 7)

Policy version: **1.1.1** (2026-12-06)
Owner: PM · Reviewer: AGY MIG-SOT-STD + OC MIG2 · Approver: Developer
Prior: 1.1.0 (2026-12-05) — F-MIG2-01..06 folded (MIG2 dual-audit)

## Boundary (F-MIG-08)
- **This tab = how schema changes ship only.**
- Index/type/query-plan design lives in `physical_design.json` (Physical).
- Do not put EXPLAIN or index redesign notes here.

## Linked design docs
| Doc | Role |
|-----|------|
| `../operations_resilience.json` | Ops topology, backup, HA, on-device (step 6 output) |
| `0002_template_legacy_upgrade.sql` | Phase C template — **not applied until developer GO** |
| `../physical_design.json` | Types, indexes, scale (step 6) |
| `../liquibase/README.md` | Tool commands, version pin, baseline |

## 1. Versioned files (Group 1)
| Rule | Detail |
|------|--------|
| Location | `docs/database_design/migrations/` + `docs/database_design/liquibase/` (in git) |
| Naming | `NNNN_name.sql` sequential (`0001_init.sql`, next `0002_*.sql`) |
| One concern | Prefer add-table / add-column / add-index per file when possible |
| **Immutability** | **Never edit a migration after it has been applied anywhere.** Fix = new `0002_*.sql`. Liquibase MD5SUM fails deploy if an applied file changes. |
| No ad-hoc prod DDL | Schema changes only via these files + Liquibase (or documented interim runtime path below) |
| SSOT authoring | Design shape authored in `schema.sql`; **frozen apply file** is `migrations/0001_init.sql` |
| Schema + data split | DDL changesets never carry bulk DML; data fixes / reference loads ship in their own changeset with their own label (F-MIG2-01) |
| Repeatable objects | Views / functions / triggers: **N/A at v1** (none exist). If added later → Liquibase `runOnChange` file; tables never do (F-MIG2-01) |
| SQLite DDL | SQLite DDL is **transactional** in the single-writer file — non-transactional isolation (checklist 4.17) is **N/A** (F-MIG2-01) |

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
| **Preconditions (F-MIG2-02)** | Every **new** changeset from `0002` onward carries `<preConditions>` (onFail=HALT) when it assumes state: table exists, column empty, `user_version` = N. **0001 is frozen** — policy applies forward; retrofitting preConditions would change its checksum (N/A on applied 0001). |
| **Contexts + labels (F-MIG2-02)** | Contexts = environment (`design-check`, `app-db`); labels = feature/release (`v1`, `phase-c`). Written rule: every changeset from 0002 sets both; 0001 predates policy (grandfathered). |
| **Release tag (F-MIG2-02)** | After each successful promote: `liquibase tag <git-describe-or-vX.Y.Z>`. Tags recorded in apply audit line. |
| **busy_timeout (F-MIG2-02)** | Migration runtime sets `PRAGMA busy_timeout = 5000` before DDL (changeset `0001_set_busy_timeout` in `0001_init.yaml` + app connection PRAGMA). Fail-fast on busy — no silent pile-up. |
| **Migration role (F-MIG2-01)** | Role model **N/A for local single-user SQLite**: one OS user runs CLI + app; no separate migration role / superuser split (OWASP role checklist → N/A with reason). |

### DATABASECHANGELOGLOCK recovery (F-MIG2-02)
1. Confirm **no** liquibase process is running (`pgrep -af liquibase` / local equivalent).
2. Only then: `liquibase release-locks --changeLogFile=db.changelog-master.yaml …`.
3. If lock row persists with no owner: inspect `DATABASECHANGELOGLOCK` date, take a file copy of the DB, delete the lock row in a scratch session, re-run `update`.
4. Never release a lock while another apply is active (double-apply risk).
5. Record the incident in the apply audit line.

## User field overrides (F-FEATDB-03 / WL-C6 / AF-05)
No dedicated column in v1. **Service rule:** after fetch UPSERT, re-apply user-edited fields from bonds row (diff vs auto values) — never overwrite user edits. Future: `user_overrides_json` in 0002+ if diff tracking proves insufficient.

## Field mapping (F-FEATDB-05)
`bonds.agency` ↔ `bond_master.rating_agency` — same domain (rating agency). Repository DTO maps both to one field name `ratingAgency`. WL-C9 Default History: no column until COMING SOON lifts (SC-G08).

## Payment guard (F-FEATDB-04)
SQLite FK `payment_ledger.bond_id → bonds(id)` cannot require `watch_state='holding'`.
**Rule:** every payment_ledger INSERT/UPDATE MUST be rejected in Service/Repository unless the parent bond is `holding`. Unit-test this rejection.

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
| CI | `.github/workflows/db-migrate.yml` — `liquibase validate` + empty-DB `update` + **`update-sql` dry-run** + **`update → rollbackCount 1 → update` round-trip** + integrity + **`migrations/*.sql` lint** (F-MIG2-03) |
| Review | PR required for any change under `migrations/` or `liquibase/` (CODEOWNERS `/docs/`) |
| Same artifact | Same changelog files promote design-check → app DB; only `--url` differs |
| Post-apply | `liquibase status` + `PRAGMA integrity_check` + row counts (Step 9) |
| Audit line | Record: date, changelog git SHA, duration, approver (template below) |
| Freeze | **N/A for local-first single-file DB** until multi-user sync exists — explicit none |
| Risk tier | Low = additive column/index PR; High = DROP/rename/backfill = **extra developer approval** |
| Emergency | **None** (no hot prod DDL path); emergency = next normal PR + post-hoc review |
| **Diagram same-PR (F-MIG2-04/05)** | Any PR touching `migrations/` or `liquibase/` **must** include the re-exported DrawDB JSON + PNG/SVG for the affected level (MCP-only rule in AGENTS.md) — review rejects a migration PR without them |
| **Author ≠ approver** | Production-touching migration cannot merge on author approval alone (developer is always approver here) |

### Apply audit template (F-MIG-07)
```
date | git_sha | changeset ids | duration_s | rows_before/after | integrity | approver | liquibase_tag
```

### Migration metrics — DORA (F-MIG2-06)
Tracked per release batch in the apply audit + `validation_report.json` fix_log:
| Metric | Definition |
|--------|------------|
| Lead time | merge time → applied on target DB |
| Deploy frequency | migration PRs merged / week |
| Change failure rate | applies needing corrective migration / total applies |
| MTTR | open → green after a failed apply |
Owner: PM · Reviewed with developer at step 8 and each Phase C batch.

## 4. Safe change (Group 4)
| Rule | Detail |
|------|--------|
| Backup | Mandatory before destructive; tested restore = `backup_restore_test.json` |
| Expand → contract | **Never same release**; observation window between |
| Backfill | Resumable batches; no single giant UPDATE in one transaction |
| Volume rehearsal | Before prod apply: seed **NFR-CAP-001** scale (500 bonds / 10k ledger), measure duration |
| Locks | SQLite: `PRAGMA busy_timeout=5000`; migration script fails fast on busy — no silent pile-up |
| **Lock retries (F-MIG2-04)** | DDL that needs the writer lock: short busy_timeout + bounded retry with backoff; never queue traffic behind one ALTER |
| Index on large data | Size gate: if ledger >10k rows, schedule index change in maintenance window (app update) |
| Dual-read | If column backfill required: dual-read old+new until parity, then contract in later release |
| FK order | Parents first: financial_goals → bonds → payment_ledger (already in 0001) |
| Pre-contract gate | Row-count + null-check + sample hash green before any DROP in a future 000N |
| **NOT VALID (F-MIG2-01)** | PostgreSQL `NOT VALID` / `VALIDATE CONSTRAINT` **N/A** — SQLite has no deferred FK validation; equivalent = `PRAGMA foreign_key_check` in CI (already in smoke) |
| **Table rewrite (F-MIG2-04)** | Type changes / volatile defaults / full-table UPDATE flagged as large-table: control totals before/after (`0002_template` §), batched convert, volume rehearsal — never one shot |
| **Abort criteria (F-MIG2-04)** | Stop person = **Developer**. Abort if: integrity_check ≠ ok · constraint-mass-fail · lock wait > busy_timeout budget · row/hash mismatch on pre-contract gate → restore from backup + NO-GO (see `../operations_resilience.json` rollback) |
| **Post-deploy (F-MIG2-04)** | Contract/cleanup steps marked post-deploy — run only after the new app version is fully live (Step 9 gate) |
| **Feature flag (F-MIG2-04)** | **N/A** — single-release app updates; additive columns ship with the reading app version (no flag system) |
| **DDL vs bulk DML (F-MIG2-01)** | Never mixed in one long transaction without a lock plan; SQLite single-writer makes this a scheduling rule (maintenance window = app update) |

## 5. Output (Group 5)
| Item | Status |
|------|--------|
| Folder + README | This file (v1.1.1) |
| Tool config | `liquibase.properties`, master changelog, pinned jar |
| Traceability | `0001_init` ← full Physical `schema.sql` snapshot; future files map in changelog comments |
| Reviewer + date | AGY MIG-SOT-STD 2026-12-05; OC MIG2 2026-12-06; Developer baseline sign-off 2026-12-05 |
| No index redesign here | Boundary noted § Boundary |
| Policy version | 1.1.1 / 2026-12-06 |
| Linked ops doc | `../operations_resilience.json` |
| Linked template | `0002_template_legacy_upgrade.sql` (GO-gated) |
| Metrics | DORA block §3 |

## EXPLAIN / index evidence
**Lives in** `physical_design.json` (`query_plan_evidence`, `index_plan`) — not here (F-MIG-08).
