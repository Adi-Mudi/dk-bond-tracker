# Database design change report — CR-020, files moved to the new folder plan (2026-12-21)

**No table, column, trigger, view, key or index changed. No SQL text changed.** PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | The changelog moved from `db/changelog/` to `db/on-device/`: `v001/` (six SQL files), `db.changelog-master.yaml` and `connection_pragmas.sql`, all byte-identical | the Developer, 2026-12-21: "migrate to new folder structure, only re arrange no remove". Folder plan 2.5.518 keeps on-device store migrations in `db/on-device/{schema-version}/` (`v001` fits `^v[0-9]{3}$`). The master list moved with `v001/` because the builder and the phone runner read the version folders beside it |
| 2 | The changelog builder and the phone runner moved from `db/tools/` to `tools/db-changelog/` (plan: `tools/{tool}/`, one developer tool written by the project) | same order |
| 3 | Paths in the database design documents, tests, generators and lock records updated to the new places; the generated files rebuilt; lock records rehashed | the files moved, the content did not |
| 4 | Old auditor reports (`checklist_audit/**/*.txt`, `physical/P7_audit/*.txt`) left as written | they are records of what was said on the day |

**Open:** the sub-folders of `design/db/` (`checklist_audit/`, `conceptual/`, `inputs/`, `logical/`, `physical/`, `tools/`) are not in the new plan yet; they are kept where they are until the second move batch (see `docs/restructure/2026-12-21/README.md`).
