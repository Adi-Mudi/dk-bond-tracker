# Foundations — Themes & Tokens

Living doc · 2026-11-29 · source of truth = Stitch design systems + the locked theme boards (this file routes, never copies values wholesale).

## The 4 locked themes (whole app)

| Theme | Mode | Primary | Status |
|---|---|---|---|
| **Nordic Mist ★** | LIGHT | `#28595B` | **PRIMARY — single focused base (Q12 named base, 2026-11-29)** |
| Harbor Navy | DARK | `#8AAEDB` | locked, parked |
| Warm Ledger | LIGHT | `#264362` | locked, parked |
| Deep Fjord | DARK | `#75B5B8` | locked, parked |

- Midnights legacy: Midnight Ledger = legacy dark default, migrates into the dark family (no light pair).
- Full token matrix (bg/surface/raised/border/ink/muted/success/warning/error): `design/frontend/stitch/confirmed/watchlist/watchlist_themes_board.html` rows 01–04 (each LOCKED with full 5-frame flow) + `design/frontend/stitch/confirmed/essentials/app_essentials.html` theme section.
- Stitch design systems: `DK Bond Tracker — Nordic Mist (Primary)` (id `15691284188091282126`, LIGHT, Inter, radius 12) · Harbor · Warm · Fjord (project `16804812002355326779`).
- Tokens layer (community model: primitive → semantic → component): component tokens live inside each locked board's CSS `:root`; a generated token export lands here when the token stage runs (not yet — honest gap).

## Rules
- Only Nordic Mist is in active focus until the developer confirms it complete (Q12) — other themes are LOCKED but parked.
- Token change = behaviour change (Essential 16): any token edit is reviewed like code (contrast/layout/weight).
- The active-theme holder in the app = Riverpod `theme` state (app_essentials state table row 2).
