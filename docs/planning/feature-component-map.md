# Feature-Component Map (FCM) — Level 3A

Living document · whole app · updated in place (ADR-003) · 2026-11-30
Feature → the components it is built from. Every FEAT ID resolves in `feature-inventory.html`; every component resolves in `component-inventory.html`.

## Watchlist (FEAT-001 – FEAT-047)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-001 | A1 | Top app bar | E1 Top App Bar · E15 IconButton · E20 Badge |
| FEAT-002 | A2 | Sticky tabs (ADD FORM \| LEDGER) | KIT33 Segmented control (tabs) |
| FEAT-003 | A3 | Stat strip (WATCHING + ALERTS) | E4 Stat cell / strip |
| FEAT-004 | A4 | Bottom navigation (5 tabs) | E2 Bottom Nav |
| FEAT-005 | A5 | FAB + (page-specific) | FAB FAB + (create) |
| FEAT-006 | B1 | Rating Watch alert card | KIT27 Rating Watch alert card · KIT19 Severity chip · E11 Banner · E8 Buttons |
| FEAT-007 | B2 | Alert actions (Read / Dismiss) | E8 Buttons (Read Advisory / Dismiss) |
| FEAT-008 | C1 | Hidden-on-open form | KIT33 Segmented control (tabs) · FAB FAB + (create) |
| FEAT-009 | C2 | ISIN lookup + Fetch | E9 Text Input · W5 Fetch States ×4 · E8 Buttons |
| FEAT-010 | C3 | Fetch states ×4 | W5 Fetch States ×4 · E11 Banner |
| FEAT-011 | C4 | Duplicate-ISIN error banner | E11 Banner · E9 Text Input |
| FEAT-012 | C5 | Identity fields (auto + locked ISIN) | W15 Locked ISIN chip · E9 Text Input · W6 Auto/You-Enter Chips |
| FEAT-013 | C6 | Economics fields (auto / you enter) | W6 Auto/You-Enter Chips · E9 Text Input |
| FEAT-014 | C7 | Terms fields (auto) | E9 Text Input (read-only) · W6 Auto/You-Enter Chips |
| FEAT-015 | C8 | Interest Credit Day | E9 Text Input (readonly AUTO) · W6 Auto/You-Enter Chips |
| FEAT-016 | C9 | Default History (COMING SOON) | W7 COMING SOON chip · E9 Text Input |
| FEAT-017 | C10 | Secured NCD + helper | E16 Checkbox (Secured NCD) |
| FEAT-018 | C11 | Target fields (user) | E9 Text Input (targets) |
| FEAT-019 | C12 | Value per unit math | KIT9 Computed read-out |
| FEAT-020 | C13 | Broker typeahead | E9 Text Input (autocomplete) · W13 Suggestion chips |
| FEAT-021 | C14 | Source Note + Save + chips | E9 Text Input (Source Note) · E8 Buttons · E11 Banner |
| FEAT-022 | D1 | Company-first merged card | W1 Company Card · E13 Status Pill |
| FEAT-023 | D2 | 4-tier status pill | E13 Status Pill (4-tier) |
| FEAT-024 | D3 | Header invested + counts | W1 Company Card (header counts) |
| FEAT-025 | D4 | [HELD] rows | W2 Nested Row (HELD/WATCH) (kind=held) |
| FEAT-026 | D5 | [WATCH] rows (Move + Details) | W2 Nested Row (HELD/WATCH) (kind=watch) · E8 Buttons · W12 Detail Header (E1 back-variant, opens on Details) |
| FEAT-027 | D6 | Multi-broker compare card | W3 Multi-Broker Compare + Radio · E17 Radio · W8 Best Yield chip · E8 Buttons |
| FEAT-028 | D7 | Buy-step line | KIT31 Callout note |
| FEAT-029 | D8 | Browse NSDL Depository List | E8 Buttons (Browse NSDL) |
| FEAT-030 | E1 | Conversion form (4 inputs) | W9 Move Top Context Card · E9 Text Input |
| FEAT-031 | E2 | Link to Goal | E9 Text Input (goal select) · E8 Buttons |
| FEAT-032 | E3 | Update-goals detour | E8 Buttons · E9 Text Input (entry preservation) |
| FEAT-033 | E4 | Confirm Move + broker note | E8 Buttons · KIT31 Callout note (broker record note) |
| FEAT-034 | F1 | 4-step buried delete | W12 Detail Header (chain start) · E10 Overflow menu ⋮ · KIT36 Guarded remove dialog · W4 Hold-2s Confirm |
| FEAT-035 | F2 | Overflow bottom-sheet actions | E10 Overflow menu ⋮ · E8 Buttons |
| FEAT-036 | F3 | Type-ISIN + hold-2s guard | KIT36 Guarded remove dialog · W4 Hold-2s Confirm · E9 Text Input |
| FEAT-037 | F4 | Guarded note (held never deleted) | KIT31 Callout note |
| FEAT-038 | G1 | First-open defaults (LEDGER, zeros) | KIT33 Segmented control (tabs) · E4 Stat cell / strip |
| FEAT-039 | G2 | Empty state + Add first bond CTA | E12 Empty State · E8 Buttons |
| FEAT-040 | G3 | FAB page semantics | FAB FAB + (create) |
| FEAT-041 | H1 | Ledger skeleton loading | W10 Ledger Skeleton |
| FEAT-042 | H2 | Error/offline + Retry (save/move/load) | E11 Banner · E8 Buttons |
| FEAT-043 | H3 | Scroll-to-top (TOP button) | W14 Scroll-to-top (TOP) |
| FEAT-044 | H4 | Load More (>100 rows) | W11 Load More · E8 Buttons |
| FEAT-045 | H5 | List ordering (4-tier sort) | E13 Status Pill (ordering) |
| FEAT-046 | H6 | Back/Cancel with entry preservation | E1 Top App Bar (back) · W12 Detail Header · E9 Text Input (entries kept) |
| FEAT-047 | H7 | Manual sync / refresh | E1 Top App Bar · E15 IconButton |

