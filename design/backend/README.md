# Backend design

Back End design, rebuilt from scratch on 2026-12-13 (developer order). The earlier backend design files were derived from the legacy code and were removed; they remain in git history (last present at `e6a4108c`) for reference only.

## Current design

- `backend_design_overview.html` — version `1.3.0+arrows-routed-without-overlap`. Two always-animated cards (no tabs): 1) the whole system, with the engine outlined as its three layers (communication → service → repository; calls go down, results come up); every arrow has its own edge point and lane, an arrowhead, and crosses no box (checked: 41 + 46 arrows, 0 crossings, 0 shared lines), 2) the engine in three layers with every part; coloured dots run continuously along every flow (app requests, market data, alerts, account/updates/feedback). Earlier version 1.0.0 had these sections:
  1. Eagle view: where data comes from and goes (owner, app, engine, SQLite, Keystore, 11 market sources, Google, GitHub Releases, feedback desk).
  2. Three layers: communication (controllers, scheduler), service (business rules), repository (data access + gateways).
  3. Deep dive: one request through every engine part (write, ISIN fetch, refused rule).
  4. Features: each of the 12 contract features, its API calls and the tables it touches.
  5. Background jobs, 6. Data sources and merge order, 7. Shared rules, 8. Folder plan.

## Inputs (locked)

- Requirements: `docs/requirements/dk_bond_tracker_global_prd_20261130.json` (256) and its RTM.
- Contract: `contracts/openapi.yaml` v0.2.9 (41 paths, 50 operations, 12 features).
- Database: `design/db/` final design (17 tables, 60 triggers); page-to-table map `design/db/coverage/crud-matrix.csv`.
- Acceptance gate: `tools/checklists/design/06_back-end.json` (11 sections, 999 checkpoints).
