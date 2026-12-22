# Database design change report — CR-022, the old app's import in the coverage lists (2026-12-22)

**No table, column, trigger, view, key or index changed.** PROVISIONAL until the Developer signs (lock `design/db/locks/02_requirements-coverage_pass1_lock.md` v0.5.0, approver pending).

| # | Change | Why |
|---|---|---|
| 1 | `design/db/coverage/requirement_map.py`: new system row `SYS-LEGACY-IMPORT` — app_settings, issuer_company, bond_instrument, goal, bond_position, watchlist_entry, holding, monthly_payment and alert: create | the import of the old app's data (CR-019, `design/db/operations/legacy-import.md`) writes these tables at the first start, but no coverage row named it. Found while writing the spec of FEAT-236 First start (implementation step 7) |
| 2 | `tools/db-design/gen_coverage.py`: the role group "install (first start)" holds `SYS-INSTALL` and `SYS-LEGACY-IMPORT` | the import runs once, in the start sequence before the migrations (`design/backend/runtime-config/runtime-outline.json` D8-3), not as a daily engine job |
| 3 | Regenerated: `crud-matrix.csv` (233 rows and the header line), `entities.csv` (creators), `role-access.csv` (install row) | outputs of the generator; `gen_coverage.py --check` and `gen_locks.py --check` pass |
| 4 | Regenerated: `design/db/dictionary.md` — the lineage line of 9 tables now names SYS-LEGACY-IMPORT as a creator | output of `tools/db-design/gen_docs.py`; `--check` reports stale: none |

**Open:** nothing. The table writes were already in the import design; this change only lists them where the coverage checks and the feature spec read them.