## Goals (FEAT-048 – FEAT-083)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-048 | G01 | Bottom-nav destination | E2 Bottom Nav |
| FEAT-049 | G02 | GOALS / FORM segmented tabs | G1 GOALS/FORM tabs |
| FEAT-050 | G03 | FAB + (create) | FAB + (create) (reused kit) · E8 Buttons |
| FEAT-051 | G04 | App bar | E1 Top App Bar |
| FEAT-052 | G05 | Empty-first state | E12 Empty State · E8 Buttons · G1 GOALS/FORM tabs |
| FEAT-053 | G06 | Goal detail navigation | G2 Goal Card · G6 Detail/Form Top Bar |
| FEAT-054 | G07 | Goal card | G2 Goal Card · E13 Status Pill · E14 Progress Rail · E8 Buttons (Details btn) |
| FEAT-055 | G08 | Months signal (one only) | G3 Months Signal (inside G2) |
| FEAT-056 | G09 | Status pill (4-tier) | E13 Status Pill |
| FEAT-057 | G10 | Progress rail | E14 Progress Rail |
| FEAT-058 | G11 | Pace line | G2 Goal Card (pace row) |
| FEAT-059 | G12 | Skeleton loading | G2 Goal Card (skeleton variant) |
| FEAT-060 | G13 | Four inputs only | G5 Create Form · E9 Text Input ×4 |
| FEAT-061 | G14 | Auto total months | G4 Auto Readout Card |
| FEAT-062 | G15 | Auto target amount | G4 Auto Readout Card |
| FEAT-063 | G16 | Save goal | E8 Buttons (primary) · E9 Text Input (validation) |
| FEAT-064 | G17 | Overflow menu | E10 Overflow menu ⋮ · G6 Detail/Form Top Bar (⋮ trigger) |
| FEAT-065 | G18 | Saved so far + rail | G7 Saved-so-Far card · E14 Progress Rail |
| FEAT-066 | G19 | Month-wise derivation rows | G8 Derivation Table |
| FEAT-067 | G20 | Auto invested column | G8 Derivation Table (→ INVESTED col) |
| FEAT-068 | G21 | Auto returns column | G8 Derivation Table (→ RETURNS col) |
| FEAT-069 | G22 | Linked bonds (with links) | G9 Linked Bonds card · G10 Linked Bond Row (→) |
| FEAT-070 | G23 | Archive only lifecycle | E10 Overflow menu ⋮ (menu items) |
| FEAT-071 | G24 | Auto tracking source (rule) | G8 Derivation Table + G9 Linked Bonds card (render path) |
| FEAT-072 | G25 | Monthly → target exclusivity (rule) | G5 Create Form + G4 Auto Readout Card |
| FEAT-073 | G26 | Psychology rules (rule) | G2 Goal Card/G3 Months Signal cards · G7 Saved-so-Far card · G8 Derivation Table (totals-only) |
| FEAT-074 | G27 | Edit goal | E10 Overflow menu ⋮ · G5 Create Form (prefilled) · E9 Text Input ×4 |
| FEAT-075 | G28 | Detail missed-signal banner | E11 Banner · G3 Months Signal |
| FEAT-076 | G29 | Back navigation (form & detail) | E1 Top App Bar (shell nav) |
| FEAT-077 | G30 | Static accent totals row | G8 Derivation Table (tfoot variant) |
| FEAT-078 | G31 | Error / offline / save-failure + retry | E11 Banner · E8 Buttons (retry btn) |
| FEAT-079 | G32 | Empty linked-bonds state | G9 Linked Bonds card (empty variant) · E12 Empty State |
| FEAT-080 | G33 | Manual sync / refresh | E1 Top App Bar (sync icon) · G2 Goal Card (skeleton) |
| FEAT-081 | G34 | List ordering (status sort) | G2 Goal Card (list query) |
| FEAT-082 | G35 | Scroll-to-top | G11 Scroll-to-top |
| FEAT-083 | G36 | Archived / Completed visibility | G2 Goal Card (list query) |

