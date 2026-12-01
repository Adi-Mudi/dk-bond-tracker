# About — Design Notes (LOCKED 2026-11-25)

## Flow
First open = not-checked minimal card -> Check for updates (manual) or automatic launch check -> popup ONLY on newer version -> Later/Remind persists (update/dismiss route + prefs). About content = 4 thin rows, no nested boxes.

## Rulings
1. Previous design rejected: bloated -> rebuilt clean/minimal (developer Q2).
2. Auto popup required; never shown on current version (verified against about.py + updater).
3. Title branding fixed (Goals leak).
4. Approved 2026-11-25.

## Research
- src/views/about.py (APP_VERSION, BUILD_NOTES, check_for_updates/store_update_result, /update/dismiss), src/updater.py.
- Release-popup-on-launch behavior = v1.0.10 three pillars (skill GOOD #10).

## RELOCK round (2026-11-30, developer "all good, proceed")

- **Nordic Mist 3-frame redesign** replaced the dark board (chain 12247414898024903709 → a0ebdb1c61fe48648628c5c6d50a28f1; import md5 6e117ccfdf833ade587550f30d9b0a63; dark v1 archived canvas_archive/12247414898024903709.html).
- **Research basis:** mobile minimalism (remove until nothing more can go) · one idea per screen · trust/privacy stated plainly · legal copy in proper rows · 48px targets · actions in thumb zone.
- **Kept locked behaviors:** quiet first-open init (version + Check for updates + not-checked status) · hairline provenance rows (Release notes / Source / Feedback SLA / License MIT) · offline-by-design footer · **silent update modal ONLY when newer version exists** (Update now / Later / Remind me tomorrow).
- **Addition:** eye-off (hide-amounts) in top bar for cross-page consistency (old board lacked it).
- **Exclusions verified:** no export/CSV (no-export ruling), no theme picker, no factory reset — 13/13 token checks before lock.
