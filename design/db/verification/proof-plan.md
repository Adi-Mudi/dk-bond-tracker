# Verification proof plan (checklist S12-1.4, S12-1.5) — written before execution

Every check names its tool, the exact command or test, and the expected result. "Now" = runs on every commit (local + CI `db-migrate.yml`); "Step 8" = runs on the official Flutter Android build (inputs §17 O6). Run from the worktree root.

| Group | Check | Tool / command | Expected result | When |
|---|---|---|---|---|
| 2 Schema | catalog diff design ↔ built DB | `python3 -B tools/db-changelog/build_changelog.py --check` | `drift: none` | now |
| 2 | constraints refuse bad data; delete rules fire; triggers | `python3 -B -m unittest design/db/physical/tests/test_p2_rules.py` (+ `test_p8_examples.py`) | all pass | now |
| 2 | indexes used by Q1–Q12 | `test_p3_indexes.py`; `physical/tools/p8_measure.py` | plans use the named indexes; all ≤ 2 s target (measured ≤ 13 ms) | now / each release |
| 2 | ERD = test DB; level rules | `tools/drawdb/check_levels.py conceptual … / logical … / physical …` | 0 errors at each level | now |
| 2 | naming + type lint | `test_p9_lint.py` | 0 violations | now |
| 2 | diagrams and documents current | `design/db/tools/gen_docs.py --check`, `gen_coverage.py --check`, `gen_locks.py --check` | stale: none · targets met · lock drift: none | now |
| 3 Apply | v001 applies atomically, `user_version` = 1, refuses foreign/newer | `test_p6_migrations.py`, `test_p7_audit_fixes.py` | all pass; failed version leaves the file unchanged | now |
| 3 | Liquibase history without failures, same schema as the phone runner | CI `db-migrate.yml` (Liquibase validate / update / update-sql + fingerprint compare) | green | first push (M2) |
| 3 | seed rows | `test_p6_migrations.py` (11 `data_source` rows) | 11 rows, priorities 1–11 | now |
| 3 | device upgrade path and app smoke test | install the build, fresh start, upgrade v001 → v002 test build | app opens; `user_version` = 2; data intact | step 8 (M4) |
| 4 Backup | restore validated at volume (rows + money totals) | `test_p10_restore_volume.py` | every table count and money total equal; quick_check ok; no FK errors | now |
| 4 | hash / foreign / newer refusal | `test_p5_storage.py` | damaged byte → "hash mismatch"; foreign / newer refused | now |
| 4 | RTO restart ≤ 10 s, restore ≤ 5 min (10k rows), RPO = last backup | timed on the phone | within target | step 8 (O4) |
| 5 Security | parameterised SQL, hostile sort name | engine review + test (G1) | refused / bound | step 8 (backend) |
| 5 | least privilege, no Auto Backup, private storage, loopback only | `access-baseline.csv` checked on the APK (G2, G5) | matches baseline | step 8 |
| 5 | no trace after Remove; secure_delete; WAL truncate | `test_p5_storage.py` | removed text absent from DB + WAL bytes | now |
| 5 | secrets out of code | CI secret scan (`design/db`, `db`, workflows, `src`) | 0 findings | now (CI) |
| 5 | engine patched | bundled Python / SQLite versions vs CVE list | 0 CVSS ≥ 7.0 | step 8 |
| 6 Errors | evidence tied to a version | `evidence-pack.md` header (commit, `user_version`, date) | present | each run |
| 7 Go/no-go | go-live plan, rollback criteria, sign-off | `go-live-plan.md` | signed at step 8 | step 8 |

**Items handed to Verification by earlier subtabs (S12-1.5)** — each is placed above or in `handover.md`:

| From | Item | Placed in |
|---|---|---|
| coverage H4, H9 | engine rule tests, app data-acceptance tests (`TC-*`) | handover V3 |
| conventions S10 | on-device GO run | handover V1 |
| physical P10, P11 | index-usage review per release; on-device GO run | proof plan group 2 (each release); handover V1 |
| governance G2, G6 | Auto Backup off check; first real-data quality profile | proof plan group 5; handover V5 |
| operations O4, O8 | timed restore; per-release measure + restore | proof plan group 4; handover V2 |
| migrations M4 | real-phone upgrade v001 → v002 | proof plan group 3; handover V1 |