## Pages pending map (Q11 queue)

About — map rows appear once the page's FI/CI checkpoint passes. Dashboard DONE (31 rows FEAT-120…150) · Settings DONE (19 rows FEAT-151…169) · Alerts DONE (16 rows FEAT-170…185) · Search DONE (19 rows FEAT-186…204) · Portfolio DONE (CP1+CP2, 36 rows FEAT-084…119) above. CSV Export REMOVED (no-export ruling 2026-11-30).


## Portfolio (FEAT-084 – FEAT-119)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-084 | PF-A1 | Top app bar | E1 Top App Bar · E15 IconButton · E20 Badge |
| FEAT-085 | PF-A2 | HOLDINGS \| PAYOUT DETAILS tabs | KIT33 Segmented control |
| FEAT-086 | PF-A3 | Bottom nav + FAB + board scroll buttons | E2 Bottom Nav · FAB + (board TOP/BOTTOM chrome) |
| FEAT-087 | PF-A4 | Manual sync | E1 Top App Bar (sync) · E15 IconButton · E11 Banner |
| FEAT-088 | PF-H1 | Filter chips + Showing caption | F1 Filter chips row · F2 Holdings toolbar · E12 Empty State |
| FEAT-089 | PF-H2 | Holding card anatomy | F3 Holding card · E13 Status Pill |
| FEAT-090 | PF-H3 | Payout-block label logic | F4 Payout block (NEXT/MISSED/LAST) |
| FEAT-091 | PF-H4 | Status pills (4 states) | E13 Status Pill |
| FEAT-092 | PF-H5 | Card row order + date format | F3 Holding card · F4 Payout block |
| FEAT-093 | PF-H6 | Row tap → Bond Detail | F3 Holding card · E1 Top App Bar (back) |
| FEAT-094 | PF-H7 | Locked roster (8 cards) | F3 Holding card (roster) |
| FEAT-095 | PF-P1 | Cashflow matrix + CY selector | F5 Cashflow matrix |
| FEAT-096 | PF-P2 | Matrix cell states | F6 Matrix cell |
| FEAT-097 | PF-P3 | TOTAL INFLOW row | F7 TOTAL INFLOW row |
| FEAT-098 | PF-P4 | Cell tap → Payment Edit | F6 Matrix cell · F13 Payment Edit sheet · F8 Cell-selected banner |
| FEAT-099 | PF-P5 | Current-month-first columns | F5 Cashflow matrix |
| FEAT-100 | PF-D1 | Push-nav to Bond Detail | E1 Top App Bar (back) |
| FEAT-101 | PF-D2 | Returns overview | F9 Returns overview card |
| FEAT-102 | PF-D3 | Rating audit | F10 Rating audit line |
| FEAT-103 | PF-D4 | Instrument facts + refresh | F11 Instrument facts card · E8 Button (Refresh) |
| FEAT-104 | PF-D5 | Payments mini-ledger | F12 Payments mini-ledger |
| FEAT-105 | PF-E1 | Sheet open + cycle context | F13 Payment Edit sheet · F8 Cell-selected banner |
| FEAT-106 | PF-E2 | Amount input | F14 Amount input + auto-match · E9 Text Input |
| FEAT-107 | PF-E3 | TDS toggle (interest only) | E18 Toggle · F16 Breakdown equation |
| FEAT-108 | PF-E4 | Payment type select | F15 Payment type select |
| FEAT-109 | PF-E5 | Breakdown equation | F16 Breakdown equation |
| FEAT-110 | PF-E6 | Credit date | F17 Credit date row |
| FEAT-111 | PF-E7 | Remarks chips (required) | F18 Remarks chips + note |
| FEAT-112 | PF-E8 | Confirm & Save / Cancel | F19 Action bar · E8 Button · E11 Banner |
| FEAT-113 | PF-E9 | Exit handling | F20 Exit remarks block · E9 Text Input |
| FEAT-114 | PF-X1 | Depository fetch interface | E11 Banner · E8 Button (Retry) |
| FEAT-115 | PF-X2 | Repository write path | repository write (no UI component) |
| FEAT-116 | PF-X3 | Response time ≤1s | F13 Payment Edit sheet · F19 Action bar |
| FEAT-117 | PF-X4 | ₹ / date / grouping rules | data formatting rules (no UI component) |
| FEAT-118 | PF-X5 | Local-first + no double-post | E11 Banner · F19 Action bar (submit lock) |
| FEAT-119 | PF-X6 | Scope assumptions | scope note (no UI component) |

