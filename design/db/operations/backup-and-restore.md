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
- **Tested by:** `design/db/physical/tests/test_p5_storage.py` (snapshot + verified restore; refuses foreign or newer files).
- **Open:** backup-key recovery on a new phone belongs to the backup feature design (inputs §17 O2).
