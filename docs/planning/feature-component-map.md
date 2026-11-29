# Feature-Component Map (FCM) — Level 3A

Living document · whole app · updated in place (ADR-003) · 2026-11-29
Feature → the components it is built from. Every FEAT ID resolves in `feature-inventory.md`; every component resolves in `component-inventory.md`.

## Watchlist (FEAT-001 – FEAT-047)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-001 | A1 | Top app bar | E1 Top App Bar · E15 IconButton · E20 Badge |
| FEAT-002 | A2 | Sticky tabs | KIT33 Segmented control |
| FEAT-003 | A3 | Stat strip | E4 Stat strip |
| FEAT-004 | A4 | Bottom navigation | E2 Bottom Nav |
| FEAT-005 | A5 | FAB + | FAB + |
| FEAT-006 | B1 | Rating Watch card | KIT27 Rating Watch card · KIT19 Severity chip · E11 Banner · E8 Button |
| FEAT-007 | B2 | Alert actions | E8 Button (Read Advisory / Dismiss) |
| FEAT-008 | C1 | Hidden-on-open form | KIT33 Segmented · FAB + |
| FEAT-009 | C2 | ISIN lookup + Fetch | E9 Text Input · W5 Fetch States · E8 Button |
| FEAT-010 | C3 | Fetch states ×4 | W5 Fetch States ×4 · E11 Banner |
| FEAT-011 | C4 | Duplicate-ISIN banner | E11 Banner · E9 Text Input |
| FEAT-012 | C5 | Identity fields | W15 Locked ISIN chip · E9 Text Input · W6 Auto/You-Enter chips |
| FEAT-013 | C6 | Economics fields | W6 chips · E9 Text Input |
| FEAT-014 | C7 | Terms fields | E9 Text Input (read-only) · W6 chips |
| FEAT-015 | C8 | Interest Credit Day | E9 Text Input (readonly AUTO) · W6 chips |
| FEAT-016 | C9 | Default History | W7 COMING SOON chip · E9 Text Input |
| FEAT-017 | C10 | Secured NCD | E16 Checkbox (Secured NCD) |
| FEAT-018 | C11 | Target fields | E9 Text Input (targets) |
| FEAT-019 | C12 | Value per unit math | KIT9 Computed read-out |
| FEAT-020 | C13 | Broker typeahead | E9 Text Input (autocomplete) · W13 Suggestion chips |
| FEAT-021 | C14 | Source Note + Save | E9 Text Input (Source Note) · E8 Save · E11 Banner |
| FEAT-022 | D1 | Company-first card | W1 Company Card · E13 Status Pill |
| FEAT-023 | D2 | 4-tier status pill | E13 Status Pill (4-tier) |
| FEAT-024 | D3 | Header counts | W1 Company Card (header counts) |
| FEAT-025 | D4 | [HELD] rows | W2 Nested Row (kind=held) |
| FEAT-026 | D5 | [WATCH] rows | W2 Nested Row (kind=watch) · E8 Button · W12 Detail Header (E1 back-variant, opens on Details) |
| FEAT-027 | D6 | Multi-broker compare card | W3 Multi-Broker Compare · E17 Radio · W8 Best Yield chip · E8 Select |
| FEAT-028 | D7 | Buy-step line | KIT31 Callout note |
| FEAT-029 | D8 | Browse NSDL list | E8 Button (Browse NSDL) |
| FEAT-030 | E1 | Conversion form | W9 Move Context Card · E9 Text Input |
| FEAT-031 | E2 | Link to Goal | E9 Text Input (goal select) · E8 Button |
| FEAT-032 | E3 | Update-goals detour | E8 Button · E9 (entry preservation) |
| FEAT-033 | E4 | Confirm Move | E8 Confirm · KIT31 Callout (broker record note) |
| FEAT-034 | F1 | 4-step buried delete | W12 Detail Header (chain start) · E10 Overflow sheet · KIT36 Guarded dialog · W4 Hold-2s |
| FEAT-035 | F2 | Bottom sheet actions | E10 Overflow sheet · E8 Button |
| FEAT-036 | F3 | Type-ISIN guard | KIT36 Guarded dialog · W4 Hold-2s · E9 Text Input |
| FEAT-037 | F4 | Guarded note | KIT31 Callout note |
| FEAT-038 | G1 | First-open behavior | KIT33 Segmented · E4 Stat strip |
| FEAT-039 | G2 | Empty state | E12 Empty State · E8 Button |
| FEAT-040 | G3 | FAB page semantics | FAB + |
| FEAT-041 | H1 | Ledger skeleton loading | W10 Ledger Skeleton |
| FEAT-042 | H2 | Error/offline + Retry | E11 Banner · E8 Retry |
| FEAT-043 | H3 | Scroll-to-top (TOP) | W14 Scroll-to-top |
| FEAT-044 | H4 | Load More | W11 Load More · E8 Button |
| FEAT-045 | H5 | List ordering (4-tier) | E13 Status Pill (ordering) |
| FEAT-046 | H6 | Back/Cancel entry preservation | E1 (back) · W12 Detail Header · E9 (entries kept) |
| FEAT-047 | H7 | Manual sync / refresh | E1 sync · E15 IconButton |