## Dashboard (FEAT-120 – FEAT-150)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-120 | DB-A1 | Top app bar | E1 Top App Bar · E15 IconButton · E20 Badge · E22 Avatar |
| FEAT-121 | DB-A2 | Two top tabs (Dashboard \| Returns History) | KIT33 Segmented control (tabs) |
| FEAT-122 | DB-A3 | Bottom nav (5 tabs) + FAB | E2 Bottom Nav · FAB + (create) |
| FEAT-123 | DB-A4 | Manual sync | E1 Top App Bar · E15 IconButton |
| FEAT-124 | DB-O1 | KPI pair (Outstanding + Next Payout) | D1 KPI Stat Card ×2 |
| FEAT-125 | DB-O2 | Status filter chips with counts | D2 Status Filter Chip (count) · E13 Status Pill |
| FEAT-126 | DB-O3 | On-going summary bar | D3 On-going Summary Bar |
| FEAT-127 | DB-O4 | Holding card anatomy | D4 Holding Card (overview) · E13 Status Pill |
| FEAT-128 | DB-O5 | 4-tier status pill states | E13 Status Pill (4-tier) |
| FEAT-129 | DB-O6 | Status priority ordering | D4 Holding Card (overview) · E13 Status Pill (ordering) |
| FEAT-130 | DB-O7 | Card tap → Holding Detail | D4 Holding Card (overview) · in-page navigation (no new component) |
| FEAT-131 | DB-R1 | Ledger \| Cashflow sub-tabs | KIT33 Segmented control (tabs) |
| FEAT-132 | DB-R2 | Returns KPI pair (Total Received + TDS Deducted) | D1 KPI Stat Card ×2 |
| FEAT-133 | DB-R3 | FY ledger header + Filter (no export — NO-EXPORT ruling) | D5 Section Header + actions · E8 Buttons |
| FEAT-134 | DB-R4 | Monthly consolidated ledger row (no company names) | D6 Ledger Month Row |
| FEAT-135 | DB-R5 | Due/Paid month status chip | D6 Ledger Month Row · E13 Status Pill |
| FEAT-136 | DB-R6 | Chronological month ordering | D6 Ledger Month Row (list order rule) |
| FEAT-137 | DB-C1 | Cashflow Rhythm card | D7 Cashflow Rhythm Card · D1 KPI Stat Card |
| FEAT-138 | DB-C2 | Month chip selector | D8 Month Chip Selector |
| FEAT-139 | DB-C3 | Month summary row (payouts, inflow, TDS) | D9 Month Summary Row |
| FEAT-140 | DB-C4 | Payout row (date + company + status + amount) | D10 Payout Row (date chip) · E13 Status Pill |
| FEAT-141 | DB-C5 | View Complete Schedule link | E8 Buttons (link-style) |
| FEAT-142 | DB-D1 | Detail top bar (back + title + overflow) | D11 Detail Top Bar (back variant) · E15 IconButton |
| FEAT-143 | DB-D2 | Holding header (name + pill + ISIN/type/rating) | D12 Holding Detail Header · E13 Status Pill |
| FEAT-144 | DB-D3 | Detail KPI pair (Invested + Next Payout) | D1 KPI Stat Card ×2 |
| FEAT-145 | DB-D4 | Interest received section (total + last 3 months) | D13 Detail Section List |
| FEAT-146 | DB-D5 | Detail actions (View Returns History / Back to Dashboard) | D14 Detail Action Stack · E8 Buttons |
| FEAT-147 | DB-D6 | Back navigation semantics | D11 Detail Top Bar (back variant) · E8 Buttons |
| FEAT-148 | DB-X1 | Nordic Mist Light theme only | design tokens (no UI component) |
| FEAT-149 | DB-X2 | 412dp single-column layout standard | layout rule (no UI component) |
| FEAT-150 | DB-X3 | Constant card placement across windows | D1 KPI Stat Card · D4 Holding Card (placement rule) |

