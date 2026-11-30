# Component Inventory (CI) — Level 2

Living document · whole app · updated in place (ADR-003) · 2026-11-30
Names are verbatim from the page inventory docs. **Shared** = reused on ≥2 pages, identical look/behaviour everywhere (props in · callbacks out · no store coupling). **Page-specific** = built with its page (NEW pills mark not-yet-built).

## 1 · Universal elements (E1–E22 — design-system contract, source: app_essentials § Elements)

| ID | Element | Anatomy / role | Scope |
|---|---|---|---|
| E1 | Top App Bar | back (detail) · title · sync/bell/theme/avatar (fixed order) | SHARED |
| E2 | Bottom Nav | Dashboard · Portfolio · Watchlist · Goals · More | SHARED |
| E3 | GOALS/FORM tabs | buttons "GOALS (n)" / "FORM (n)", sticky top of frames 01–04 | Goals page |
| E4 | Stat cell / strip | MONTHS (never TARGET) · SAVED · ON TRACK · tabular ₹ | SHARED |
| E5 | Goal card | name · dates · Saved ₹ · months signal (one only) · status pill · Check-in + Details | Goals page |
| E6 | Rhythm row | month · invested ₹ · returns +₹ · pill (Due Soon/MISSED/done) | Goals page |
| E7 | Check-in form | Amount · Date · Note (optional) · Record check-in + Save draft — inline, local-first | Goals page |
| E8 | Buttons | primary / secondary / ghost / destructive / link-style · verb label ≤4 words · press −6% / 150ms · size naming sm/md/lg shared across all elements | SHARED |
| E9 | Text input | label above (no asterisk) · helper/error below (icon+text, never colour alone) · height = theme input token (no raw px) | SHARED |
| E10 | Overflow menu ⋮ | page-allowed items only (goals: Edit goal · Archive goal — no Remove ever) | SHARED |
| E11 | Banner | icon + headline + body (info / warning) | SHARED |
| E12 | Empty state | icon · headline · body · CTA | SHARED |
| E13 | Status pill | Behind / Due Soon / On Track / Completed — colour + TEXT paired | SHARED |
| E14 | Progress rail | thin bar, no numbers/targets on it | SHARED |
| E15 | IconButton | icon only · mandatory screen-reader ACTION label · invisible ≥48dp hit area · split from Button so a11y is unmissable | SHARED |
| E16 | Checkbox | box + label · single or group | SHARED |
| E17 | Radio | circle + label · group only | SHARED |
| E18 | Toggle (switch) | track + thumb + label | SHARED |
| E19 | Divider | 1dp rule · spacing from E3 scale | SHARED |
| E20 | Badge | count/short label chip · colour + text | SHARED |
| E21 | Tooltip | anchored hint · hover/focus opens | SHARED |
| E22 | Avatar | circle · image or initials | SHARED |

## 2 · Shared kit registry

`frontend/confirmed/essentials/app_components.html` — **40-type kit + 8 page-specific (P1–P8)**, audited (Essential 16 PASS). Kit ids cited by the FCM: FAB + · KIT33 Segmented control · KIT27 Rating Watch alert card · KIT36 Guarded remove dialog · KIT19 Severity chip · KIT31 Callout note · KIT9 Computed read-out (7 ids). Kit #16 hold-2s confirm exists in the registry (app_components #16) but the FCM cites the page id W4 Hold-2s Confirm instead.

## 3 · Watchlist set — 21 shared + 15 page-specific = 36 (source: watchlist_components.html)