## Goals (FEAT-048 – FEAT-083)

| FEAT | Legacy | Feature | Components |
|---|---|---|---|
| FEAT-048 | G01 | Bottom-nav destination | E2 Bottom Nav |
| FEAT-049 | G02 | GOALS/FORM tabs | G1 Tabs |
| FEAT-050 | G03 | FAB + (create) | FAB kit E8 Button |
| FEAT-051 | G04 | App bar | E1 Top App Bar |
| FEAT-052 | G05 | Empty-first state | E12 Empty State E8 Button G1 Tabs |
| FEAT-053 | G06 | Goal detail navigation | G2 Goal Card G6 Detail App Bar |
| FEAT-054 | G07 | Goal card | G2 Goal Card E13 Pill E14 Rail E8 Details btn |
| FEAT-055 | G08 | Months signal (one only) | G3 Months Signal (inside G2) |
| FEAT-056 | G09 | Status pill (4-tier) | E13 Status Pill |
| FEAT-057 | G10 | Progress rail | E14 Progress Rail |
| FEAT-058 | G11 | Pace line | G2 Goal Card (pace row) |
| FEAT-059 | G12 | Skeleton loading | G2 skeleton variant |
| FEAT-060 | G13 | Four inputs only | G5 Create Form E9 Text Input ×4 |
| FEAT-061 | G14 | Auto total months | G4 Auto Readout |
| FEAT-062 | G15 | Auto target amount | G4 Auto Readout |
| FEAT-063 | G16 | Save goal | E8 primary btn E9 validation |
| FEAT-064 | G17 | Overflow menu (Edit/Archive) | E10 Overflow menu G6 ⋮ trigger |
| FEAT-065 | G18 | Saved so far + rail | G7 Saved card E14 Rail |
| FEAT-066 | G19 | Derivation table (5-col + static accent totals row) | G8 Derivation Table |
| FEAT-067 | G20 | Auto invested column | G8 → INVESTED col |
| FEAT-068 | G21 | Auto returns column | G8 → RETURNS col |
| FEAT-069 | G22 | Linked bonds (tappable, interest totals) | G9 Linked card G10 Bond Row → |
| FEAT-070 | G23 | Archive-only lifecycle | E10 menu items |
| FEAT-071 | G24 | Auto tracking source | G8 + G9 (render path) |
| FEAT-072 | G25 | Monthly → target exclusivity (rule) | G5 Form + G4 Readout |
| FEAT-073 | G26 | Psychology rules (rule) | G2/G3 cards G7 saved G8 totals-only |
| FEAT-074 | G27 | Edit goal | E10 menu G5 Create Form (prefilled) E9 ×4 |
| FEAT-075 | G28 | Detail missed-signal banner | E11 Banner G3 Months Signal |
| FEAT-076 | G29 | Back navigation (form &amp; detail) | shell nav E1 |
| FEAT-077 | G30 | Static accent totals row | G8 tfoot variant |
| FEAT-078 | G31 | Error / offline / save-failure + retry | E11 Banner E8 retry btn |
| FEAT-079 | G32 | Empty linked-bonds state | G9 empty variant E12 |
| FEAT-080 | G33 | Manual sync / refresh | E1 sync icon G2 skeleton |
| FEAT-081 | G34 | List ordering (status sort) | G2 list query |
| FEAT-082 | G35 | Scroll-to-top | G11 Scroll-to-top |
| FEAT-083 | G36 | Archived / Completed visibility | G2 list query |

## Pages pending map (Q11 queue)

Dashboard · Portfolio · Settings · Alerts · Search · CSV Export · About — map rows appear once the page's FI/CI checkpoint passes.

Map coverage: 47 watchlist + 36 goals = **83 / 83 allocated features mapped**. Note: E14 Progress Rail is intentionally unused on watchlist (CP4: locked board renders no rail) — it stays in CI as a shared element with no watchlist FCM row.
