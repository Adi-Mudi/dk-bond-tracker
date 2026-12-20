# Google Drive backup — design notes (FE-S-19)

Confirmed by the Developer on 2026-12-20. Board: `backup_all_sections.html`.

- Design behind the pages: `design/security/backup-encryption.md`. Requirements ST-D1 and ST-D3.
- The password is optional ("Extra lock"), off at the start. `restore_password` shows only for a backup with the extra lock.
- The restore pages exist only at the first start after an installation: no top bar, no bottom bar, and no restore in Settings. Android Back goes one step back: password, list, question.
- When the extra lock is turned on, older backups without it are removed, so one list never mixes both kinds of this installation.
- `extra_lock_reminder`: the sheet is the design; the dimmed Dashboard behind it is an example only.
- Names, dates, amounts and the address are sample data.
