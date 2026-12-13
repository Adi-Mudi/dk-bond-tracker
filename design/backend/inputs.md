# Backend design inputs

Low-level design. Version `1.0.0+first-inputs`.

The backend is designed from these locked documents only. Nothing is taken from `legacy/` (reference only).

| # | Input | File | What the backend takes from it |
|---|---|---|---|
| 1 | Product requirements | `docs/requirements/dk_bond_tracker_global_prd_20261130.json` | 256 requirements in 11 areas; DS-01..06 data-source rules |
| 2 | Requirements traceability | `docs/requirements/dk_bond_tracker_global_rtm_20261130.json` | 256 requirements, each with its test case (TC-…) |
| 3 | Feature list | `docs/planning/feature-inventory.html` | 226 features by page (FEAT-001 … FEAT-230) |
| 4 | Glossary | `docs/planning/glossary.csv` | Names used in code and design (Data Source, Sync, Fetch Run, Repository, Gateway, …) |
| 5 | API contract | `contracts/openapi.yaml` v0.2.9 | 41 paths, 50 operations, 12 tags; `LoopbackNonce` security; shared errors |
| 6 | Shared conventions | `contracts/shared-conventions.json` | Problem shape, 7 error codes, money in minor units, Idempotency-Key, cursor pagination |
| 7 | Database (locked) | `design/db/` (physical, triggers, views, pragmas) | 17 tables, 60 triggers, WAL, `busy_timeout` 5000, `foreign_keys` ON |
| 8 | Table access | `design/db/coverage/crud-matrix.csv`, `role-access.csv` | Which feature reads or writes which table; actors: owner, engine jobs, install |
| 9 | Folder layout | `tools/structure/structure.json` | `backend/src/features/<feature>/`, `backend/src/shared/`, `backend/tests/` mirrors features |
| 10 | Overview design | `backend_design_overview.html` and `.drawio` | C4 container and component views; three layers |

## Data-source rules carried into the design (PRD)

- **DS-01**: exactly 11 Data Sources: NSDL, CDSL, NSE, BSE, CRISIL, Acuité, ICRA, CARE, India Ratings, RBI, SEBI.
- **DS-02**: SEBI SCORES and SmartODR are excluded (sign-in services).
- **DS-03**: merge order NSDL 1 · CDSL 2 · NSE 3 · BSE 4 · CRISIL 5 · Acuité 6 · ICRA 7 · CARE 8 · India Ratings 9 · RBI 10 · SEBI 11.
- **DS-04**: refresh times per kind of fact (static facts 7–30 days, ratings 24 h–7 days, regulatory RSS 1–6 hours, liquidity daily or on demand); backoff with jitter; obey Retry-After; never retry 401/404/418.
- **DS-05**: obey robots.txt; token-bucket rate limit; 60-second cooldown; no fetch on app start.
- **DS-06**: every fetched value keeps the name of the source it came from.

## Known gap

The contract does not yet describe DS-01..06 behaviour (it only returns `502 fetchFailed`). The design follows the PRD; the contract needs a later update.
