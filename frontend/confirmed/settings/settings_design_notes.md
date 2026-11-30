# Settings — Design Notes (LOCKED 2026-11-25)

## Flow
Four sections as tabs (GENERAL active default) = the backend SECTIONS tuple (general, notifications, share, data). Factory defaults = empty-first state. No FAB; all controls inline. Email test, import/export, auto-fetch consent live in their sections.

## Rulings
1. Approved by developer (2026-11-25: "settings okay").
2. Research upgrade added: top search + suggestion chips (Appearance, Alerts, Backup, Auto-fetch).
3. Title corrected (branding leak fix).

## Research
- src/views/settings.py SECTIONS + prefs (privacy_on_startup, share flags, alert prefs), src/prefs.py, auto-fetch consent routes (ILF-12..14), email test.
- Mobile settings patterns: search-first, sectioned lists, switch rows.

## RELOCK round (2026-11-30, developer "all good locked")

- **Nordic Mist Light 4-frame redesign** replaced the dark 4-section board (chain 2971887709706737978 → 8a18fc0dfd7f4f06898ab16027d755b6; import md5 556cc8566ba1701626f7d055bd25ccbb; dark v1 archived canvas_archive/2971887709706737978.html).
- **Research basis:** Apple HIG Settings pattern + Android settings pattern (overview-first, parent switches, no version-in-settings was suggested but KEPT per developer "guidance is not mandatory") + finance-community privacy norms.
- **Developer rulings folded in:** hide amounts in TWO places (top-bar eye next to sync + settings rows) · export format/share blocks removed entirely (no personal-data sharing) · backup Google Drive only (no local export/import) · all 3 alert toggles default ON · auto-fetch OFF + COMING SOON · Email dispatch → **Email alert** with greyed skeleton removed (round-3 fix) · NO theme picker (Q12) · NO factory reset (existing delete flows only).
- **NEW-for-review pills (approved implicitly by lock):** App lock timeout, Privacy statement row, Email alert master, Auto-fetch master, overview current-value rows.
- Verification: 12/12 token gates + one-eye-per-top-bar before each import.
