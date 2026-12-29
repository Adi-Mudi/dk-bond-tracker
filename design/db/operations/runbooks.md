# Runbooks — bonds.db (the engine automates each step; these say what happens and what the owner sees)

| Situation | What happens | Owner sees |
|---|---|---|
| App start | `migrate.py`: version check → upgrade (atomic per version) → pragmas → `quick_check` + `foreign_key_check` | nothing, or a clear refusal |
| Upgrade fails | before the upgrade a checked copy `bonds.before-vN.db` is made; free space of 3 times the file with its write-ahead log is needed, with less nothing starts; a stop in the middle leaves the old version whole, and the next start tries again; the copy: it lives 30 days: the engine deletes it at the first start after that, only when the present database has the present version and is healthy (DBC-49, CR-041), or when a second upgrade puts a new, checked copy in its place | "Phone storage is full — free some space and try again." for too little space, else "The app could not start. Tap Try again." |
| Way back after an update | within 30 days the copy `bonds.before-vN.db` can be put back as `bonds.db` for the older app; after that only the Google Drive backup is left. `bonds.before-vN.since` beside it holds the time from which the 30 days count; without it they begin at the next start | nothing |
| Damaged or foreign file | refused with MigrationError | "restore from the Google Drive backup" |
| File newer than the app | refused | "update the app" |
| Crash mid-write | WAL recovery at next open; the last committed transaction is kept | nothing (NFR-REL-006) |
| Midnight job (or first open after a missed night) | one `job_run` per date: delete old raw snapshots and expired alerts → WAL checkpoint TRUNCATE → `PRAGMA incremental_vacuum` (read all rows) | nothing |
| Remove | one transaction + WAL checkpoint | entry gone, no trace |
| Restore | see `backup-and-restore.md` | success, or a clear failure with the data untouched |
| Security defect found by the developer (possible data exposure) | the Developer decides within 72 hours: fix release + in-app notice explaining what to do (e.g. rotate the backup password, delete an old backup); no authority notice — personal use (`governance/retention-and-erasure.md`, breach response) | an in-app notice with the action to take |
| Disk full (`SQLITE_FULL`) | the transaction rolls back whole (nothing half-written); the engine returns an error; a backup snapshot that fails for space leaves the old backup untouched | "phone storage is full — free some space and try again" |
| Database busy (`SQLITE_BUSY` after `busy_timeout` 5000 ms) | the unit of work fails cleanly before any change (`BEGIN IMMEDIATE`); the engine retries once, then returns a retryable error | "try again" (rare: one writer process) |
