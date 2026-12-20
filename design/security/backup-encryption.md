# Google Drive backup: encryption and restore (SEC-P7, SEC-P2)

| | |
|---|---|
| Version | 0.2.0 · 2026-12-20 |
| Status | decided by the Developer on 2026-12-20: a password the owner chooses, and restore only after a new installation, as WhatsApp does it; this design is PROVISIONAL until the audit by AGY and OpenCode and the final signature |
| Serves | ST-D1, DBC-44, SEC-04, SEC-P2, SEC-P7, OQ-07, NFR-REL-004, NFR-REL-007, ARCH-R-01 |
| Keeps | no local file, no export, no share: the app's hidden folder in the owner's Google Drive is the only place a copy goes |

## 1. What the owner experiences

1. **Turn on:** connect Google Drive, choose a backup password and type it twice, tick "I wrote this password down". The page says: "If you forget this password, nobody can open your backup."
2. **Every day:** nothing to type. The app backs up by itself at most once a day, when it is opened, is online and something changed. "Back up now" works at any time. The page shows the time of the last backup.
3. **New phone or new installation:** at the first start the app asks "Do you have a backup?". The owner connects the same Google account, chooses a backup by its date and types the password, or goes on without a backup. The question comes only at this first start.
4. **Password forgotten, phone still there:** fingerprint or phone lock, choose a new password, the app makes a new backup at once. The old backups still need the old password until they are replaced.
5. **Phone and password both lost:** the backup cannot be opened by anyone.

## 2. Rules

| # | Rule | Why |
|---|---|---|
| BK-1 | The password has 12 to 128 characters; every character and pasting are allowed; no rule about capitals or signs. The page suggests four or more unrelated words. A short list of very common passwords is refused | someone who copies the file can try passwords without any limit, so length matters most |
| BK-2 | The password is never stored, logged or sent. The phone keeps only the key made from it, in the Android Keystore storage (SecretStore), never in `bonds.db` | a stolen database or log gives nothing |
| BK-3 | Setting or changing the password and disconnecting ask for the app lock first | someone holding the unlocked phone cannot take over the backup |
| BK-4 | Restore exists only at the first start after an installation, before any bond or goal is saved. There is no restore in Settings and no mixing of a backup with data on the phone | the Developer, 2026-12-20; saved bonds and payments are never removed or replaced by older data |
| BK-5 | A restore is never automatic. Before it starts, the page shows the date of the backup and says that later changes are not in it | the owner decides |
| BK-6 | The newest three backups of this installation are kept. The oldest is removed only after a new one is uploaded and checked. The newest backup of an earlier installation is also kept | a failed upload never costs the last good copy; an owner who went on without restoring can install again and restore it |
| BK-7 | Any failure leaves the data on the phone and the backups in Drive as they were, and is shown at once with "Try again" | NFR-REL-002, S10-6.5 |
| BK-8 | The owner cannot delete, download or share a backup in the app | FE-S-06 |
| BK-9 | Disconnecting stops new backups and removes the Drive permission and the key from the phone. The page says that the backups stay in Drive | no silent loss |

## 3. The file

One file per backup, name `dkba-<UTC time>.bin`, about 13 MB at heavy use. Order of the parts:

| Part | Content |
|---|---|
| mark | `DKBA1` and a line end: file type and format number |
| header length | 4 bytes |
| header | JSON, readable: format, key method and its numbers, salt, time, schema version, app version, size; and the locked data key |
| body | the database copy, locked |

1. **Copy:** the engine takes a consistent copy of `bonds.db` in memory (`sqlite3.Connection.serialize`, inside a read transaction). No unlocked copy is written to a file.
2. **Password key:** scrypt, N = 2^17, r = 8, p = 1, a new random 16-byte salt each time a password is set, 32-byte result. The password is first put in one fixed Unicode form (NFKC), so that the same password typed on another keyboard gives the same key. Python needs `maxmem` raised to 256 MiB; the work uses about 128 MiB for under a few seconds, once, when the password is set or typed.
3. **Data key:** a new random 256-bit key for every backup. It locks the body with AES-256-GCM and a new random 12-byte nonce. The mark and the whole header are bound to the body, so that a changed header is noticed.
4. **Locked data key:** the data key, locked with the password key by AES-256-GCM and a new nonce, stands in the header.
5. **Check sum:** SHA-256 of the finished file is kept in the Drive file properties and compared after the upload. The hash of the plain copy is not published.