## Settings (FEAT-151 – FEAT-169)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-151 | ST-A1 | Top-bar hide-amounts eye (next to sync) | E15 IconButton (visibility_off, sync, notifications) · E1 Top App Bar · E20 Badge (bell count) · E22 Avatar |
| FEAT-152 | ST-A2 | Settings destination + subscreen back bars | E2 Bottom Nav · S10 Subscreen Header (back + title) |
| FEAT-153 | ST-O1 | Settings overview landing (current-value rows) | S1 Settings Overview Row · S2 Settings Group Header |
| FEAT-154 | ST-O2 | Privacy & Display group rows | S1 Settings Overview Row · S2 Settings Group Header · E20 Badge (NEW) |
| FEAT-155 | ST-O3 | Alerts + Vault + System group rows | S1 Settings Overview Row · E20 Badge (NEW / COMING SOON) |
| FEAT-156 | ST-P1 | Hide amounts on startup switch | S3 Switch Row (label + helper) · E18 Toggle |
| FEAT-157 | ST-P2 | Biometric authentication switch | S3 Switch Row (label + helper) · E18 Toggle |
| FEAT-158 | ST-P3 | App lock timeout (segmented) | S4 Segmented Option Row · KIT33 Segmented control · E20 Badge (NEW) |
| FEAT-159 | ST-P4 | System & Environment spec rows + offline badge | S5 Spec Row (read-only label/value) · S9 Info Callout |
| FEAT-160 | ST-N1 | Email alert master switch (OFF default) | S6 Master Switch Card · E18 Toggle · S9 Info Callout · E20 Badge (NEW) |
| FEAT-161 | ST-N2 | Alert preference toggles (all default ON) | S7 Alert Toggle Card · E18 Toggle |
| FEAT-162 | ST-N3 | Notification history + local-only footer | S5 Spec Row (read-only label/value) · S9 Info Callout |
| FEAT-163 | ST-D1 | Google Drive backup (connect flow, no local files) | S8 Connect Service Card (Google Drive) · E8 Buttons (Connect Google Drive) |
| FEAT-164 | ST-D2 | Auto-fetch COMING SOON (disabled controls) | S6 Master Switch Card (disabled) · E20 Badge (COMING SOON) · S9 Info Callout |
| FEAT-165 | ST-D3 | Ledger snapshot status | S5 Spec Row (read-only label/value) · S9 Info Callout |
| FEAT-166 | ST-X1 | Nordic Mist Light only (no theme picker) | design tokens (no UI component) |
| FEAT-167 | ST-X2 | No export/share formats (non-sharing ruling) | exclusion rule (no UI component) |
| FEAT-168 | ST-X3 | No factory reset (existing delete flows only) | exclusion rule (no UI component) |
| FEAT-169 | ST-X4 | Documented defaults (alerts + biometric ON, others OFF) | defaults rule (no UI component) |

