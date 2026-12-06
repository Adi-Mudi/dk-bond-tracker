# Database Verification — after build (step 8/9)

Policy/standard: VERIFY-POST-STD · Date: 2026-12-06 · Status: design-check proofs recorded; live app-DB apply = step 8 (developer GO)

## Evidence pack (F-VER-06 / 5.6)
| Proof | File |
|-------|------|
| Schema constraints + delete rules + FK check | `validation_report.json` → `sqlite_checks` |
| Empty-DB Liquibase apply | `liquibase/empty_db_apply_test.json` |
| Backup/restore + RTO + tamper + volume | `backup_restore_test.json` |
| Restore script (versioned) | `migrations/restore_check.py` |
| Query plans | `physical_design.json` → `query_plan_evidence` |
| CI migrate smoke | `.github/workflows/db-migrate.yml` |
| Duplicate UNIQUE rejects | `validation_report.json` → `sqlite_checks` (F-VER2-03) |
| Secret scan (CI) | `.github/workflows/db-migrate.yml` → Secret scan step (F-VER2-08 partial) |
| DrawDB light+dark exports | `drawdb/` SVG + PNG pair (F-VER2-05) |

## Design-check vs live
| Item | Design-check | Live app DB (step 8/9) |
|------|--------------|------------------------|
| Schema catalog diff | DONE (empty DB) | PENDING after apply |
| Constraints / RESTRICT / CASCADE | DONE (sqlite_checks) | re-run on upgraded DB |
| Backup/restore | DONE (500 bonds / 2k ledger) | re-run pre-upgrade + post |
| kill -9 WAL RPO | DONE (`wal_kill9_drill.json` 18 rows recovered, integrity ok) | re-run on device |
| Injection tests | DONE design (`injection_tests.json` 17/17) | app API suite with SEC-P7 |
| App smoke / UAT | PENDING (Flutter build) | TP-P5 / L4 |
| Volume benchmark | DONE-DESIGN (500/10k/1k/5k seed, p95 <0.25ms) `tp_db_01_volume_bench.json` | full screen p95 PENDING app wave |
| Final Go/No-Go | NOT YET | after step 8+9 |

## 3-2-1 alternative (F-VER-02)
Single-user local-first: **2-copy** = (1) device `data/bonds.db` (2) user Google Drive backup.
Offsite immutable media: **N/A** — owner = device owner; Drive is the offsite copy (NFR-REL-002/004).

## Reconciliation exception register (F-VER-07 / 5.10)
| id | delta | owner | status | accept/reject |
|----|-------|-------|--------|---------------|
| (empty — populate during step 8 baseline upgrade REAL→*_minor) | | | | |

## Hypercare window (F-VER-07 / 5.12)
- Trigger: first 48h after any app-DB migration release
- Watcher: developer (PM reports evidence)
- Review: daily check integrity + user-facing errors
- Exit: 48h with zero migration errors + smoke green → normal ops

## Go/No-Go template (5.5 / 5.11)
```
decision: GO | NO-GO | GO-with-conditions
tech_role: ______  date: ______
process_owner: ______  date: ______  (developer)
conditions: ______
evidence_refs: validation_report, empty_db_apply_test, backup_restore_test, smoke
```

## Post-GO open issues (5.7)
| id | issue | owner | status |
|----|-------|-------|--------|
| TP-DB-01 | seeded volume benchmark | PM+W | DESIGN PASS; screen p95 pending app wave |
| SEC-P* | see security plan open list | Developer | pending decision |
| GROWTH-001 purge | alert >90d maintenance purge | PM | DESIGN PASS (`growth_001_purge_test.json`); app wiring pending |

## Schema Lock pre-build waivers (2026-12-07)
- **WB-LOCK-01**: live step 8/9 + Verification GO waived until after backend wave (design-check proofs green).
- **WB-LOCK-02**: PARTIAL standards deferred to implementation queue, expiry 2026-12-21 / B5.
- **WB-LOCK-03**: PRD/IF pinned as draft for lock; approve before UAT.
- Schema lock stamped **LOCKED** 2026-12-07; baseline tag `db-schema-v1.0.0`.

## Rollback criteria (5.2) — written before deploy
- integrity_check != ok after apply → restore from pre-apply backup
- row/money checksum mismatch vs baseline → restore + open reconciliation exception
- constraint mass-failures on normal writes → restore + NO-GO


## Post-cutover audit (5.15 / F-VER2-11)
- When: **+14 days** after any step-8 app-DB migration GO (calendar owner: Developer)
- Scope: reconciliation exceptions closed · reports/integrations under real load · index usage · backup drill · open SEC-P*/F-OPS-* owners
- Owner: PM prepares pack · Developer reviews
- Evidence: appended to this file + `sign_off.json` post_cutover field
- Nearest prior cadence: 48h hypercare (5.12) then this 14-day audit · quarterly security review 2027-02-28

## Performance baseline (5.1)
- NFR-P4 signed bounds; design-check EXPLAIN recorded
- Before/after app latency: TP-DB-01 + screen-open NFR at implementation wave
