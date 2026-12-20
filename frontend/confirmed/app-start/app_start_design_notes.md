# App start, locked and fault screens — design notes (FE-S-08)

Confirmed by the Developer on 2026-12-20. Board: `app_start_all_sections.html`.

| Screen | When | Rules |
|---|---|---|
| `start.html` | while the app starts | background #EFF2F5, app icon, app name, turning sync sign (2.4 s a turn); it stands still when the phone asks for reduced motion |
| `locked.html` | behind Android's own unlock window | nothing private is visible; "Unlock" asks for the unlock again |
| `fault.html` | the app cannot start, or a sudden fault | one plain sentence, "Try again" and one small help line; no technical words |

- No amounts and no top or bottom bar on these screens. Buttons are 48 dp high.
- "Your saved data is safe." may be added to the fault screen only when the app can be sure of it.
- Help line under "Try again" (`fault-help`, 13 px, confirmed by the Developer on 2026-12-20): "Still not working? If you have a Google Drive backup, install the app again and restore it. Without a backup, do not remove the app." It is always shown on this screen, because removing the app deletes the data on the phone. Builder: while the flag DRIVE_BACKUP is off no backup can exist, so the line is then only "Do not remove the app: this deletes your saved data."