Accepted numbers are fixed per format number: a file that names other scrypt numbers is refused, so that a made-up file cannot exhaust the phone.

## 4. Restore, step by step (SEC-P2)

1. First start after an installation (BK-4), Drive is connected. If the phone has a screen lock, it is asked first.
2. The list shows the backups with date and app version. A backup made by a newer app is shown, not selectable: "Update the app first".
3. Download into memory, at most 100 MB; compare size and SHA-256.
4. Check mark, format and numbers; make the password key; open the data key. If this fails: "Wrong password, or this backup was changed. Try again." There is a growing wait after five wrong tries.
5. Open the body. If this fails: "This backup is damaged. Choose another one."
6. Check the copy: app marker `DKBT`, schema version not newer than the app, `integrity_check`, `foreign_key_check`, and every trigger, view and index equal to the app's own schema (a changed file could carry its own rules).
7. Write the copy to a new file in the private folder, run open migrations on it, then replace `bonds.db` in one step. Until this step nothing on the phone has changed.
8. Keep the password key on this phone, so that daily backups go on.
9. A restore that fails or is stopped leaves the app empty, and the question is asked again.
10. If the data file of an app in use is damaged, the owner installs the app again and restores; the fault page says so.
11. Gmail is not connected after a restore: permissions are never in a backup.

## 5. Google Drive

- Permission: `drive.appdata` only, asked when backup is turned on, separate from the Gmail permission. The app sees its own hidden folder and nothing else.
- The folder is not visible in Drive. Google deletes it when the owner removes the app under Drive, Settings, Manage apps. The backup page says this in one sentence.
- The Google project must be set to "In production" before the first real use: while it is "Testing", Google ends every permission after seven days and backups would stop.
- The same Google project must be used for every release; a new project could not see the old backups.

## 6. What this protects against

| Threat | Answer |
|---|---|
| Someone gets into the Google account | sees only locked files; must guess a password of 12 or more characters, each try costs about 128 MiB of memory |
| Lost or stolen phone | app lock and Android encryption protect the phone; the backup restores on a new one |
| A changed or damaged backup | refused before anything on the phone changes |
| An old backup put back to hide payments | not possible in an app that is in use (BK-4) |
| Someone with the Google account deletes the backups | **not prevented.** The phone still has the data and makes a new backup |
| Phone and password both lost | **accepted by the Developer, 2026-12-20:** the data is lost |

## 7. Parts of the app

| Part | Work |
|---|---|
| App shell | password page, app lock check, SecretStore for the password key |
| Engine, backup service | copy, lock, upload, list, restore; the password reaches it once over the guarded local connection and is dropped after use |
| Database | no change: `is_drive_connected`, `last_backup_at`, `snapshot_status`, `last_backup_schema_version` and `last_backup_hash_algorithm` exist |
| Libraries | scrypt from Python's `hashlib`; AES-256-GCM from the `cryptography` package; no own encryption code |

Operations the contract needs (next contract version): connect and disconnect Drive, set the backup password, back up now, list backups, restore one backup. The flag `DRIVE_BACKUP` stays off until these are built and section 8 passes.

## 8. Proof before it is used with real data

| # | Test | State |
|---|---|---|
| 1 | Right password gives back the same data; wrong password, changed header, damaged and cut-short file are refused; no readable text in the file | **tried on 2026-12-20** on the computer with the real schema and 12.7 MB: all as expected, password key in 0.7 s. This becomes an automatic test |
| 2 | `cryptography` and scrypt with these numbers run on the test phone under Python 3.13 | open, before building: Flet lists prebuilt Android packages of `cryptography`, but a build for exactly this version is not confirmed |
| 3 | Backup on one phone, restore on another, within 5 minutes | open |
| 4 | Upload cut off half-way keeps the older backups | open |
| 5 | Foreign file, newer schema, changed triggers are refused | partly covered by `test_p5_storage.py` |

If test 2 fails, the app shell does the locking with a maintained Dart library; the file stays the same.

## 9. Sources

OWASP Password Storage Cheat Sheet (scrypt N = 2^17, r = 8, p = 1); NIST SP 800-38D (AES-GCM); Google, "Store application-specific data" (hidden folder, deletion, `drive.appdata`); Google Cloud help, "Manage App Audience" (seven days while in testing). Read through a web search on 2026-12-20; the numbers are checked again against the original pages at the audit.
