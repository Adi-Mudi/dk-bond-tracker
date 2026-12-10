# Evidence pack — database design

**Version this evidence is tied to (S12-6.2):** branch `db-claude`, the commit that holds this file (see `git log -1 -- design/db/verification/evidence-pack.md`); schema `PRAGMA user_version` = **1** (`db/changelog/v001/`); physical model v0.5.1 (tag `v0.5.1-db-claude-physical`, freeze approved 2026-12-10); logical v0.6.1; conceptual v0.2.5. Run date: 2026-12-11. Plan: `proof-plan.md`.

| Evidence | Where / command | Result |
|---|---|---|
| Level checker, conceptual / logical / physical | `tools/drawdb/check_levels.py` (+ `--self-test`) | conceptual 0, physical 0; logical 5 under the developer's updated checker (3 × B16 + 2 × B15, 2026-12-11: `source_snapshot` must leave the System area, `app_settings` / `update_check` become `system:`) — fix waits for the DrawDB MCP server; self-test 26 runs, 0 failures |
| Automated tests (rules, indexes, views, storage, migrations, audit fixes, spec examples, lint, layout, concurrency, restore at volume) | `python3 -B -m unittest discover -s design/db/physical/tests -p "test_*.py"` | all pass (98 on 2026-12-11) |
| Restore at volume: rows + money totals | `test_p10_restore_volume.py` | 30,000 payments; every table count and money total equal; quick_check ok; 0 FK errors |
| Drift: changelog files + migrated schema = design | `python3 -B db/tools/build_changelog.py --check` | drift: none |
| Generated documents, coverage, locks current | `gen_docs.py --check` · `gen_coverage.py --check` · `gen_locks.py --check` | stale: none · targets met · lock drift: none |
| Measured performance baseline | `physical/P8_measured_baseline.md` (`p8_measure.py`) | Q1–Q12 ≤ 13 ms at 10-year load |
| Index list | `physical/index-list.md` | 41 indexes, each with its query or rule |
| Dual audits | `logical/L6_audit/`, `physical/P7_audit/`, `checklist_audit/reports/` + `batchNN_dispositions.md` | AGY + OpenCode; every finding dispositioned |
| Gates and locks | `design/db/gates.md`, `design/db/locks/` | signed 2026-12-10 (see gates.md for the open rows) |
| Schema diff | `schema-diff-20261210.md` | |
| Access baseline | `access-baseline.csv` | |

**Dev / CI vs phone (S12-6.4):** dev and CI use Python 3.13 with SQLite 3.46.1 and Liquibase (CI); the phone uses the app's bundled Python `sqlite3` (SQLite ≥ 3.37.0, checked at start) and `db/tools/migrate.py` on the same changelog files. The CI fingerprint step compares the Liquibase-built schema with the phone runner's. The real Android SQLite version is checked at build step 8 (`handover.md` V1).

**Accepted limitations, recorded (S12-2.11, 7.18, 4.6):** DrawDB cannot re-import SQL (no SQL import in the MCP; DBML re-import fails) — the SQL export was hand-checked instead (`physical/P7_review_freeze.md` §5); backup = 2 copies on 2 media, no WORM (`operations/backup-and-restore.md`).

**Coverage (S12-7.16, 7.17):** inputs 67 / 71 = 94.4 % — the 4 pending are DBC-H1..H4, waived for MVP by the Developer and reviewed at the v1.1 plan (`handover.md` V6); contract fields 188 / 188 = 100 %.

**Build step 8 results:** to be added here (on-device GO run, timed restore, UAT, GO / NO-GO in `go-live-plan.md`).
