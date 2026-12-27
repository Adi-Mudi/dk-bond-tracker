# Google Drive backup: encryption and restore (SEC-P7, SEC-P2)

| | |
|---|---|
| Version | 0.4.0 · 2026-12-20 |
| Status | decided by the Developer on 2026-12-20: every backup is encrypted on the phone; Google sign-in opens it; a password is an optional extra lock, off at the start; restore only after a new installation, as WhatsApp does it. PROVISIONAL until the audit by AGY (first) and Kimi (last) and the final signature |
| Serves | ST-D1, DBC-44, SEC-04, SEC-P2, SEC-P7, OQ-07, NFR-REL-004, NFR-REL-007, ARCH-R-01 |
| Keeps | no local file, no export, no share: the app's hidden folder in the owner's Google Drive is the only place a copy goes |

## 1. What the owner experiences

1. **Turn on:** connect Google Drive. Nothing else is needed: the backup is encrypted on the phone and only the app, signed in to the same Google account, opens it.
   **Extra lock (optional, off at the start):** the owner chooses a password, types it twice and ticks "I wrote this password down". The page says: "If you forget this password, nobody can open your backup."
2. **Every day:** nothing to type. The app backs up by itself at most once a day, when it is opened, is online and something changed. "Back up now" works at any time. The page shows the time of the last backup. With the extra lock on, the app asks "Do you still know your backup password?" after one week, after one month and then every six months; "Later" is possible.
3. **New phone or new installation:** at the first start the app asks "Do you have a backup?". The owner connects the same Google account, chooses a backup by its date, types the password only if the extra lock was on, or goes on without a backup. The question comes only at this first start.
4. **Password forgotten, phone still there:** fingerprint or phone lock, then a new password or the extra lock off. The app makes a new backup at once and then removes the older ones, which nobody could open any more.
5. **Phone and password both lost (extra lock on), or the Google account lost:** the backup cannot be opened.

## 2. Rules

| # | Rule | Why |
|---|---|---|
| BK-1 | Only with the extra lock: the password has 12 to 128 characters; every character and pasting are allowed; no rule about capitals or signs. The page suggests four or more unrelated words. A short list of very common passwords is refused | someone who copies the file can try passwords without any limit, so length matters most |
| BK-2 | The password is never stored, logged or sent. The phone keeps the locking key (account key or password key) in the Android Keystore storage (SecretStore), never in `bonds.db` | a stolen database or log gives nothing |
| BK-3 | Turning the extra lock on or off, changing the password and disconnecting ask for the app lock first | someone holding the unlocked phone cannot take over the backup |
| BK-4 | Restore exists only at the first start after an installation, before any bond or goal is saved. There is no restore in Settings and no mixing of a backup with data on the phone | the Developer, 2026-12-20; saved bonds and payments are never removed or replaced by older data |
| BK-5 | A restore is never automatic. Before it starts, the page shows the date of the backup and says that later changes are not in it | the owner decides |
| BK-6 | The newest three backups of this installation are kept. The oldest is removed only after a new one is uploaded and checked. The newest backup of an earlier installation is also kept | a failed upload never costs the last good copy; an owner who went on without restoring can install again and restore it |
| BK-7 | Any failure leaves the data on the phone and the backups in Drive as they were, and is shown at once with "Try again" | NFR-REL-002, S10-6.5 |
| BK-8 | The owner cannot delete, download or share a backup in the app | FE-S-06 |
| BK-9 | Disconnecting stops new backups and removes the Drive permission and the key from the phone. The page says that the backups stay in Drive | no silent loss |
| BK-10 | When the extra lock is turned on, off or gets a new password, the app makes a new backup, checks it, and only then removes **all** older backups, also the one of an earlier installation that BK-6 keeps; with the extra lock on it also removes the account key file | an older copy without the password would make the extra lock useless |

## 3. The file

One file per backup, name `dkba-<UTC time>.bin`, about 13 MB at heavy use. Order of the parts:

| Part | Content |
|---|---|
| mark | `DKBA1` and a line end: file type and format number |
| header length | 4 bytes |
| header | JSON, readable: format, lock (`account` or `password`), key method and its numbers and salt (password only), time, schema version, app version, size; and the locked data key |
| body | the database copy, locked |

1. **Copy:** the engine takes a consistent copy of `bonds.db` in memory (`sqlite3.Connection.serialize`, inside a read transaction). No unlocked copy is written to a file.
2. **The locking key** is one of two.
   **Account key (normal):** a random 256-bit key, made once on the phone and kept in a second file, `dkba-key.bin`, in the same hidden Drive folder, so that a new phone with the same Google account can open the backup.
   **Password key (extra lock):** scrypt, N = 2^17, r = 8, p = 1, a new random 16-byte salt each time a password is set, 32-byte result. The password is first put in one fixed Unicode form (NFKC), so that the same password typed on another keyboard gives the same key. Python needs `maxmem` raised to 256 MiB; the work uses about 128 MiB for under a few seconds, once, when the password is set or typed.
3. **Data key:** a new random 256-bit key for every backup. It locks the body with AES-256-GCM and a new random 12-byte nonce. The mark and the whole header are bound to the body, so that a changed header is noticed.
4. **Locked data key:** the data key, locked with the account key or the password key by AES-256-GCM and a new nonce, stands in the header.
5. **Check sum:** the engine takes the SHA-256 of the finished file before the upload and compares it with the checksum Google Drive reports for the stored file (`sha256Checksum`; `md5Checksum` when Google does not send the first), so nothing is downloaded again. The SHA-256 is also kept in the file's private properties for the restore. The hash of the plain copy is not published.

Accepted numbers are fixed per format number: a file that names other scrypt numbers is refused, so that a made-up file cannot exhaust the phone.

## 4. Restore, step by step (SEC-P2)

1. First start after an installation (BK-4), Drive is connected. If the phone has a screen lock, it is asked first.
2. The list shows the backups with date and app version. A backup made by a newer app is shown, not selectable: "Update the app first".
3. Download into memory, at most 100 MB; compare size and SHA-256.
4. Check mark, format and numbers; take the account key from Drive, or ask for the password and make the password key; open the data key. If this fails with the extra lock: "Wrong password, or this backup was changed. Try again.", with a growing wait after five wrong tries. Without it: "This backup cannot be opened. Choose another one."
5. Open the body. If this fails: "This backup is damaged. Choose another one."
6. Check the copy: app marker `DKBT`, schema version not newer than the app, `integrity_check`, `foreign_key_check`, and every trigger, view and index equal to the app's own schema (a changed file could carry its own rules).
7. Write the copy to a new file in the private folder, run open migrations on it, then close every database connection, replace `bonds.db` in one step, remove the old `bonds.db-wal` and `bonds.db-shm`, and open it again. The old side files must go: SQLite would apply them to the new file. Until this step nothing on the phone has changed.
8. Keep the locking key on this phone, so that daily backups go on.
9. A restore that fails or is stopped leaves the app empty, and the question is asked again.
10. If the data file of an app in use is damaged, the owner installs the app again and restores; the fault page says so.
11. Gmail is not connected after a restore: permissions are never in a backup.

## 5. Google Drive

- Permission: `drive.appdata` only, asked when backup is turned on, separate from the Gmail permission. The app sees its own hidden folder and nothing else.
- The folder is not visible in Drive. Google deletes it when the owner removes the app, or deletes the app's hidden data, under Drive, Settings, Manage apps. The backup page says this in one sentence.
- The Google project must be set to "In production" before the first real use: while it is "Testing", Google ends every permission after seven days and backups would stop.
- The same Google project must be used for every release; a new project could not see the old backups.

## 6. What this protects against

