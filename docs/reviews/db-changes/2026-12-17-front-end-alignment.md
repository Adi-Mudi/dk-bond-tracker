# Database design change report — front-end alignment (2026-12-17)

**Why this report exists.** Developer instruction 2026-12-17: "if you touch anything in the database design, keep separate report". Every database-related change made on branch `contract-upgrade` is listed here.
**Status.** PROVISIONAL — decided by the PM under the Developer's full-access delegation of 2026-12-17; the Developer signs or changes it at the final sign-off (pre-implementation Stage 6.2).
**Rule applied.** The front-end design (`design/frontend/stitch/confirmed/`) is locked and is never edited; the other documents follow it.

## 1. Summary
| # | Item | Change | Schema change? |
|---|---|---|---|
| 1 | DBC-04 company limit editable in Settings | Version 1 uses the stored default Rs 1,00,000; not editable (no field in the locked Settings design) | No |
| 2 | DBC-07 per-company override | Back end keeps the rule; the version 1 app never sends an override (no dialog in the locked Move design) | No |
| 3 | DBC-06 limit error | Shown with the app's existing error pattern; no new screen | No |
| 4 | WL-X7 / ST-X5 auto-delete | Marked superseded in the RTM by DBC-11 (the auto-delete row is not in the locked Settings design) — already the DB rule | No |
| 5 | WL-C4 duplicate active ISIN | Marked superseded in the RTM by DBC-01 — already the DB rule | No |
| 6 | prefs.driveConnected meaning (OD-3) | `app_settings.is_drive_connected` keeps meaning the Drive backup grant; the Gmail grant is reported by the new prefs.gmailConnected, derived from the SecretStore — no column added | No |

## 2. Files changed
- `docs/planning/db_claude_core_rules_psrs_20261209.json` 1.6 → 1.7.0-dev.2: `front_end_alignment` on DBC-04 and DBC-07; new `front_end_design_needed_resolution` (dev.1); `phase_note` on DBC-04 / DBC-07 and `contract_flags_status_2026_12_17` — which of the old contract flags CR-API-05 resolved (dev.2, CR-API-05 audit).
- `docs/planning/dk_bond_tracker_global_rtm_20261130.json` v1.1 → 1.2.0-dev.2 (dev.2: rule-id range text fixed in its changelog): DBC-01…44 + DBC-H1…H4 (48 rows) added (area "Core data rules"); WL-C4, WL-X7, ST-X5 superseded; DBC-04 / DBC-07 phase "split".
- No file under `design/db/` was changed. `schema.sql`, the locks and the baseline `db-baseline-1.1.0` are untouched.

## 3. What the back end must know
- The company limit comes from `app_settings` (default Rs 1,00,000); the move check (DBC-05 / DBC-06) is unchanged; `limitOverride` stays supported (CR-API-04) but is not sent by the version 1 app (catalog HO-CT-10).
- `prefs.gmailConnected` is derived from the stored Google grant; `prefs.driveConnected` reads `app_settings.is_drive_connected` (false until the Drive backup operations ship with SEC-P7).

## 4. Implementation notes (screens are not edited)
- Settings "Storage Engine IndexedDB AES-256": the Flutter screen shows the real value "SQLite · encrypted by Android (AES-256)".
- Settings "DB Schema v2.4.1": the screen shows the real schema version (`PRAGMA user_version`).
- Android manifest: exclude `bonds.db` from Android Auto Backup (DBC-42) — deployment design.
