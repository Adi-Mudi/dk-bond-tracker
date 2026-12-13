# Backend design

Back End design, rebuilt from scratch on 2026-12-13 (developer order). The earlier backend design files were derived from the legacy code and were removed; they remain in git history (last present at `e6a4108c`) for reference only.

## Current design

- `backend_design_overview.html` — version `1.7.0+c4-model-notation`. Drawn in C4 model notation (the industry convention for software architecture diagrams): card 1 = C4 level 2 container diagram (Person, Containers, External systems in grey, boundaries, numbered one-way relationships with labels and technology in a key); card 2 = C4 level 3 component diagram of the Backend engine. Animation kept: filled dots = request, hollow dots = answer. Earlier: `1.6.0+repositories-and-gateways-glossary-names`. Our project backend (not a generic one). Two always-animated cards (no tabs): 1) outline of the whole system, engine shown as three layers — communication, service, data access; data access is split into Repositories (database only) and Gateways (internet only: Data Sources, Google, GitHub, Feedback desk), per the Android data-layer guide and Fowler's Gateway pattern; ONE two-way arrow per connection (9 arrows; filled dots out, hollow dots back); 2) every part in detail, each arrow in its own lane (46 arrows, 0 crossings, 0 shared lines). Names follow docs/planning/glossary.csv (backend terms added there), 2) the engine in three layers with every part; coloured dots run continuously along every flow (app requests, market data, alerts, account/updates/feedback). Earlier version 1.0.0 had these sections:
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

Draw.io form: `backend_design_overview.drawio` (developer request 2026-12-13): the same design as editable C4 diagrams, page 1 = C4 level 2 container diagram, page 2 = C4 level 3 component diagram; arrows animate in draw.io (flow animation). Open it in draw.io Desktop. Generated from the HTML's own boxes and checked arrow routes (55 arrows, every one attached to its boxes), so both forms match.

## Low-level design (structure checkpoint 5.3, IEEE 1016)

| File | Version | Contents |
|---|---|---|
| `inputs.md` | `1.0.0+first-inputs` | The 10 locked inputs and the DS-01..06 rules |
| `layers.md` | `1.0.0+first-layers` | Every part of the three layers, its job and its rules; transactions |
| `feature-folder-map.md` | `1.0.0+first-feature-folder-map` | 11 feature folders + shared folders; API calls, page features and tables per folder |
| `errors-and-logs.md` | `1.0.0+first-errors-and-logs` | The one Problem shape, the 7 error codes, how errors travel, log fields and what is never logged |
| `api-route-plan.md` | `1.0.0+first-route-plan` | All 50 operations, one section per feature: checks, service function, gateway, answers (generated from the contract) |
| `service-layer-plan.md` | `1.0.0+first-service-plan` | One section per service: functions, repositories (tables), gateways, timed work; engine jobs |
