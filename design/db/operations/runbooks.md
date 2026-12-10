# Runbooks — bonds.db (the engine automates each step; these say what happens and what the owner sees)

| Situation | What happens | Owner sees |
|---|---|---|
| App start | `migrate.py`: version check → upgrade (atomic per version) → pragmas → `quick_check` + `foreign_key_check` | nothing, or a clear refusal |
| Damaged or foreign file | refused with MigrationError | "restore from the Google Drive backup" |
| File newer than the app | refused | "update the app" |
| Crash mid-write | WAL recovery at next open; the last committed transaction is kept | nothing (NFR-REL-006) |
| Midnight job (or first open after a missed night) | one `job_run` per date: delete old raw snapshots and expired alerts → WAL checkpoint TRUNCATE → `PRAGMA incremental_vacuum` (read all rows) | nothing |
| Remove | one transaction + WAL checkpoint | entry gone, no trace |
| Restore | see `backup-and-restore.md` | success, or a clear failure with the data untouched |