| ID | Component | Flags | Size |
|---|---|---|---|
| E1 | Top App Bar | (+ detail back-variant) | organism |
| E2 | Bottom Nav |  | organism |
| E8 | Button | variant prop | atom |
| E9 | Text Input | type variants | atom |
| E10 | Overflow menu ⋮ |  | molecule |
| E11 | Banner |  | molecule |
| E12 | Empty State |  | organism |
| E13 | Status Pill | 4-tier variant | atom |
| E14 | Progress Rail |  | atom |
| E16 | Checkbox |  | atom |
| E15 | IconButton |  | atom |
| E17 | Radio |  | atom |
| FAB | FAB + (create) | reused kit | atom |
| E4 | Stat cell / strip |  | molecule |
| KIT33 | Segmented control (tabs) |  | molecule |
| KIT27 | Rating Watch alert card |  | molecule |
| KIT36 | Guarded remove dialog |  | organism |
| KIT19 | Severity chip |  | atom |
| E20 | Badge |  | atom |
| KIT31 | Callout note |  | molecule |
| KIT9 | Computed read-out |  | atom |

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| W1 | Company Card | NEW | organism |
| W2 | Nested Row (HELD/WATCH) | NEW variant prop | molecule |
| W3 | Multi-Broker Compare + Radio | NEW | molecule |
| W4 | Hold-2s Confirm | NEW | atom |
| W5 | Fetch States ×4 | NEW state prop | molecule |
| W6 | Auto/You-Enter Chips | NEW | atom |
| W7 | COMING SOON chip | NEW | atom |
| W8 | Best Yield chip | NEW | atom |
| W9 | Move Top Context Card | NEW | molecule |
| W10 | Ledger Skeleton | NEW H1 | organism |
| W11 | Load More | NEW H4 | atom |
| W12 | Detail Header | E1 variant | organism |
| W13 | Suggestion chips | NEW | atom |
| W14 | Scroll-to-top (TOP) | NEW H3 | atom |
| W15 | Locked ISIN chip | NEW | atom |

Note: E14 Progress Rail is an inventory row but NOT rendered on watchlist cards (CP4: board renders no rail — no FCM row).

## 4 · Goals set — 10 shared + 11 page-specific = 21 (source: goals_components.html)

| ID | Component | Flags | Size |
|---|---|---|---|
| E1 | Top App Bar |  | organism |
| E2 | Bottom Nav |  | organism |
| FAB | FAB + (create) | reused kit | atom |
| E8 | Buttons |  | atom |
| E9 | Text Input |  | atom |
| E10 | Overflow menu ⋮ |  | molecule |
| E11 | Banner |  | molecule |
| E12 | Empty State |  | organism |
| E13 | Status Pill |  | atom |
| E14 | Progress Rail |  | atom |

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| G1 | GOALS/FORM tabs | NEW | molecule |
| G2 | Goal Card | NEW | organism |
| G3 | Months Signal | NEW | atom |
| G4 | Auto Readout Card | NEW | molecule |
| G5 | Create Form | NEW | organism |
| G6 | Detail/Form Top Bar | E1 variant | organism |
| G7 | Saved-so-Far card | NEW | molecule |
| G8 | Derivation Table | LOCKED | organism |
| G9 | Linked Bonds card | NEW | molecule |
| G10 | Linked Bond Row | LOCKED | molecule |
| G11 | Scroll-to-top | NEW | atom |

## 5 · Dashboard set — 8 shared + 14 page-specific = 22 (source: dashboard_all_sections.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (brand + sync + bell + avatar; back variant on detail) · E2 Bottom Nav · E8 Buttons · E13 Status Pill (4-tier: Danger / Maturing / On-going / Matured) · E15 IconButton (sync, overflow) · E20 Badge (bell count) · KIT33 Segmented control (top tabs + Ledger|Cashflow sub-tabs) · FAB + (create).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| D1 | KPI Stat Card | NEW | molecule |
| D2 | Status Filter Chip (count) | NEW | atom |
| D3 | On-going Summary Bar | NEW | molecule |
| D4 | Holding Card (overview) | NEW | organism |
| D5 | Section Header + actions (FY + Filter/CSV) | NEW | molecule |
| D6 | Ledger Month Row | NEW | molecule |
| D7 | Cashflow Rhythm Card | NEW | molecule |
| D8 | Month Chip Selector | NEW | molecule |
| D9 | Month Summary Row | NEW | molecule |
| D10 | Payout Row (date chip) | NEW | molecule |
| D11 | Detail Top Bar (back variant) | E1 variant | organism |
| D12 | Holding Detail Header | NEW | molecule |
| D13 | Detail Section List (total + month rows) | NEW | organism |
| D14 | Detail Action Stack | NEW | molecule |

