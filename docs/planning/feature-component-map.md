# Feature-Component Map (FCM) — Level 3A

Living document · whole app · updated in place (ADR-003) · 2026-11-29
Feature → the components it is built from. Every FEAT ID resolves in `feature-inventory.md`; every component resolves in `component-inventory.md`.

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

Dashboard · Portfolio · Settings · Alerts · Search · CSV Export · About — map rows appear once the page's FI/CI checkpoint passes.

Map coverage: 47 watchlist + 36 goals = **83 / 83 allocated features mapped**. Reverse coverage: every watchlist (36) and goals (21) page component is cited by ≥1 row; CI rows not cited here are app-wide elements outside these two pages (E18 Toggle, E19 Divider, E21 Tooltip, E22 Avatar-in-shell) or legacy element rows superseded by page components (E3–E7 → G1–G7/G10 equivalents) plus E14 (intentionally unused on watchlist, CP4 no-rail). Note: E14 Progress Rail is intentionally unused on watchlist (CP4: locked board renders no rail) — it stays in CI as a shared element with no watchlist FCM row.

**Collection verification (2026-11-29):** all 83 Feature names verbatim vs `planning/feature-inventory.md` (37 names synced this pass); every component citation resolves to a `planning/component-inventory.md` row by ID with the CI canonical name (component fragments synced this pass); sources = watchlist CP4 designs + goals traceability, re-checked against the verified FI/CI.
