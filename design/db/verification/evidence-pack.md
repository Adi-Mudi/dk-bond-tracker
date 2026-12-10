# Evidence pack — database design (as of 2026-12-10)

| Evidence | Where | Result |
|---|---|---|
| Level checker, conceptual / logical / physical | `tools/drawdb/check_levels.py` | 0 errors at each level |
| Automated tests (rules, indexes, views, storage, migrations, audit fixes) | `design/db/physical/tests/` | 73 pass |
| Drift check: files + migrated schema = design | `python3 db/tools/build_changelog.py --check` | drift: none |
| Generated documents up to date | `python3 design/db/tools/gen_docs.py --check` | stale: none |
| Dual audits | `design/db/logical/L6_audit/`, `design/db/physical/P7_audit/`, `design/db/checklist_audit/reports/` | all findings fixed or recorded |
| Freeze tags | `v0.2.3-db-claude-conceptual`, `v0.5.0-db-claude-logical`, `v0.5.1-db-claude-physical` | |
| Schema diff | `schema-diff-20261210.md` | |
| Access baseline | `access-baseline.csv` | |