## 6 · Settings set — 8 shared + 10 page-specific = 18 (source: settings_all_sections.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (back variant on subscreens; carries the hide-amounts eye next to sync) · E2 Bottom Nav (Settings active) · E8 Buttons (primary Connect Google Drive; disabled Sync now — no ghost rendered) · E15 IconButton (top-bar eye, sync, notifications bell, back) · E18 Toggle (all switch rows) · E20 Badge (NEW pills, COMING SOON pill, bell count, 3 active pill) · E22 Avatar (DK circle in top bar) · KIT33 Segmented control (App lock timeout option set).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| S1 | Settings Overview Row | NEW | molecule |
| S2 | Settings Group Header | NEW | atom |
| S3 | Switch Row (label + helper) | NEW | molecule |
| S4 | Segmented Option Row | NEW | molecule |
| S5 | Spec Row (read-only label/value) | NEW | molecule |
| S6 | Master Switch Card | NEW | organism |
| S7 | Alert Toggle Card | NEW | molecule |
| S8 | Connect Service Card (Google Drive) | NEW | organism |
| S9 | Info Callout | NEW | molecule |
| S10 | Subscreen Header (back + title) | E1 variant | organism |

## 7 · Alerts set — 8 shared + 4 page-specific = 12 (source: alerts_all_sections.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (eye-off + sync + notifications bell + avatar) · E2 Bottom Nav (More active) · E8 Buttons (list-card text Dismiss / Open · detail primary Open bond · detail tonal secondary Dismiss) · E12 Empty State (icon + headline + helper) · E13 Status Pill (severity pill on detail only — danger red pair) · E15 IconButton (eye, sync, notifications bell, back) · E20 Badge (bell count) · E22 Avatar (DK circle in top bar).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| A1 | Severity Filter Chip (count) | NEW | molecule |
| A2 | One-line Alert Card | NEW | molecule |
| A3 | Advisory Detail Card | NEW | organism |
| A4 | Detail Action Stack | NEW | molecule |

## 8 · Search set — 11 shared + 9 page-specific = 20 (source: search_all_sections.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (eye-off + sync + notifications bell + avatar) · E2 Bottom Nav (More active) · E8 Buttons (Cancel text / Fetch primary / Register outline / View Covenants link) · E9 Text Input (search field instance: magnifier + query + clear X) · E11 Banner (privacy footer / local-index info / app-bar invariance notes) · E12 Empty State (No recent searches icon + headline + helper) · E13 Status Pill (On-going / Watchlist / AA rating chips) · E14 Progress Rail (linked-goal 57.5% bar, no numbers on bar) · E15 IconButton (eye, sync, notifications bell, clear X) · E20 Badge (bell count, INDEXED, Exact ISIN Detected / DIRECT FETCH READY) · E22 Avatar (DK circle).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| Q1 | Search Field Bar | NEW | organism |
| Q2 | Scope Pill (count) | NEW | atom |
| Q3 | Discovery Capability Row | NEW | molecule |
| Q4 | Result Group Header | NEW | molecule |
| Q5 | Portfolio Result Card | NEW | organism |
| Q6 | Watchlist Candidate Card | NEW | organism |
| Q7 | Linked Goal Card | NEW | organism |
| Q8 | ISIN Direct Card | NEW | organism |
| Q9 | Zero-Match Block | NEW | molecule |

## 9 · About set — 8 shared + 6 page-specific = 14 (source: about_all_sections.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (eye-off + sync + notifications bell + avatar) · E2 Bottom Nav (About active) · E8 Buttons (Check for updates primary AND outline variants · Update now primary · Later outline · Remind me tomorrow link) · E11 Banner (offline-by-design footer + update modal body) · E13 Status Pill (Verified Stable green pair) · E15 IconButton (eye, sync, notifications bell, open_in_new, close) · E20 Badge (bell count) · E22 Avatar (DK circle).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| B1 | Identity Block | NEW | molecule |
| B2 | Version Header (version + pill) | NEW | molecule |
| B3 | Provenance Row | NEW | molecule |
| B4 | Update Status Row | NEW | atom |
| B5 | Update Modal | NEW | organism |
| B6 | Update Modal Actions | NEW | molecule |

## 10 · App frame set — 6 shared + 1 page-specific = 7 (source: static_layout.html)

