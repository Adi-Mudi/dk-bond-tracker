# Database design change report — CR-018, state names and backup texts (2026-12-20)

**No table, column, trigger, view, key or index changed.** `schema.sql`, the ERDs and the migrations are untouched. PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | DBC-29 and the texts that repeat it (conceptual design, glossary, state models, L3, L4, P4): four bond states, Danger, Maturing, On-going, Matured; Danger carries its reason, missed payout or rating lowered | the Developer, 2026-12-20 (FE-S-20). The state is computed when it is read; nothing is stored |
| 2 | "Maturing" starts 90 days before the maturity date | nobody had set it before; confirmed by the Developer on 2026-12-20. One label at a time, Danger always before Maturing |
| 3 | Coverage lists: `dangerReason`, `extraLockOn` and the fields of the eight backup operations are mapped (contract 0.5.0, CR-API-12, CR-API-13) | new contract fields; computed or kept outside the database |
| 4 | `operations/backup-and-restore.md`: at most one backup a day when something changed and on Back up now, the last three kept, restore only at the first start after an installation, key on a new phone | the Developer, 2026-12-20 (FE-S-19). The five backup columns of `app_settings` exist already |
| 5 | L5 validation: a row for the backup operations | follows 3 |

**Open:** the note boxes of the two diagrams (`design/db/erd/logical_erd.json`, `physical_erd.json`) still say "one active ISIN per company" and "50 contract operations". Diagrams are changed in DrawDB first, and the DrawDB server could not be reached on 2026-12-20. The notes are text only.

**After release 2.1.0 (2026-12-20):** the release removed `-dev.2` from the version line of `design/db/conceptual/glossary.json`, so its signed fingerprint did not match. `tools/db-design/gen_locks.py` now uses the released form, like `tools/versioning/check_locks.py`, and the fingerprint in `04_conceptual_pass1_lock.md` was written again. No design content changed.