| Threat | Answer |
|---|---|
| Someone gets into the Google account, extra lock off | **can restore the backup with the app** and see the data. The page says so in one sentence and offers the extra lock. Accepted by the Developer, 2026-12-20 |
| Someone gets into the Google account, extra lock on | sees only locked files; must guess a password of 12 or more characters, each try costs about 128 MiB of memory |
| Google staff, another app, or a copy of one backup file alone | the file is unreadable without the key; another app cannot see the hidden folder. With the extra lock off the key is in the same account, so this is no protection against Google itself |
| Lost or stolen phone | app lock and Android encryption protect the phone; the backup restores on a new one |
| A changed or damaged backup | refused before anything on the phone changes |
| An old backup put back to hide payments | not possible in an app that is in use (BK-4) |
| Someone with the Google account deletes the backups | **not prevented.** The phone still has the data and makes a new backup |
| Phone and password both lost, extra lock on | **accepted by the Developer, 2026-12-20:** the data is lost. The reminder makes it less likely |
| Why no 6-digit code app | a code that changes every 30 seconds checks a person, it cannot encrypt a file; without a server the check could be left out; the code app is often on the lost phone |

## 7. Parts of the app

| Part | Work |
|---|---|
| App shell | extra lock pages, reminder, app lock check, SecretStore for the locking key |
| Engine, backup service | copy, lock, upload, list, restore; the password reaches it once over the guarded local connection and is dropped after use. The Drive account's address and the time of the last e-mail are kept with the two Google connections in the SecretStore, not in the database |
| Database | no change: `is_drive_connected`, `last_backup_at`, `snapshot_status`, `last_backup_schema_version` and `last_backup_hash_algorithm` exist |
| Libraries | scrypt from Python's `hashlib`; AES-256-GCM from the `cryptography` package; no own encryption code |

Operations (contract 0.5.0, CR-API-13): `startDriveConnect`, `disconnectDrive`, `listBackups`, `createBackup`, `restoreBackup`, `setExtraLock`, `removeExtraLock`, `checkExtraLock`. The daily backup is `createBackup` with `automatic: true`, asked by the app after it is opened; the engine decides whether one is due. The flag `DRIVE_BACKUP` stays off until these are built and section 8 passes.

## 8. Proof before it is used with real data

| # | Test | State |
|---|---|---|
| 1 | Right password gives back the same data; wrong password, changed header, damaged and cut-short file are refused; no readable text in the file | **tried on 2026-12-20** on the computer with the real schema and 12.7 MB: all as expected, password key in 0.7 s. This becomes an automatic test |
| 2 | `cryptography` and scrypt with these numbers run on the test phone under Python 3.13 | open, before building: Flet lists prebuilt Android packages of `cryptography`, but a build for exactly this version is not confirmed. The test also watches the memory: scrypt needs 128 MiB for a moment, which a phone with little memory may refuse; then the owner sees "Could not back up" and nothing changes |
| 3 | Backup on one phone, restore on another, within 5 minutes | open |
| 4 | Upload cut off half-way keeps the older backups | open |
| 5 | Foreign file, newer schema, changed triggers are refused | partly covered by `test_p5_storage.py` |

If test 2 fails, the app shell does the locking with a maintained Dart library; the file stays the same.

## 9. Sources

OWASP Password Storage Cheat Sheet (scrypt N = 2^17, r = 8, p = 1); NIST SP 800-38D (AES-GCM); Google, "Store application-specific data" (hidden folder, deletion, `drive.appdata`); Google Cloud help, "Manage App Audience" (seven days while in testing). All read on the original pages on 2026-12-20 and confirmed:

- OWASP names Argon2id first and scrypt with exactly these numbers when Argon2id is not available. scrypt is used here because it is part of Python, so no further Android package is needed.
- Google: the hidden folder is readable only by this app, its files cannot be shared or put in the trash, and it is deleted when the owner removes the app from Drive or deletes the app's data by hand.
- Google: in "Testing" every permission for `drive.appdata` ends after seven days; only name, e-mail and profile permissions are exempt.
- Flet lists `cryptography` 48.0.0 and 43.0.1 for Android and iOS but names no Python version, so test 2 of section 8 stays open.