**Shared instances (cite CI canonical ids):** E1 Top App Bar (56px, brand left, Sync FIRST → eye-off → bell badge → avatar) · E2 Bottom Nav (5 destinations) · E8 Buttons (Add Bond via FAB flow) · E15 IconButton (sync, eye, bell) · E20 Badge (bell count) · E22 Avatar (DK circle) · FAB + (56px #28595B right:16 bottom:104).

**Page-specific (NEW — build first):**

| ID | Component | Flags | Size |
|---|---|---|---|
| FA1 | Sync Status Control | NEW | molecule |

FA1 anatomy: accent icon + relative-time label (just now / 2h ago / yesterday / 24h ago) · states Synced / Syncing (rotating) / Success · FAILURE red #9C3B44 icon+label with warning dot, persists until next successful fetch · state legend ships on the spec sheet.

## 11 · Pages pending component inventory (Q11 queue)

**NONE — ALL PAGES + ESSENTIALS INVENTORIED.** **CSV Export page REMOVED (no-export ruling 2026-11-30; never inventoried).** **Portfolio DONE (CP2 2026-11-30: 12 shared + 20 F-family = 32; see portfolio_components.html — NOTE: portfolio's 2 dark mobile exports removed 2026-11-30, board is the source). Dashboard DONE (relock 2026-11-30: 8 shared + 14 D-family = 22; see §5). Settings DONE (relock 2026-11-30: 8 shared + 10 S-family = 18; see §6). Alerts DONE (relock 2026-11-30: 8 shared + 4 A-family = 12; see §7). Search DONE (relock 2026-11-30: 11 shared + 9 Q-family = 20; see §8). About DONE (relock 2026-11-30: 8 shared + 6 B-family = 14; see §9). App frame DONE (relock 2026-11-30: 6 shared + FA1 Sync Status Control = 7; see §10). Essentials DONE (§1 universal E1–E22 + §2 40-type kit — the design-system component inventory itself; FEAT-222…226).** **CSV Export page REMOVED (no-export ruling 2026-11-30; never inventoried).** **Portfolio DONE (CP2 2026-11-30: 12 shared + 20 F-family = 32; see portfolio_components.html). Dashboard DONE (relock 2026-11-30: 8 shared + 14 D-family = 22; see §5). Settings DONE (relock 2026-11-30: 8 shared + 10 S-family = 18; see §6). Alerts DONE (relock 2026-11-30: 8 shared + 4 A-family = 12; see §7). Search DONE (relock 2026-11-30: 11 shared + 9 Q-family = 20; see §8). About DONE (relock 2026-11-30: 8 shared + 6 B-family = 14; see §9).**

**Collection verification (2026-11-29; portfolio added 2026-11-30; dashboard added 2026-11-30; settings added 2026-11-30; alerts added 2026-11-30; search added 2026-11-30):** watchlist 21+15=36 rows verbatim vs `frontend/confirmed/watchlist/watchlist_components.html` · goals 10+11=21 rows verbatim vs `frontend/confirmed/goals/goals_components.html` · elements 22 rows vs `app_essentials.html` § Elements · dashboard 8 shared + 14 D-family vs locked `frontend/confirmed/dashboard/dashboard_all_sections.html` · settings 8 shared + 10 S-family vs locked `frontend/confirmed/settings/settings_all_sections.html` · alerts 8 shared + 4 A-family vs locked `frontend/confirmed/alerts/alerts_all_sections.html` · search 11 shared + 9 Q-family vs locked `frontend/confirmed/search/search_all_sections.html` (3 frames). Counts: universal 22 · kit pointer 40-type · watchlist 36 ✓ · goals 21 ✓ · portfolio 32 ✓ (12 shared + 20 F-family) · dashboard 22 ✓ (8 shared + 14 D-family) · settings 18 ✓ (8 shared + 10 S-family) · alerts 12 ✓ (8 shared + 4 A-family) · search 20 ✓ (11 shared + 9 Q-family) · about 14 ✓ (8 shared + 6 B-family) · app_frame 7 ✓ (6 shared + FA1) · essentials = §1+§2 ✓ · 0 pages pending.
