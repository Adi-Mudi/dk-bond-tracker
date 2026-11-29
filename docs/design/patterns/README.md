# Patterns — repeated-layout recipes

Living doc · 2026-11-29. A pattern is a RECIPE (which elements/components to combine, when, with what accessibility and resize behaviour) — not a component. It graduates to the component library only after it recurs in >1 place with the same requirements (Essential 17 promote rule).

## Pattern index (routed to sources until recipes are written here)

| Pattern | Where the recipe is proven today | Status |
|---|---|---|
| Data table / derivation table with actions & totals | Goals Derivation Table (locked base + goals_component_designs G8) | recipe pending migration |
| Form validation with inline errors + success | app_essentials § Forms (E6/E9/E14) | recipe pending |
| Onboarding / first-open sequence | Watchlist + Goals first-open (empty-state-first developer rule) | recipe pending |
| Empty states | app_essentials § Empty states (E12) | recipe pending |
| Loading states (skeleton vs spinner vs progressive) | app_essentials § Loading states (E15) + page 7Q docs | recipe pending |
| Error recovery flows (strip + Retry + entry-preservation) | app_essentials § Error recovery (E5/E12) + watchlist H2 | recipe pending |
| Buried destructive action (typed-ISIN + hold-2s guard) | Watchlist Remove flow (locked board Col 04) | recipe pending |

Each recipe, when written, carries: when to use · anatomy · states · a11y requirements · breakpoint behaviour · one Do / one Don't example (Essential 17 checklist).
