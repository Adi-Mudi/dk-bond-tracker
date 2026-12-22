# ADR-0002: Stage lock states after the 2026-12-08 developer recheck

- Status: accepted
- Date: 2026-12-08
- Deciders: developer (direct order, after Chrome recheck of all 11 confirmed boards)

## Context

Following the folder-standard restructure (ADR-0001, issue #348), the developer rechecked every confirmed front-end design board in the browser and set the lock state of each work stream.

## Decision

| Stream | State | Record |
| --- | --- | --- |
| Front-end design | **LOCKED** — developer verdict "all good" on all 11 boards (app_frame, about, alerts, dashboard, essentials, goals, portfolio, search, settings, themes, watchlist) | Already recorded: `design/frontend/stitch/confirmed/INDEX.json` (9 pages `confirmed`), `STITCH_LOCK_REGISTRY.json` (18 locked screens, 0 pending). No edits made — the lane is untouched. |
| Backend design | **UNLOCKED** — open for editing | `design/backend/` holds research only; apps/backend/API design is the next stage |
| Requirements | **UNLOCKED** — open for revision | `docs/planning/` |
| Contracts | **UNLOCKED** — open for revision | `contracts/`; the SIGNED frozen artifacts (`api_style_selection.json`, `internal_api_selection.json`, `stage_selection.json`) stay byte-intact until actually revised — unlock grants permission, it is not an edit |
| Database design | Retired 2026-12-08 (ADR-0001); stage restarts from scratch | Rebuild homes: `design/db/` + `db/` |

## Consequences

- Front-end design is the fixed input for implementation; changes require a new developer order and follow the Stitch design cycle.
- Backend design, requirements and contracts may now change without a superseding decision per edit; the checker still guards structure.
- The next stage is apps/backend/API design against the unlocked contracts, then the database rebuild from scratch.
