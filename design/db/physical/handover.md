# Hand-over list — decided in Physical, built or proved later (checklist S8-8.26)

Items dropped without a target: 0. Status is updated when the target closes the item.

| # | Item decided in Physical | Target subtab / lane | Proof expected | Status |
|---|---|---|---|---|
| P1 | Connection pragmas on every open (WAL, busy_timeout 5000, foreign_keys ON, secure_delete, trusted_schema OFF) | Back End (repository layer) | engine opens with `db/on-device/connection_pragmas.sql`; `test_p9_concurrency.py` shows the behaviour | open — backend lane |
| P2 | One writer connection; every unit of work `BEGIN IMMEDIATE … COMMIT`; optimistic concurrency on `updated_at` → 409 conflict | Back End | engine tests; DB behaviour proved in `test_p9_concurrency.py` | open — backend lane |
| P3 | Startup checks: SQLite ≥ 3.37, application_id, user_version, quick_check, foreign_key_check | Back End + Operations & Resilience | engine start test; runbook in `operations/runbooks.md` | open — backend lane |
| P4 | `wal_checkpoint(TRUNCATE)` after Remove and the midnight purge; `incremental_vacuum`; `PRAGMA optimize` | Back End (midnight job) + Governance (erasure, DBC-43) | job test; erasure evidence in `governance/retention-and-erasure.md` | open — backend lane |
| P5 | "Unpaid months" queries keep `recorded_at IS NULL` literally (partial index) | Back End | `test_p3_indexes.py` plan test + engine query review | active (test) |
| P6 | Calculated values from views / engine, never stored (`v_bond_position`, `v_payment`, FORMULA list) | Back End | contract tests per field (`coverage/handover.md` H5) | open — backend lane |
| P7 | Backup = online backup API snapshot → SHA-256 → encrypted on the phone → Drive; restore checks hash, application_id, version, quick_check, foreign keys, then atomic swap (P5 §6) | Operations & Resilience | `operations/backup-and-restore.md`; restore test at build step 8 | open by phase |
| P8 | Encryption at rest = Android file-based encryption + app sandbox; secrets only in the Keystore | Governance & Security | `governance/control-map.md` | recorded (batch 7) |
| P9 | Liquibase CLI cross-check with `sqlite-jdbc` | Migrations + CI | `.github/workflows/db-migrate.yml` Liquibase step | open — runs on the first push |
| P10 | Index-usage review each release (`tools/p8_measure.py` vs `P8_measured_baseline.md`) | Verification | release checklist row | active rule (P3 §7) |
| P11 | On-device GO run (real phone, real Android SQLite version) | Verification (build step 8) | inputs §17 O6 | open by phase |
