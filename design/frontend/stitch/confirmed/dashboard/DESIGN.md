# Design System: DK Bond Tracker (Frontend Redesign, Track A)

> **Implementation target: Flutter** (developer decision D18, 2026-11-24) — this design system (tokens, components, navigation) is built as Flutter widgets (single Dart codebase → web + Android). The backend engine is preserved behind a JSON API adapter; the old Flask/Jinja and native-Java frontends are removed and rebuilt from scratch. Source of truth for colors/typography/spacing below maps directly to Flutter `ThemeData` + widget tokens.
>
> **Platform scope update (developer decision, 2026-11-24): ANDROID-ONLY going forward.** After the current redesign phase completes, the WEB application is dropped — all subsequent design and implementation work targets the Android application only. Web artifacts already produced remain as reference history; every new design ships as a MOBILE/ANDROID pair. The static chrome, tokens, and component contracts below remain authoritative for the Android build.

Status: redesign specification v3.0 (2026-11-30, **NORDIC-ONLY edition** — supersedes the v2.0 multi-theme model per developer Q12 ruling: ONE theme only). Extracted from the locked 4-window review board (`dashboard_all_sections.html`, screen `bfb65e4d…`). This document governs all redesigned screen generation. Functionality is unchanged; only the design system, components, and navigation are redesigned.

## 1. Visual Theme Model (ONE theme — Nordic Mist Light)

**Q12 ruling (developer, 2026-11-30): Nordic Mist Light ONLY — no theme variants, no switcher.** DKBT ships a single light theme: airy mist-gray canvas, white surfaces, hairline borders, deep-teal accent. Every screen ships rendered in this theme.

- **Nordic Mist Light**: canvas `#EFF2F5`, content surface `#FFFFFF`, frame content `#F8FAFC`, hairline `#CFD7E2`, ink `#18212C`, slate `#525F70`, single accent `#28595B` (active states, primary buttons, FAB, active tabs).
- Atmosphere keywords: calm, airy, minimal chrome, hairline borders, one confident deep-teal accent, tabular numerals, 8px grid, flat surfaces over heavy shadows. Status is never color-only — always color + text label.

The former Midnight Ledger / Paper Ledger / Sepia Ledger themes are RETIRED (archived in git history). No appearance switcher exists in the topbar or Settings.

## 2. Color Role Contract (Nordic Mist Light tokens)

Roles are named once; the single theme supplies the values. Canvas is the app background (never content). Surfaces build a flat ladder: canvas < frame-content < surface. Semantic status pairs are tuned fg/bg, never inverted blindly.

| Role | Nordic Mist Light (ONLY) |
| --- | --- |
| canvas (page background) | `#EFF2F5` |
| frame-content (inside phone frames) | `#F8FAFC` |
| surface (cards, nav, sheets) | `#FFFFFF` |
| hairline (1px borders) | `#CFD7E2` (subtle divider `#E4E9EF`) |
| ink (primary text) | `#18212C` |
| slate (secondary text) | `#525F70` |
| accent (primary buttons, active nav/tabs, FAB, active filters) | `#28595B` |
| on-accent (labels on accent fill) | `#FFFFFF` |
| focus ring (2px, 2px offset) | `#28595B` |
| danger-fg / danger-bg (Danger, TDS outflow, red amounts) | `#9C3B44` / `#FCE8E6` |
| due-fg / due-bg (Due, Maturing, LOCKED badge) | `#8C5409` / `#FEF3D6` (badge border `#F3D58C`) |
| paid-fg / paid-bg (Paid, On-going) | `#28614E` / `#E6F4EA` |
| scheduled-fg / scheduled-bg | `#28595B` / `#E4E9EF` |
| matured-fg / matured-bg (Matured, dimmed) | `#525F70` / `#EFF2F5` |
| scrim (dialogs, sheets) | `rgba(24,33,44,0.45)` |

Contrast floor: every fg/bg pair and text role clears 4.5:1 (body text targets 7:1). All pairs above verified against the locked board.

**Emphasis rule (developer feedback, 2026-11-23)**: bright semantic colors are reserved for ACTIVE states (On-going, Danger, Upcoming Due); terminal states (Matured, settled, fully received) render LOW emphasis — muted gray/slate amounts, muted chips. Emphasis = needs attention.

**Status priority order (developer update 2026-11-25 — FOUR tiers)**: status-bearing attention lists sort visually by urgency — **Danger/overdue rows FIRST, MATURING rows (bond approaching redemption) SECOND, On-going/active rows THIRD, Matured/completed rows LAST** (combined with the dim treatment). This 4-tier order applies to EVERY status-sorted list on every page (holdings lists, payout matrices, queues). Date-keyed views stay chronological: the returns ledger sorts by accounting month (current first), the cashflow payout queue sorts by date (current first).

