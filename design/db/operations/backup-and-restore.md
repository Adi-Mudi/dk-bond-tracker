# Backup and restore — bonds.db

- **Backup:**
  - SQLite online backup gives a consistent snapshot;
  - a SHA-256 hash is computed;
  - the snapshot is encrypted on the device, then uploaded to the owner's Drive (DBC-44, P5 §6).
- **Restore:**
  - the engine verifies the hash, the app marker (`application_id` 'DKBT'), the schema version (never newer than the app), `integrity_check` and the links;
  - it then replaces the file in one atomic step;
  - any failure leaves the current file untouched (NFR-REL-002).
- **Targets:**
  - RPO = the last successful backup, its age shown (NFR-REL-004);
  - restore ≤ 5 min for ≤ 10k ledger rows (NFR-REL-007);
  - restart ≤ 10 s (NFR-REL-005).
- **Tested by:** `tests/integration/test_p5_storage.py` (snapshot + verified restore; refuses foreign or newer files).
- **Key on a new phone:** `design/security/backup-encryption.md` (CR-018, closes inputs §17 O2).

## Backup and restore rules (checklist S10-6.x, S10-4.5, S10-4.6; 2026-12-10)

- **Cadence (S10-6.2):** at most once a day when something changed, after the app is opened, and when the owner taps Back up now (Developer, 2026-12-20; BK rules in `design/security/backup-encryption.md`). `snapshot_status` = `none` before the first backup, `fresh` after a successful one and `stale` when the last backup is older than the stale age. The stale age is app behaviour, not a database design decision (Developer, 2026-12-10): the database stores only the status; the number of days is set by the backup feature (`handover.md` O3).
- **Copies (S10-6.3):** two copies on two media: the live file on the phone (private storage, file-based encryption) and the encrypted backups in the owner's Google Drive (off-device; the last three, and the newest of an earlier installation). The safety copy that the engine makes beside the database before an update (`bonds.before-v<N>.db`) is not a backup: it is only the way back from a bad update, lives 30 days and never goes to Drive (DBC-49, CR-041). There is no third copy and no write-once (WORM) lock: the backup is the owner's own Drive file, which only the owner can delete; Drive's own version history is the owner's setting. Accepted for a one-owner app.
- **Failure shows at once (S10-6.5):** if the snapshot, the encryption or the upload fails, the owner sees a clear error in Settings; `last_backup_at` and `snapshot_status` keep their previous values, and the previous backup in Drive is untouched.
- **Verification after backup (S10-6.7):** the SHA-256 is computed on the phone before upload and stored with the file; every restore checks it first. A server-style automatic weekly restore does not apply on a phone; instead `test_p5_storage.py` restores a snapshot in every CI run and refuses damaged, foreign and newer files.
- **Restore drills (S10-6.4, S10-4.5):** the first on-device restore (timed against the 5-minute target) is at build step 8 (`readiness-checklist.md`); after that, one restore on a real phone per major release.
- **Restore warnings (governance G4, S10-1.4, S10-6.8):** a restore is never automatic and is offered only at the first start after an installation, while no bond and no goal is saved; before restoring, the app shows the backup's date and warns that rows changed or removed after that date — including watchlist entries the owner removed — come back as they were in the backup (`governance/retention-and-erasure.md`, backups vs erasure).
- **Recovery window (S10-4.6):** recovery is to the last full backup. There is no point-in-time recovery from the WAL and no delayed copy: the WAL is checkpointed after Remove and the midnight purge (DBC-43), so removed data cannot be recovered on purpose; Remove itself asks for the full ISIN and a 2-second hold (WL-F3).
- **Key recovery on a new phone:** the same Google account, or the owner's password when the extra lock is on (`design/security/backup-encryption.md`).