## Alerts (FEAT-170 – FEAT-185)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-170 | AL-A1 | Top bar (eye + sync + bell badge + avatar) | E1 Top App Bar · E15 IconButton (visibility_off, sync, notifications) · E20 Badge (bell count) · E22 Avatar |
| FEAT-171 | AL-A2 | Bottom nav destination + detail back bar | E2 Bottom Nav · E8 Buttons (back sub-bar) |
| FEAT-172 | AL-F1 | Severity filter chips with counts | A1 Severity Filter Chip (count) |
| FEAT-173 | AL-E1 | Quiet zero state (No alerts) | E12 Empty State |
| FEAT-174 | AL-L1 | One-line severity cards | A2 One-line Alert Card |
| FEAT-175 | AL-L2 | Severity order (Danger > Mismatch > reminders) | A2 One-line Alert Card (list order rule) |
| FEAT-176 | AL-L3 | Danger-level red outline (downgrade = danger) | A2 One-line Alert Card (red 2px outline + red left bar modifier) |
| FEAT-177 | AL-L4 | Day-word timestamps | A2 One-line Alert Card (timestamp slot) |
| FEAT-178 | AL-L5 | Per-card actions (Dismiss / Open) | A2 One-line Alert Card · E8 Buttons (Dismiss / Open) |
| FEAT-179 | AL-L6 | Positive payout reminders (plain hairline) | A2 One-line Alert Card (positive variant) |
| FEAT-180 | AL-D1 | Advisory back bar (Back to Alerts) | E8 Buttons (back sub-bar below standard top bar) · E1 Top App Bar (standard, unchanged) |
| FEAT-181 | AL-D2 | Advisory card (red outline + pill + body) | A3 Advisory Detail Card · E13 Status Pill (danger red pair) |
| FEAT-182 | AL-D3 | Detail actions (Open bond / Dismiss) | A4 Detail Action Stack · E8 Buttons (primary Open bond / tonal secondary Dismiss) |
| FEAT-183 | AL-X1 | Nordic Mist Light only (no theme picker) | design tokens (no UI component) |
| FEAT-184 | AL-X2 | Rating Mismatch rename + upgrade=good/downgrade=danger | rules note (no UI component) |
| FEAT-185 | AL-X3 | No factory reset (zero destructive purge) | exclusion rule (no UI component) |