## 3. Typography Rules

- **Inter** (system-ui fallback stack): every text, every theme. Tabular numerals (`font-variant-numeric: tabular-nums`) on all money and ISIN strings.
- Scale:
  - **Display 28/36 semibold**: dashboard headline figures (total invested).
  - **H1 22/30 semibold**: page titles.
  - **H2 16/24 semibold**: section/card titles.
  - **Body 15/22 regular**: primary content, table cells.
  - **Small 13/18 regular**: captions, helper text.
  - **Label 12/16 medium, +0.03em, uppercase**: card labels, table column headers, chips.
- Weights: 400 / 500 / 600 only. Line height >=1.45 for body.

## 4. Component Stylings (role-based, theme-agnostic)

- **Buttons** (one family only): min-height 48px, radius 10px, padding 12px 20px, label 15 medium.
  - Primary: accent fill, on-accent label; hover accent-hover; pressed 5% ink tint + `scale(0.99)`. Secondary: surface-alt fill, ink label. Outline: 1px hairline + ink label. Destructive: due-fg outline; filled variant for confirm steps. Text: accent-text label, no border. Disabled: 40% opacity accent/surface-alt.
- **Cards**: surface fill, 1px hairline `#CFD7E2`, radius 12px, padding 20px, shadow `0 1px 2px rgba(24,33,44,0.06)` (flat Nordic look — depth from hairlines, not heavy shadows).
- **Stat cards**: Label 12 uppercase mist, value 28/36 semibold tabular, sub-line 13 slate.
- **Data table**: sticky header row on surface-alt, 48px rows, hairline row separators, first column = human-readable company name + ISIN subline, numeric columns right-aligned tabular, row actions as 48px icon buttons right-aligned, hover tint = surface-alt. Below 640px the table becomes a stacked card list — no horizontal scrolling at any breakpoint.
- **Status chips**: pill radius 999, fg/bg pairs from section 2, icon + text label, interactive chips and buttons render at least 48px tall (48px wide for icon-only) with >=8px gaps (RD-09; audit F-TRKA-01 fix).
- **Inputs & selects**: 52px height, 1px hairline border, radius 10px, 16px text (no mobile zoom), label above field, error text 13 due-fg below field with icon; focus switches border to accent + focus ring.
- **Dialogs & sheets**: centered card radius 16px on surface-high over scrim, 24px padding, primary action right. Bottom sheet variant on mobile. Destructive dialogs restate the consequence in plain language.
- **Empty states**: centered icon, one-line plain-language message, one primary action.
- **Tooltips/guide**: 13/18 on ink-inverse surface (dark themes: near-white surface with ink text; light themes: ink surface with white text), radius 8px.
- **Tab sections (locked 4-window model, developer 2026-11-30)**: the Dashboard page carries a **two-tab pair at the top level — "Dashboard" | "Returns History" — shown on the Dashboard root only** (48px tabs in a surface-alt container, active = accent fill `#28595B` + white label, inactive = slate; default = Dashboard). The Returns History screens carry the **sub-tab pair "Ledger" | "Cashflow"** in the same segmented style (default = Ledger). Window 01 keeps the dashboard content (KPI pair, filter chips, On-going summary bar, holding cards); Ledger = monthly consolidated rows (NO company names); Cashflow = Cashflow Rhythm + month chips + per-month payout detail (companies by design); window 04 = Holding Detail. No empty placeholder regions anywhere.
- **Print statement**: stays ink-on-white in every theme (print target); reuses the same semantic status hues darkened for paper, no shadows.

## 5. Layout Principles

> **Static layout LOCKED (2026-11-24): `frontend/confirmed/app_frame/` is the single chrome source of truth** — top bar 56px (brand left; sync → bell → avatar right), search in content only, 5-item bottom nav (Dashboard/Portfolio/Watchlist/Goals/More), FAB 56px `#2456E6` right:16/bottom:104, no page titles in the bar, Android-only. Every page inherits this frame unchanged (contract: `app_frame_manifest.csv`); page designs fill ONLY the dynamic zone. Per-page chrome aligns to the frame one page at a time.

