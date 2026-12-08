# Design Governance

Living doc · 2026-11-29 · condensed from Essential 16 (Component Library) + Essential 17 (Patterns & Governance) — those remain the source text; this file is the operating checklist for the docs layer.

## Ownership
- One NAMED owner per area (tokens · elements · components · patterns): shared ownership = none (`.github/CODEOWNERS` maps every docs path to @Adi-Mudi).
- A contributor must be able to tell in 5 minutes whether a contribution belongs and what it takes to land it.

## Status lifecycle (every element/component/pattern carries one)
`approved` (stable, use this) · `experimental` (in trial, may change) · `deprecated` (do not use, see migration) · `removed`.
Migration path = publish → deprecation period → removal; a component removed without a migration path breaks every screen that uses it.

## Change path
- Non-trivial change = written proposal: what / why / alternatives / migration plan. Weight to risk: token tweak ≠ breaking change.
- Token change = behaviour change → reviewed like code (contrast, layout, weight; CI per-theme contrast gate blocks failing releases).
- One source, no reconciliation: when source and mirror disagree, fix the mirror.
- Exceptions: explicit, temporary, owned — code comment + owner + removal date; intentional exceptions look deliberate.

## Drift watch (signals, not vibes)
Repeated local overrides · duplicate components solving one problem · unclear ownership · slow/absent approval paths · recurring arguments about the same exception → address the cause.

## Decision records
Significant visual/UX decisions that need a "why" → ADR series (`docs/architecture/decisions/`, numbered, supersession not rewrite). Day-to-day changes → `changelog.md`.
