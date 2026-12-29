# P5 — Storage and security (db-claude lane)

- Date: 2026-12-10 · Status: **COMPLETE** (one item recorded for the backup feature, §7)
- Method: Connolly & Begg Step 6 (security mechanisms) and Step 4.4 (disk space). SQLite docs: PRAGMA, WAL, secure_delete, trusted_schema, online backup API. Android docs: app-specific storage, file-based encryption, Auto Backup.
- Inputs:
  - WL-X2 / PF-X2: file `bonds.db`;
  - ST-D1: backup is Google Drive only, with no local export or import;
  - ST-D3 + the locked Settings board text;
  - SEC-15: tokens live in the Keystore;
  - DBC-22: Remove leaves no trace;
  - IR-04: a restore validates first and applies atomically.
- Code: `design/db/physical/P5_pragmas.sql` · tests `tests/integration/test_p5_storage.py`. Full suite: **51 tests pass**.

## 1. Promises on the locked Settings screen, and how the database keeps them

| Screen text | What makes it true |
|---|---|
| "All data stays on this device" | One file, `bonds.db`, in the app's **private internal storage**. No other app can read it, and no storage permission is used. It is excluded from Android Auto Backup (§6). |
| "Offline by design — master encryption keys never leave device secure hardware enclave" | **Android file-based encryption**, on by default on every supported Android device: AES-256, with keys bound to the phone's secure hardware and unlocked only when the user unlocks the phone. |
| "Storage Engine **IndexedDB** AES-256" | **Wrong text.** IndexedDB is a web-browser store, and our engine is SQLite. Flagged to the front end: "Storage Engine SQLite · encrypted by Android (AES-256)". |
| "All backups client-side encrypted" | The backup snapshot is encrypted **on the phone** before upload (§6). |
| "Hashing Engine SHA-256" | Every backup snapshot carries a SHA-256 hash, which is checked on restore (§6). |
| "DB Schema v2.4.1" | Must show the real schema version (`PRAGMA user_version`, set by the P6 migrations). Flagged. |

**Why not a second encryption layer inside SQLite (SQLCipher)?** It would need a custom-compiled SQLite inside the Android Python engine, and Android already encrypts the file with AES-256 using hardware keys. This is common practice for a single-user local app. If the threat model ever includes rooted phones, SQLCipher can be added later without any schema change.

## 2. Connection settings (`P5_pragmas.sql`)

| Setting | When | Why |
|---|---|---|
| `auto_vacuum = INCREMENTAL` | once, before the first table | lets the midnight job give freed space back |
| `application_id = 'DKBT'` | once | marks the file as ours; a restore of any other file is refused |
| `foreign_keys = ON` | every connection | SQLite's default is OFF; every link rule depends on it |
| `journal_mode = WAL` | every connection | crash-safe; reading never blocks writing |
| `synchronous = NORMAL` | every connection | safe with WAL: no corruption on power loss |
| `busy_timeout = 5000` | every connection | waits instead of failing on a brief lock |
| **`secure_delete = ON`** | every connection | **deleted data is overwritten**, so DBC-22 "no trace" is physically true |
| `trusted_schema = OFF` | every connection | SQLite's recommended hardening; schema code can only call harmless built-ins |

**Tested and found:**
- **Without `secure_delete`, a removed note stayed readable in the file bytes.** With it, plus a WAL checkpoint, the note is gone.
- Every rule, default, the generated column and the B1 view-trigger work with `trusted_schema = OFF`.

## 3. Engine rules for using the database
1. **One engine process, one writer connection.** Only the repository layer touches SQLite (layer contract 3.1).
2. Every all-or-nothing unit from L4 §6 runs as `BEGIN IMMEDIATE … COMMIT`, which takes the write lock at the start and so never fails halfway on a lock upgrade.
3. Startup checks, in order:
   - SQLite ≥ 3.37 (P0);
   - `application_id` matches (or the file is new);
   - `user_version` is known (migrate up if older, refuse if newer);
   - `PRAGMA quick_check` = ok;
   - `PRAGMA foreign_key_check` is empty.

   On failure: a clear error, plus the offer to restore from the Drive backup. The engine never "repairs" silently.
