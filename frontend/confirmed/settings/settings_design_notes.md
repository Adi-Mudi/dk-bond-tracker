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

## AGY audit round 1 (2026-11-30) — DISAGREE 5 MAJOR / 2 MINOR, all verified REAL, all fixed

- F-SET-01 (design): frame 02 Hide amounts switch rendered ON vs overview Off/default OFF → stitch micro-fix to OFF (screen a0fdb756aab542e6854bf48cb1923d68, v5, import md5 643a8a9262f6b080bc72101e7e782669). NOTE: stale HTML comment `<!-- Switch ON -->` remains (stitch artifact; visual state is OFF).
- F-SET-02 (PSRS): ST-D2 AC dropped non-existent "Enable auto-fetch" child (only Sync now exists).
- F-SET-03 (FCM): FEAT-154 no longer cites E18 Toggle (overview rows are value+chevron, zero switches).
- F-SET-04 (FI+FCM): FEAT-169 renamed "Documented defaults (alerts + biometric ON, others OFF)".
- F-SET-05 (CI+FCM): §6 shared list 7→8 (added E22 Avatar; E15 +bell; E20 +bell count +3 active; E8 primary/disabled, no ghost); FEAT-151 cites E15/E20/E22.
- F-SET-06 (PSRS): all multi-AC test expecteds merged (6 tests).
- F-SET-07 (CI+FCM): Settings (+Dashboard) removed from pending lists.
- C5 rulings PASS · C6 cross-doc IDs PASS (AGY).
