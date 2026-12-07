---
name: android-application-design
description: Use when building or reviewing the DK Bond Tracker Android app or its Flutter frontend design — symptoms include broken in-place updates, data loss on update, touch targets below 48px, hover-dependent UI, missing device evidence, Flutter Android device test failures, debug-signed release APKs, Stitch design pipeline mistakes (direct HTML edits, stale exports, lock imports), layout drift from the locked app_frame, or status-ordering/data-mirroring violations. Covers the Stitch design pipeline, locked design packages, touch contract, signing/update safety, device evidence, and Q8 install-once rule.
---

# Android Application Design — DK Bond Tracker

## IMPORTANT RULES (absolute — no exceptions)

1. **Stitch MCP ONLY for all design work.** Every design and redesign goes through Stitch (`generate`/`edit` → `download --format html` by screen id). Direct local edits to design HTML/CSS (sed/python/write tools) are FORBIDDEN (D17) — including as a fallback when Stitch misbehaves; retry once, then edit a different screen node instead.
1e. **STITCH SCOPE + LOCK REGISTRY.** The Stitch project is FOR FRONTEND DESIGN ONLY — never paste documents, specs, notes, or another agent's material into it (other agents may share the account/project). Before any Stitch work, read `frontend/confirmed/STITCH_LOCK_REGISTRY.json`: locked screens (9 as of 2026-11-25) are read-only references — never regenerate or overwrite them; only pending_review screens are open for approved redesign edits.
1d. **MODEL POLICY: quality first, speed second** (developer 2026-11-25). Default to the BETTER Stitch model (Gemini 3.8 Flash standard) for all design edits; FLASH_LITE only for trivial metadata patches when the user asks for speed — and never for structural changes (lite edits corrupted board layout once: duplicate fragments, collapsed columns). If an edit's quality is doubtful, re-do it on the standard model even if slower.
1c. **EMPTY-STATE-FIRST.** Every page design begins from the EMPTY page (first-open: zeroed stats, empty ledger, form hidden until FAB +, no mock data), then content layers on top. The empty state is always part of the all-sections board as its own column.
1b. **ALL-SECTIONS LAYOUT — the standing format.** EVERY design deliverable is produced and presented as ONE ROW, MULTIPLE COLUMNS: all sections of the page as side-by-side 412px phone frames (48px gaps), full flow at a glance. This is the default for designing, reviewing, and iterating — never a long single-column mockup, never a partial single-section view. Single-column exists only INSIDE each phone frame.
2. **Redesign = update the SAME file.** Never create a new filename for a redesign iteration. Remove the old file first, then write the export under the identical filename, md5-verify byte-identical, and import to the same confirmed path. New parallel files (v2/v3/optimized/variants) fragment the design set and are rejected.