4. After a **Remove** and after the **midnight purge**: `PRAGMA wal_checkpoint(TRUNCATE)` so deleted data also leaves the WAL file (DBC-43). The midnight job also runs `PRAGMA incremental_vacuum`.
5. `PRAGMA optimize` on close and after the midnight job, so the query planner keeps choosing the P3 indexes as data grows.

## 4. Secrets and personal data
- **Never in the database:** Google OAuth tokens and any keys. They live in the **Android Keystore** (SEC-15).
- Personal data stored locally: positions, payments, goals, an optional email address. It never leaves the phone except in the encrypted Drive backup (ST-D1).
- Minimisation, already designed:
  - raw scraped data is kept one day;
  - alerts are purged by retention;
  - Remove leaves no trace;
  - instants are stored, but no location or device identifiers.

## 5. Size (Step 4.4)
- Empty schema: 308 KB.
- **Heavy volume** (250 holdings × 10 years = 30,000 payments, 5,400 alerts, 20,000 log rows): **12.2 MB**, plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031), together 48.6 MB.

That is small for a phone and for a Drive backup.

**Per table and per index (2026-12-10):** `P8_measured_baseline.md` (generated by `tools/p8_measure.py` from SQLite's `dbstat`) lists the bytes, rows and bytes per row of every table and index at the heavy 10-year load, the 12-month estimate (≈ 615 KB of table data) and each table's size class: every table is **small** (under 1 million rows in 10 years); `alert` and `source_snapshot` are **purge** tables (retention days / midnight clear).

## 6. Backup and restore (ST-D1, DBC-44)
1. **Snapshot:** the SQLite online backup API (`Connection.backup`) gives a consistent copy even while the app is in use.
2. **Hash:** SHA-256 of the snapshot.
3. **Encrypt on the phone**, then upload to the user's Google Drive using Google sign-in. Record `app_settings.last_backup_at` and `snapshot_status`.
4. **Restore:** download, then decrypt, then check, in order:
   - the hash;
   - `application_id`;
   - the schema version (never newer than the app);
   - `quick_check`;
   - `foreign_key_check`.

   Then migrate up if older and **swap atomically** (write a new file, then rename). Any failure leaves the current data untouched.

Tests prove the snapshot, the hash check (a damaged byte is caught), and the refusal of a foreign file or a newer backup.

- **Android Auto Backup must exclude `bonds.db`.** Otherwise Android could silently restore an old, unencrypted copy over a newer database. This is flagged for the Android build (manifest rules).

**Recovery targets** (signed NFR pack NFR-P4, 2026-12-05):

| Target | Value |
|---|---|
| RPO | zero loss of committed local writes (NFR-REL-001); off-device = the last successful Drive backup, its age shown (NFR-REL-004) |
| RTO restart | ≤ 10 s (NFR-REL-005) |
| RTO restore | ≤ 5 min for ≤ 10k ledger rows (NFR-REL-007) |
| Availability | 100 % clean start after abnormal exit (NFR-REL-006) |

## 7. Recorded for the backup feature (not a schema item)
**Recovering a backup on a NEW phone.** The requirements are silent on this. A key that lives only in this phone's secure hardware would make the backup **unrestorable on a new phone**. Industry practice, which WhatsApp's end-to-end encrypted backups also follow: the user sets a **backup password**, the encryption key is derived from it (e.g. scrypt), and this phone may keep a copy of the key in the Keystore for convenience. This needs a developer decision and a front-end screen when the backup feature is built. **It does not change the database design.**

## 8. Requirements and flags (requirements v1.5)
- New requirements:
  - **DBC-42:** private `bonds.db`, Android encryption, no Auto Backup;
  - **DBC-43:** physical no-trace delete;
  - **DBC-44:** verified, encrypted Drive backup and restore.
- Front-end and Android flags:
  - the IndexedDB text;
  - the schema-version label;
  - the Auto Backup exclusion in the manifest.

Next: **P6, migrations and tests.** The Liquibase changelog creates the real `bonds.db`, seeds the 11 data sources and the settings row, and runs the full test suite.

## 9. P7 update (dual audit)
- `busy_timeout` is now the **first** every-connection setting, so the WAL switch can wait for a lock. `migrate.py` also sets it before anything else.
- The midnight job must **read all rows** of `PRAGMA incremental_vacuum` (one row per freed page, e.g. `fetchall()`). Otherwise only one page is freed. This was found by a P7 test.
- A non-database or damaged file now always gives the clear "restore from the Google Drive backup" message.
