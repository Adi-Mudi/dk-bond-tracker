# Database design change report — CR-019, import of the old app's data (2026-12-20)

**No table, column, trigger, view, key or index changed.** PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | New document `design/db/operations/legacy-import.md`: how the data of the old app is copied at the first start after the update | the Developer, 2026-12-20: the new app must install as an update of the old one; DC-018 and NFR-CMP-002 ask to keep every row |
| 2 | `design/db/inputs/inputs_baseline.md` said "no data migration in MVP"; corrected | it contradicted DC-018. Both apps use the file name `bonds.db`, so without an import the new app would stop at its first start |

**Open:** the place of the import marker, and one owner question (two unfinished bonds of one company in old data), see the document, §2 and §6. A schema change, if needed, gets its own change request.
