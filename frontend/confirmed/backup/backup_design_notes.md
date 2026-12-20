# Google Drive backup — design notes (FE-S-19)

Confirmed by the Developer on 2026-12-20. Board: `backup_all_sections.html`.

- Design behind the pages: `design/security/backup-encryption.md`. Requirements ST-D1 and ST-D3.
- The password is optional ("Extra lock"), off at the start. `restore_password` shows only for a backup with the extra lock.
- The restore pages exist only at the first start after an installation: no top bar, no bottom bar, and no restore in Settings. Android Back goes one step back: password, list, question.
- When the extra lock is turned on, older backups without it are removed, so one list never mixes both kinds of this installation.
- `extra_lock_reminder`: the sheet is the design; the dimmed Dashboard behind it is an example only.
- Names, dates, amounts and the address are sample data.
- For the builder: `backup_running` shows 64 % as an example. The engine answers only when the backup is finished, so the app shows the moving bar and "Backing up…" without a number; the same for `restore_running`.
- The account address comes from `driveEmailAddress` in the settings; when Google does not send it, the row says "Google Drive".
- `restore_choose`: the list can show a fourth backup, the newest one of an even earlier installation (BK-6). The sentence about the three newest backups stays as it is.
