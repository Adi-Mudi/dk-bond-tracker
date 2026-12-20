# Database design change report — CR-019, import of the old app's data (2026-12-20)

**No table, column, trigger, view, key or index changed.** PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | New document `design/db/operations/legacy-import.md`: how the data of the old app is copied at the first start after the update | the Developer, 2026-12-20: the new app must install as an update of the old one; DC-018 and NFR-CMP-002 ask to keep every row |
| 2 | `design/db/inputs/inputs_baseline.md` said "no data migration in MVP"; corrected | it contradicted DC-018. Both apps use the file name `bonds.db`, so without an import the new app would stop at its first start |
| 3 | `design/db/verification/legacy_import_proof.py`: test import of the old tables into the real schema, with a stop at every step: OK | audit round 1 (AGY): fields and defaults were missing in the plan |

**Open:** nothing. The file names show whether an import is finished, so no marker and no schema change is needed.
