# Database Verification — after build (step 8/9)

Policy/standard: VERIFY-POST-STD · Date: 2026-12-05 · Status: design-check proofs recorded; live app-DB apply = step 8 (developer GO)

## Evidence pack (F-VER-06 / 5.6)
| Proof | File |
|-------|------|
| Schema constraints + delete rules + FK check | `validation_report.json` → `sqlite_checks` |
| Empty-DB Liquibase apply | `liquibase/empty_db_apply_test.json` |
| Backup/restore + RTO + tamper + volume | `backup_restore_test.json` |
| Restore script (versioned) | `migrations/restore_check.py` |
| Query plans | `physical_design.json` → `query_plan_evidence` |
| CI migrate smoke | `.github/workflows/db-migrate.yml` |

## Design-check vs live
| Item | Design-check | Live app DB (step 8/9) |
|------|--------------|------------------------|
| Schema catalog diff | DONE (empty DB) | PENDING after apply |
| Constraints / RESTRICT / CASCADE | DONE (sqlite_checks) | re-run on upgraded DB |
| Backup/restore | DONE (500 bonds / 2k ledger) | re-run pre-upgrade + post |
| App smoke / UAT | PENDING (Flutter build) | TP-P5 / L4 |
| Volume benchmark | PENDING | TP-DB-01 (NFR-P4 bounds) |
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
| TP-DB-01 | seeded volume benchmark | PM+W | pending build |
| SEC-P* | see security plan open list | Developer | pending decision |
| GROWTH-001 purge | archive job verify | PM | pending implementation |

## Rollback criteria (5.2) — written before deploy
- integrity_check != ok after apply → restore from pre-apply backup
- row/money checksum mismatch vs baseline → restore + open reconciliation exception
- constraint mass-failures on normal writes → restore + NO-GO

## Performance baseline (5.1)
- NFR-P4 signed bounds; design-check EXPLAIN recorded
- Before/after app latency: TP-DB-01 + screen-open NFR at implementation wave
