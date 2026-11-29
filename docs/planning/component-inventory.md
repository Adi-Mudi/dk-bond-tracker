# Component Inventory (CI) — Level 2

Living document · whole app · updated in place (ADR-003) · 2026-11-29
Shared = reused on ≥2 pages (identical look/behaviour everywhere). Page-specific = built with its page.

## 1 · Universal elements (E1–E22 — design-system contract)

| ID | Element | Role |
|---|---|---|
| E1 | Top App Bar | shell — brand · sync · bell+badge · avatar · back-variant |
| E2 | Bottom Nav | shell — 5 tabs |
| E3 | GOALS/FORM tabs | goals element (see also KIT33 watchlist variant) |
| E4 | Stat cell / strip | counts readout |
| E5 | Goal card | goals |
| E6 | Rhythm row | goals |
| E7 | Check-in form | goals (removed from UI — history) |
| E8 | Button | variant prop — primary/secondary/ghost/destructive/link |
| E9 | Text Input | type prop — text/number/date/autocomplete/readonly |
| E10 | Overflow menu ⋮ | modal bottom sheet on watchlist |
| E11 | Banner | info/warning/error + Retry |
| E12 | Empty State | icon + copy + CTA |
| E13 | Status Pill | 4-tier colour+text |
| E14 | Progress Rail | 6–8px unlabelled |
| E15 | IconButton | ≥48dp + SR label |
| E16 | Checkbox | row-tappable |
| E17 | Radio | single-select group |
| E18 | Toggle | settings switch (shared) |
| E19 | Divider | 1dp rule |
| E20 | Badge | count chip >9 → 9+ |
| E21 | Tooltip | hover/focus hint (desktop-only use) |
| E22 | Avatar | circle image/initials |

## 2 · Shared kit registry

`frontend/confirmed/essentials/app_components.html` — **40-type kit + 8 page-specific (P1–P8)**, audited (Essential 16 PASS). Kit ids cited by the FCM: FAB + (kit #15), KIT33 Segmented, KIT27 Rating Watch alert card, KIT36 Guarded remove dialog, KIT19 Severity chip, KIT31 Callout note, KIT9 Computed read-out.

## 3 · Watchlist set — 36 (21 shared + 15 page-specific)

Shared on watchlist: E1 · E2 · E4 · E8 · E9 · E10 · E11 · E12 · E13 · **E14 (inventory row — NOT rendered: CP4 confirmed no rail on watchlist cards, no FCM row)** · E15 · E16 · E17 · E20 · FAB + (kit #15) · KIT33 Segmented · KIT27 Rating Watch alert card · KIT36 Guarded remove dialog · KIT19 Severity chip · KIT31 Callout note · KIT9 Computed read-out
Page-specific: W1 Company Card · W2 Nested Row (HELD/WATCH) · W3 Multi-Broker Compare · W4 Hold-2s Confirm · W5 Fetch States ×4 · W6 Auto/You-Enter chips · W7 COMING SOON chip · W8 Best Yield chip · W9 Move Context Card · W10 Ledger Skeleton · W11 Load More · W12 Detail Header (E1 variant) · W13 Suggestion chips · W14 Scroll-to-top · W15 Locked ISIN chip — source: `frontend/confirmed/watchlist/watchlist_components.html` (CP2 PASS).

## 4 · Goals set — 21 (10 shared + 11 page-specific)

Shared: E1 · E2 · FAB · E8 · E9 · E10 · E11 · E12 · E13 · E14
Page-specific: G1 GOALS/FORM tabs · G2 Goal Card · G3 Months Signal · G4 Auto Readout Card · G5 Create/Edit Form · G6 Detail/Form Top Bar · G7 Saved-so-Far card · G8 Derivation Table · G9 Linked Bonds card · G10 Linked Bond Row · G11 Scroll-to-top — source: `frontend/confirmed/goals/goals_components.html` (goals checkpoints PASS · Q14 hold).

## 5 · Pages pending component inventory (Q11 queue)

Dashboard · Portfolio · Settings · Alerts · Search · CSV Export · About — designs confirmed; inventory runs with each page's checkpoint.

Counts: watchlist 36 ✓ · goals 21 ✓ · universal 22 elements + 40-type kit ✓ · 7 pages pending.
