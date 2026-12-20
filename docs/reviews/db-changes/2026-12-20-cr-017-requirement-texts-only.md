# Database design change report — CR-017, requirement texts only (2026-12-20)

**No table, column, trigger, view or index changed.** `schema.sql`, the ERDs and the migrations are untouched. PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | `design/db/coverage/requirement-extraction.csv` and `coverage-report.md` rebuilt from PRD 1.5.0-dev.3 | the version 1 change batch changed requirement texts and added acceptance cases (`docs/planning/v1-change-batch.md`, changes 2 to 8, 11 to 13 and 15) |

The goal link, the rating alerts, the suggested brokers and the backup use columns that exist already. Still to follow, with a separate record: the four state names in DBC-29 and the status lists that repeat it.