## Search (FEAT-186 – FEAT-204)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-186 | SE-A1 | Top bar (eye + sync + bell badge + avatar) | E1 Top App Bar · E15 IconButton (visibility_off, sync, notifications) · E20 Badge (bell count) · E22 Avatar |
| FEAT-187 | SE-A2 | Bottom nav + content-mounted search (app-bar invariance) | E2 Bottom Nav · E1 Top App Bar (invariant) |
| FEAT-188 | SE-F1 | Search field with clear X + Cancel | Q1 Search Field Bar · E9 Text Input · E15 IconButton (clear) · E8 Buttons (Cancel) |
| FEAT-189 | SE-F2 | Scope pills with counts | Q2 Scope Pill (count) |
| FEAT-190 | SE-E1 | No-recent zero state + helper | E12 Empty State |
| FEAT-191 | SE-E2 | Discovery Capabilities list | Q3 Discovery Capability Row |
| FEAT-192 | SE-R1 | Match status line (N matches + INDEXED) | E20 Badge (INDEXED chip) |
| FEAT-193 | SE-R2 | Grouped sections with counts | Q4 Result Group Header |
| FEAT-194 | SE-R3 | Portfolio result cards | Q5 Portfolio Result Card · E13 Status Pill (On-going, AA rating chips) |
| FEAT-195 | SE-R4 | Watchlist candidate card | Q6 Watchlist Candidate Card · E13 Status Pill (Watchlist) · E8 Buttons (View Covenants) |
| FEAT-196 | SE-R5 | Linked goals card (progress + masked yield) | Q7 Linked Goal Card · E14 Progress Rail |
| FEAT-197 | SE-R6 | Masked amounts by privacy toggle | Q5/Q6/Q7 (masked amount slot) · E11 Banner (privacy footer) |
| FEAT-198 | SE-N1 | Exact ISIN Detected + Direct Fetch badges | E20 Badge · E13 Status Pill |
| FEAT-199 | SE-N2 | ISIN result card | Q8 ISIN Direct Card · E13 Status Pill (AA CARE) |
| FEAT-200 | SE-N3 | Fetch from Depository & Add to Watchlist | Q8 ISIN Direct Card · E8 Buttons (primary) |
| FEAT-201 | SE-N4 | Zero-match block + Register New ISIN | Q9 Zero-Match Block · E8 Buttons (outline Register) |
| FEAT-202 | SE-N5 | Local-index info callout | E11 Banner (info) |
| FEAT-203 | SE-X1 | Nordic Mist Light only (no theme picker) | design tokens (no UI component) |
| FEAT-204 | SE-X2 | No factory reset (zero destructive purge) | exclusion rule (no UI component) |


## About (FEAT-205 – FEAT-217)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-205 | AB-A1 | Top bar (eye + sync + bell badge + avatar) | E1 Top App Bar · E15 IconButton (visibility_off, sync, notifications) · E20 Badge (bell count) · E22 Avatar |
| FEAT-206 | AB-A2 | Bottom nav destination (About active) | E2 Bottom Nav |
| FEAT-207 | AB-F1 | Identity block (name + version + tagline) | B1 Identity Block |
| FEAT-208 | AB-F2 | Check for updates + Update status row | E8 Buttons (Check for updates) · B4 Update Status Row |
| FEAT-209 | AB-P1 | Version header + Verified Stable pill | B2 Version Header · E13 Status Pill (Verified Stable) |
| FEAT-210 | AB-P2 | Provenance hairline rows (notes/source/feedback/license) | B3 Provenance Row · E15 IconButton (open_in_new) |
| FEAT-211 | AB-P3 | Offline-by-design footer | E11 Banner (info footer) |
| FEAT-212 | AB-U1 | Update modal trigger (only on newer version) | rules note (no UI component) |
| FEAT-213 | AB-U2 | Update modal content (version bump + release notes) | B5 Update Modal · E11 Banner (release notes body) · E15 IconButton (close) |
| FEAT-214 | AB-U3 | Update modal actions (Update now / Later / Remind) | B6 Update Modal Actions · E8 Buttons (primary/outline/link) |
| FEAT-215 | AB-X1 | Nordic Mist Light only (no theme picker) | design tokens (no UI component) |
| FEAT-216 | AB-X2 | No factory reset (zero destructive purge) | exclusion rule (no UI component) |
| FEAT-217 | AB-X3 | No export/CSV (no-export ruling) | exclusion rule (no UI component) |