## Overview
Android is the ONLY deliverable (web dropped 2026-11-24). The old WebView wrapper is removed (#337); the frontend is rebuilt in **Flutter from the locked designs in `frontend/confirmed/`** — design work happens exclusively in the **Stitch MCP** (D17), with the locked `app_frame` chrome as the primary contract. Still-critical app engineering: stable release signing with fingerprint guard, CSV backup/restore, 48px touch targets, consent-first background fetch, and per-release device evidence.

## Design Pipeline (Stitch era — learned 2026-11-24/25; lock-package items 8-10 sourced from community handoff research 2026-11-25: storyflow.so, desisle.com, eleken.co, gfx-art.org, idealogic 7-point DoR)
1. **app_frame first** (`frontend/confirmed/app_frame/`) — chrome contract (56px bar: brand left, sync/bell/avatar right, no titles/search in bar; sticky section tabs; 5-nav; FAB 56 right:16/bottom:104; 412dp, one column). Pages inherit it unchanged; page designs fill only the dynamic zone.
2. **Stitch MCP only** — `stitch generate/edit` → `download --format html` by screen id → same-filename overwrite (remove old first) → md5-identical import to `frontend/confirmed/<page>/`.

## CLEAN-THEN-IMPORT checklist (MANDATORY — all design surfaces)

**Same rule for Stitch frontend AND DrawDB backend diagrams:** reclean existing files first, then import/write the new one only. Never leave duplicates or legacy copies.

### Universal steps (every design update)
1. **Inventory** the target folder (e.g. `frontend/confirmed/<page>/` or `docs/database_design/drawdb/`).
2. **Remove old first** — delete superseded/legacy files before writing the new export (same-filename overwrite for Stitch; single `mcp_export_live.json` for DrawDB).
3. **Import/write once** — one canonical file path; no v2/v3/parallel clones; no backup screenshots in the design folder.
4. **Verify** — only the kept set remains; md5/feature-check as applicable; no file still listed in README/INDEX that was deleted.
5. **Update indexes** — validation_report hashes, INDEX, README in the same commit.
6. **Commit** deletions + replacement together.

### Surface-specific
| Surface | Remove first | Then import |
|---------|--------------|-------------|
| **Stitch (frontend)** | Old HTML at same path (already rule 2 / Design Pipeline #2) | `download --format html` → same filename → md5-identical |
| **DrawDB (backend/DB)** | Duplicate JSON clones + legacy screenshots | Fresh `export_diagram` → **only** `mcp_export_live.json` |

### Forbidden
- Keeping “backup” copies of the same diagram next to the live file
- Adding `*_v2`, `*_old`, `*_backup` design JSON/HTML in the design folder
- Hand-editing DrawDB JSON instead of MCP export
- New Stitch filename for a redesign (update SAME file)

### STOP if
Folder has >1 identical-content design file → STOP, dedupe (clean-then-import) before any new write.

3. **Lock-import checklist (12 items, never miss any)** — community-researched handoff completeness: section HTMLs; all-sections review board; manifest CSV; navigation_flow; design_notes (incl. rejected directions); research_references; Stitch source JSONs per screen; INDEX entry + R5 PASS; commit on `front-design-upgrade`; **states coverage** (empty/loading/error/long-content documented per section — engineers must never invent them); **accessibility notes** (focus order, accessible names, contrast ≥4.5:1, touch ≥48px in the manifest); **non-negotiables vs preferences** (the WHY layer: locked chrome/ordering/tokens vs adjustable, so undrawn cases become decisions).
4. **One-page-many-sections boards** — review board = one row of phone frames (48px gaps) showing every section of the page in a single HTML.
5. **Backend mirroring** — only show data the engine computes (amounts exist ONLY on paid months per `queries/grid.py`; never invent due amounts).
6. **Ordering**: 4-tier status everywhere status-sorted (Danger → Maturing → On-going → Matured); date views current-first (left/top), old last.
7. **Verification before overwrite**: feature-check the export (chrome trio, FAB right-4/bottom-[104], nav-5, tabs, tokens) + headless-Chrome screenshot; only then replace the locked file.

## WHEN to Use / NOT Use

| Use When | Do NOT Use When |
|---|---|
| Building or reviewing Stitch design work (generate/edit/download, lock imports) | Editing design HTML/CSS files directly — D17 forbids it; the Stitch MCP is the only design surface |
| Configuring release signing, CI secrets, `keystore.properties` | Building release APKs by hand — RELEASING.md states "you never build or sign a release APK by hand" |
| Implementing touch interactions or back-button handling in Flutter widgets | Depending on hover — banned (core platform is touch) |
| Writing device test plans or Flutter Android headless runs | Uninstalling/reinstalling between test runs — Q8 rule: `pm clear` only |
| Auditing update contract or data safety | Using `allowBackup="true"` without import — `allowBackup="false"` + CSV restore is the model |

## BAD DESIGN Catalogue

| # | Pattern | Why Wrong | Evidence |
|---|---|---|---|
| 1 | Debug-signed releases v1.0.4–v1.0.7: per-build ephemeral `~/.android/debug.keystore` | Different signature per CI job → `INSTALL_FAILED_UPDATE_INCOMPATIBLE`; uninstall required → total data loss (`allowBackup="false"` + no import) | Discussion #259; v1.0.7 notes mislabelled "caveat"; owner phone + Flutter Android reproduced 2026-11-14 |
| 2 | Signing scaffold existed (`release.jks`, `keystore.properties`, CI secrets) but `build.gradle` had no `signingConfig` | Release pipeline incomplete | Discussion #259 Root cause 2 |
| 3 | `MainActivity.java` had CSV DownloadListener but no `shouldOverrideUrlLoading` | About-page external links opened inside WebView, breaking standalone-app flow | Discussion #274 Bug context |
| 4 | About → Check now only wrote timestamp, always flashed "newest" | No real update check | Discussion #274 current-state map; fixed v1.0.10 |
| 5 | Two nav patterns coexisted (drawer + bottom tabs) | Root cause of #203 one-way toggles | Discussion #261 Problem §2; interim patch `cf01317`; structurally fixed by D2 drawer removal |
| 6 | Hover-only alert list / UI | Unusable on touch (core platform) | Instructions §5; CU-16; fixed Wave 2 `d9d0631` |
| 7 | ISIN lookup as full-page `location.assign` reload; popup re-opened after Apply | Device-verified: read as "duplicate input"; values "jumping" | Discussion #279; watch.html:889/899/914-924; data safety held (`ERR-watch-dup`) |
| 8 | Legacy Waydroid issues (RETIRED 2026-12-06) — do not use Waydroid | Old Chaquopy path abandoned | Official Flutter Android build + adb only (Q8/Q10) |
| 9 | #272 Stage-1 brainstorm prematurely declared complete; developer ruled NOT complete (OP1–3), Stage 2 blocked | Process miss visible in record | #272 change log 2026-11-16 |
| 10 | First #261 audit overstated completion; corrected on re-audit | Audit integrity | full_session_report went_wrong_after[4] |
| 11 | `allowBackup="false"` (AndroidManifest.xml:11) with no import feature | Uninstall = total data loss | Discussion #259; v1.0.7 rollout reproduced |
| 12 | Auto-fetch re-scraped every known ISIN on every cold start | In-memory cooldown + module-global both reset on restart; no persisted window | Discussion #272 root cause; fixed by 12h persisted policy |

| 13 | Direct-HTML "drift fallback" on design files during EDIT_NOT_SAVED streaks | Violated D17; one-time amnesty granted 2026-11-24 then REVOKED — Stitch edits only | brainstorm D17 round-notes |
| 14 | Overwriting a locked file from a STALE Stitch source (old screen missing FAB/refinements) | Would regress the lock — always feature-check the export (chrome/FAB/nav/tokens) + screenshot first | dashboard source 60a002ec vs lock, 2026-11-24 |
| 15 | Trusting `stitch find` to verify fresh generates/edit results | Known index anomaly — new screens absent; verify by id (get/download) from the operation response | anomaly log items a-c |
| 16 | Quota exhaustion mid-batch (daily credits hit at ~03:40) | Batch died half-done; lesson: budget 400 credits/day, probe cheaply, keep verbatim regen prompts, dual-account API-key env is possible | 2026-11-24 incident + APP_SKELETON Appendix A |
| 17 | Wide dropdown filter bars, duplicate page titles, page-name in bar + nav | Eats mobile screen, confusing; fixed by icon-cluster single row, bar = brand only, nav = page indicator | portfolio iterations items Q1-Q3 |
| 18 | Showing due amounts the backend never computes | Design showed invented data; backend carries amounts ONLY on paid months | queries/grid.py research |
| 19 | New filenames per design iteration (v3, optimized, single_row...) | Fragmented the design set; rule: SAME filename, remove-old-then-write | developer order 2026-11-24 |
| 20 | PNG/image exports after HTML-only rule | Wasted space/tokens; HTML only, evidence via headless screenshots when needed | developer order 2026-11-24 |

## GOOD DESIGN Catalogue

| # | Standard | Value / Rule | Evidence |
|---|---|---|---|
| 1 | Stable release signing | Owner-generated `release.jks` (never committed, offline backup); `signingConfig` via gitignored `keystore.properties` + `DKBT_RELEASE_*` GitHub secrets in protected `android-release` env with owner approval | PR #260; v1.0.8 notes; RELEASING.md |
| 2 | Fingerprint guard | `scripts/check-release-signature.sh` fails job if APK fingerprint ≠ pinned certificate | v1.0.8 notes; RELEASING.md |
| 3 | CI release triggers | Only on `v*` tags; protected environment | RELEASING.md |
| 4 | Data safety | Machine-format CSV backup (`/export.csv?scope=backup`) + one-tap atomic restore in Settings (bad file aborts with row number, duplicate re-import refused) | v1.0.8 notes; PR #260 |
| 5 | Honest release UX | Every release note from v1.0.8 leads with in-place-update message; names exactly who needs one-time migration; About page carries update/migration guide | v1.0.8–v1.0.11 notes; PR #260 D-D |
| 6 | Touch contract | 48px tap targets, 48px inputs, 16px text on BOTH platforms; hover banned; Android back closes overlays first (`onBackPressed` + `closeTopOverlay` + popstate) | Instructions §5; #261 D1/D2; commits `0761c80`, `2c9815c` |
| 7 | Largest system font wrap test | Mandated by instructions §5; issue #262 CU-16 | Instructions §5 |
| 8 | ~~One-stylesheet parity~~ **SUPERSEDED (2026-11-24)** | WebView wrapper removed (#337); parity is now **design-package parity** — Flutter widgets are built 1:1 from `frontend/confirmed/` locked HTML + manifests | D18 Flutter target; #337 |
| 9 | ~~WebView link handling~~ **SUPERSEDED (2026-11-24)** | WebView gone; Flutter uses `url_launcher` for external links (decide at F4 build stage) | #337 removal commit 34df2c60 |
| 10 | Real update check | About → Check now compares against GitHub Releases; release popup on launch | Discussion #274 three pillars; v1.0.10 |
| 11 | ISIN/form UX (device-verified) | Option C in-page lookup (no reload), applied marker, local-first answers (ILF-03/04), facts-at-watch / purchase-at-move, months readouts, model-B one-time auto-fetch consent (Auto-fetch / Not now, default OFF) | Discussions #279/#280 → #281 locked; `d279_isin_fetch_ux.html` (`e9aa393`, `405c2b9`) |
| 12 | Fetch policy | Auto-fetch ≤ once per 12h persisted in DB; per-ISIN manual refresh with 60s guard + "data from ..." freshness cue; deleted bonds stop refetching | Discussion #272 FINAL FETCH POLICY; AFR-01..11; v1.0.10 notes item 2 |
| 13 | Consent-first background fetch | One-time first-open dialog (Auto-fetch / Not now), Settings toggle default OFF, Last synced + Sync now; 12h counter starts only after opt-in | ILF-12..14; `405c2b9`; v1.0.11 note 4 |
| 14 | Device evidence discipline | Per-release dirs (`android/evidence/v110/` ISIN popup sequence; `v111/` 2525d49, b98724b); headless recipe (adb forward endpoint smoke, uiautomator dump, logcat FATAL scan); 7 base checks + 8 feature scenarios | Device test plan v1.10; v1.0.10/v1.0.11 release notes |
| 15 | Waydroid runbook retired | `docs/waydroid_headless_runbook.json` deleted 2026-12-06 | Use official Flutter Android adb path only |
| 16 | Q8 testing rule | Install build ONCE per delivery; reset state with `pm clear com.dkbondtracker.app` (not uninstall); `adb install -r` for store-style updates; `am force-stop` for cold starts; full uninstall only for signature/manifest changes or broken package | Project AGENTS.md Q8 2026-11-12; aligned with Android Test Orchestrator clearPackageData |

| 17 | Stitch-era design pipeline | app_frame primary → page-by-page single-page designs (all sections in one board) → 9-item lock import → INDEX R5 | Design Lock Import Checklist, AGENTS.md 2026-11-25 |
| 18 | Ordering rules | 4-tier status (Danger > Maturing > On-going > Matured) + date views current-first; written into DESIGN.md + manifests | developer rulings 2026-11-25 |
| 19 | Dense mobile row patterns | Two-line issuer cells (name + mono ISIN never truncated), frozen ID column, horizontal-scroll full-bleed tables | research: setproduct/css-tricks/jamesrossjr 2026-11-25 |
| 20 | Verification discipline | feature-check list before lock overwrite + headless-Chrome screenshot + md5 byte-identical import | portfolio/dashboard locks |


## Quick-Reference Table

| Symptom / Pattern | Right Way |
|---|---|
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | Stable `release.jks` + `signingConfig` + fingerprint guard |
| Data loss on update | CSV backup/restore + in-place update messaging |
| Touch targets < 48px | 48px/48px/16px on both platforms; never shrink on desktop |
| Hover-dependent UI | Tap/click open; tip-macro popups; hover banned |
| WebView links open inside app | ~~shouldOverrideUrlLoading~~ **superseded** — Flutter `url_launcher` (F4 stage) |
| Direct local edit of design HTML | Stitch MCP `edit`/`generate` only (D17); feature-check export before replacing a lock |
| `stitch find` misses a fresh screen | Known index anomaly — use `stitch get/download screen <id>` from the generate/edit response |
| `EDIT_NOT_SAVED` from Stitch | Retry once, then edit the UPSTREAM/base screen node with a combined prompt — never fall back to local edits |
| About update check always "newest" | Real GitHub Releases comparison |
| Drawer + bottom tabs both present | Bottom tabs only; remove drawer (D2) |
| ISIN full-page reload + popup re-open | Option C in-page lookup with applied marker |
| Auto-fetch every cold start | 12h persisted window + per-ISIN 60s guard |
| No auto-fetch consent | One-time dialog (Auto-fetch / Not now), default OFF |
| Uninstall/reinstall between tests | `pm clear com.dkbondtracker.app` (Q8 rule) |
| Flutter Android device session dies / adb offline | Do not follow retired Flutter Android device runbook — never re-diagnose |
| Debug-signed release APK | CI builds only on `v*` tags in protected env with owner approval |
| `allowBackup="true"` without import | `allowBackup="false"` + CSV restore is the model |

## Common Mistakes

1. **Building release APKs by hand** — RELEASING.md: "you never build or sign a release APK by hand"; CI pipeline is the only path.
2. **Committing `keystore.properties` or `release.jks`** — Both gitignored; `release.jks` offline backup only.
3. **Editing design files locally (sed/python/direct write)** — D17 absolute: design changes go through Stitch MCP only; exports replace files same-filename after a feature-check.
4. **Depending on hover** — Core platform is touch; hover dependencies are banned.
5. **Using `title` attribute for explanations** — Banned; use tip-macro popups.
6. **Uninstalling between test runs** — Q8 rule: `pm clear` only; full uninstall only for signature/manifest changes.
7. **Using Waydroid or the old runbook** — retired 2026-12-06; use only the official Flutter Android build + adb (Q8/Q10).
8. **Shipping debug-signed releases** — v1.0.4–v1.0.7 were broken; v1.0.8+ require protected `android-release` env + owner approval.
9. **Creating new Stitch screens for redesigns** — redesign = edit existing screens; generating new ones wastes quota/canvas (learned 2026-11-24).
10. **Assuming auto-fetch works without consent** — Consent-first model: 12h counter starts only after opt-in (ILF-12..14).
11. **Skipping device evidence** — Per-release dirs mandatory; headless recipe + uiautomator + logcat FATAL scan.
12. **Catalog/design-doc lag** — `docs/design_catalog.json` v1.5 (2026-11-12) misses post-11-12 locks; backfill required.