# ADR-0019 — A save is remembered with its answer, database version 6 (CR-047)

- Status: accepted 2026-12-30: that no save is stored twice by the Developer (line 13 of the audit report of tab 1); the shape of the table by Claude for the Developer (PROVISIONAL, final signature at the end)
- Context: the app gives each tap on Save a key and sends it again when no answer came. The engine knew the keys only in its memory. When it stopped after the write and before the answer, the repeat was a new save for it. For the Watchlist the company rule catches that; a payment has no such rule.
- Options: A, a table that is written in the transaction of the save; B, a file beside the database (can differ from the database after a stop); C, only the memory, as before.
- Decision: option A.
  1. `saved_answer` keeps the key, the mark of the request and the answer, word for word. It is written in the same transaction as the save: both are stored, or neither.
  2. A repeat with the same key and the same request gets the kept answer and changes nothing. The same key with another request is refused (422). A refusal or an error is not kept, because nothing was written.
  3. A row stays 24 hours, at most 500 rows. The next write takes the old ones away. No timer.
  4. Remove leaves no trace (DBC-32): it also takes away the kept answers that name the entry.
  5. The request itself is not kept, only its SHA-256 mark.
  6. Version 6, forward only: one table is added, nothing is rebuilt, no other table, index, view or trigger changes.
- Consequences: 21 tables, 64 triggers; `user_version` 6. The upgrade is of the tier Low; the safety copy is `bonds.before-v6.db` and lives 30 days (DBC-49). About 2 KB for each save, so at most about 1 MB.