## App frame (FEAT-218 – FEAT-221)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-218 | AF-A2 | Sync-first top-bar order (Sync → eye → bell → avatar) | E1 Top App Bar · E15 IconButton · FA1 Sync Status Control |
| FEAT-219 | AF-A3 | Sync last-fetched relative time (always visible) | FA1 Sync Status Control (time label slot) |
| FEAT-220 | AF-A5 | Sync failure red state (until next success) | FA1 Sync Status Control (failure variant #9C3B44) |
| FEAT-221 | AF-A7 | Nordic FAB accent #28595B (was #2456E6) | FAB + (create) |

## Design system / Essentials (FEAT-222 – FEAT-226)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-222 | ES-1 | Universal elements contract (E1–E22) | E1–E22 (the contract itself) |
| FEAT-223 | ES-2 | Shared component kit (40-type registry) | kit pointer (40-type registry) |
| FEAT-224 | ES-3 | Elements gallery specimens | elements gallery (specimen board) |
| FEAT-225 | ES-4 | Components reuse map (shared vs page-specific) | reuse map (Section A/B) |
| FEAT-226 | ES-5 | Design-system attachment (DS binding) | design-system 4248452823204668669 |


Map coverage: 47 watchlist + 36 goals + 36 portfolio + 31 dashboard + 19 settings + 16 alerts + 19 search + 13 about + 4 app-frame + 5 essentials = **226 / 226 allocated features mapped — ALL PAGES + APP FRAME + ESSENTIALS**. Reverse coverage: every watchlist (36) and goals (21) page component is cited by ≥1 row; portfolio F-family (20) + shared (12) cited via FEAT-084…119; dashboard D-family (14) + shared instances cited via FEAT-120…150; settings S-family (10) + shared instances cited via FEAT-151…169; alerts A-family (4) + shared instances cited via FEAT-170…185; search Q-family (9) + shared instances cited via FEAT-186…204; about B-family (6) + shared instances cited via FEAT-205…217; app-frame FA1 + shared cited via FEAT-218…221; essentials contract rows cited via FEAT-222…226. CI rows not cited here are app-wide elements outside these pages (E19 Divider, E21 Tooltip) plus legacy E3–E7 and E14 no-rail — see CI notes. Non-UI rows (X2/X4/X6, DB-X1…X3, ST-X1…X4, AL-X1…X3, SE-X1…X2, AB-X1…X3, AB-U1) cite repository/rules notes intentionally.

**Collection verification (2026-11-29; dashboard/settings/alerts/search added 2026-11-30; about added 2026-11-30):** all Feature names verbatim vs `planning/feature-inventory.html` (13 about names added this pass); every about component citation resolves to a `planning/component-inventory.html` row by ID with the CI canonical name; source = locked `frontend/confirmed/about/about_all_sections.html` (3 frames, RELOCK 2026-11-30) · app-frame 4 rows vs locked `frontend/confirmed/app_frame/static_layout.html` (sync status upgrade) · essentials 5 rows vs CI §1/§2 kit docs + verified FI/CI.
