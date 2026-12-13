# Hand-over list — decided in Operations & Resilience, built or proved later (checklist S10-10.8)

Items dropped without a target: 0.

| # | Item decided here | Target subtab / lane | Proof expected | Status |
|---|---|---|---|---|
| O1 | Liquibase CLI cross-check with `sqlite-jdbc` | Migrations + CI | CI `db-migrate.yml` Liquibase step green | open — first push |
| O2 | Backup-key recovery on a new phone (inputs §17 O2) | Back End (backup feature) | feature design + restore on a second phone | open — backend lane |
| O3 | Backup stale age that sets `snapshot_status` (app behaviour, outside the database design — Developer 2026-12-10) | Back End (backup feature) | feature spec + engine test | open — backend lane |
| O4 | On-device GO run: fresh install, kill during write, timed restore (≤ 5 min) | Verification (build step 8) | run log saved with the release (inputs §17 O6) | open by phase |
| O5 | Engine error mapping: `SQLITE_FULL`, `SQLITE_BUSY` (retry once), MigrationError → restore offer | Back End | engine tests per runbook row | open — backend lane |
| O6 | Slow-query log ≥ 50 ms (name + time, no values) | Back End | log line in a test with an artificial delay | open — backend lane |
| O7 | Restore warning with the backup date; never automatic (governance G4) | Back End (backup feature) | UI test | open — backend lane |
| O8 | Per-release: `p8_measure.py` comparison + one real-phone restore per major release | Verification | release checklist rows | active rule |