- **Grid**: 4px base / 8px rhythm. Page padding 16px (mobile) / 24px (>=768). Card gap 16px. Section spacing 24px.
- **Breakpoints**: fluid 360 / 768 / 1280 / 1920. Content max-width 1200px centered at 1920. Stat grid: 1 column at 360, 2 at 768, 3 at 1280. Detail pages: two-column (facts + actions) at >=1024, stacked below.
- **Touch/accessibility**: all targets >=48x48px, gaps >=8px, visible focus ring on all interactives, status never color-only, body text >=4.5:1 contrast (7:1 target), no horizontal scroll at 360 — in every theme.
- **Density**: ledger-dense tables stay on desktop; mobile gets summary-first cards with progressive disclosure (details on tap).

## 6. Navigation Model (RD-10)

One coherent model on both platforms:
- **Five primary destinations**: Dashboard (`/`), Portfolio (`/portfolio`), Watchlist (`/watch`), Goals (`/goals`), More.
- **Compact (<768px)**: fixed bottom tab bar with the 5 destinations (48px targets, active = accent icon + label). "More" opens a bottom sheet listing secondary destinations: Alerts, Settings, About, Feedback.
- **Regular (>=768px)**: persistent left sidebar rail (240px) with the same 5 primary + a Secondary group (Alerts, Settings, About, Feedback). Collapsible to icons. No horizontally scrolling link strip on mobile — the sidebar drawer is removed from <768 entirely.
- **Topbar**: page title left; right actions: search (opens overlay + full `/search` page), alerts bell with dropdown, help. **No appearance switcher** — one theme only (Q12). Privacy toggle ("Hide amounts") stays in the overflow sheet.
- Global overlays (guide, why-bonds, confirm, update popup, consent popup) keep one shared dialog pattern and follow the active theme's surface/scrim tokens.

## 7. Platform Notes (web + Android)

- The Android app is a WebView shell over this same responsive UI: one design serves both; no separate Android-only components.
- Respect `env(safe-area-inset-*)` for bottom tabs under gesture bars; keep 48px targets; visible pressed states for touch.
- Android back button closes top overlay first (existing behavior preserved).
- The A4 monthly print statement keeps its dedicated print token set (ink-on-white) — redesigned to the same status palette but print-optimized.

## 8. Stitch Generation Notes

- **Atmosphere keywords (only render)**: Nordic Mist Light — airy mist canvas `#EFF2F5`, white card surface `#FFFFFF`, hairline `#CFD7E2`, deep-teal accent `#28595B` (fill for active tabs/buttons/FAB, on `#FFFFFF` labels), ink `#18212C`, tabular numerals, 8px grid, flat surfaces, calm minimal ledger.
- **Component prompts**: 48px accent-filled primary buttons with 10px radius; white cards radius 12 with 1px hairline `#CFD7E2` and 20px padding; sticky-header tables with 48px rows and right-aligned tabular numerals; pill status chips pairing color + text (`Paid` `#28614E`/`#E6F4EA`, `Due` `#8C5409`/`#FEF3D6`, `Danger` `#9C3B44`/`#FCE8E6`, `Scheduled` `#28595B`/`#E4E9EF`, `Matured` `#525F70`/`#EFF2F5`); 52px inputs with labels above; bottom tab bar with 5 labeled destinations on mobile.
- **Per-screen content**: see `evidence/screen_inventory.md` for the screen list; every redesigned screen keeps the same fields and actions as the existing screen (zero functionality change).

## 9. As-Built Notes (D12 self-review + D13 theme round)

Recorded after the compare rounds against the generated screens (see `evidence/self_review_d12.md`, `evidence/self_review_d13.md`):

- **Type**: Inter ships via the screens' embedded Tailwind config. The first generation pass wrapped the stack in extra quotes (`"\"Inter, system-ui, sans-serif\""`) — an invalid single family name that rendered as the browser serif default on 26 of 32 screens. Fixed on every affected screen in the D12 round; all screens now render Inter.
- **D12 as-built primary blue (superseded by D13, retired by Q12)**: the v1 screens bound `primary: #003dc1` with `primary-container: #2456e6` as hover — the D13 theme round replaced the baked palette with theme tokens, and the Q12 ruling (2026-11-30) settled the system on **Nordic Mist Light only** (§2). The D12/D13 shade notes are historical.
- **Radius**: as-built scale is 2/4/8/12px (`rounded`/`lg`/`xl`/`full`) — buttons 8px, cards 12px, dialogs 12–16px. §4's 10px button radius is approximated by the 8px token; visually consistent everywhere.
- **Grid cells**: desktop payment-matrix cells sit below the 48px target (a pointer-first surface); the mobile transformation replaces the matrix with stacked full-width cards carrying 48px actions, per §4.
- **Theme switcher**: none — Q12 fixed one theme (Nordic Mist Light); static screens and code both render only it.
