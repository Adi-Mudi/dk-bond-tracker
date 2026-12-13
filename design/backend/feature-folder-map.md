# Feature-folder map

Low-level design. Version `1.0.0+first-feature-folder-map`.

Each feature gets one folder under `backend/src/features/` (closed list, `tools/structure/structure.json`), with the same three layers inside. Tests mirror it under `backend/tests/features/<feature>/`.

Inside every feature folder: `controller.py` (communication), `service.py` (service), `repository.py` (database), `schemas.py` (contract models). Gateways live in `backend/src/shared/gateways/` because several features share them.

| Folder | Contract tag | API calls | Page features (feature list) | Tables (C R U D) |
|---|---|---|---|---|
| `backend/src/features/dashboard/` | dashboard | 1 | 31 (Dashboard) | app_settings R, alert R, fetch_run CR, bond_instrument RU, source_snapshot C, holding R, monthly_payment R, issuer_company R |
| `backend/src/features/watchlist/` | watchlist | 10 | 42 (Watchlist) | alert RU, data_source R, issuer_company CRU, bond_instrument CRU, fetch_run CR, source_snapshot CR, instrument_change CR, bond_position CRUD, watchlist_entry CRUD, holding CR, change_log CRD, monthly_payment CR, goal CR |
| `backend/src/features/portfolio/` | portfolio | 12 | 36 (Portfolio) | app_settings R, alert R, fetch_run CR, holding CR, monthly_payment RUD, bond_instrument RU, source_snapshot C, instrument_change C, issuer_company R |
| `backend/src/features/goals/` | goals | 5 | 36 (Goals) | goal CRU, app_settings R, alert R, fetch_run CR, bond_position R, holding R, monthly_payment R, bond_instrument U, source_snapshot C |
| `backend/src/features/alerts/` | alerts | 5 | 16 (Alerts) | app_settings R, alert RU, fetch_run R, holding R |
| `backend/src/features/search/` | search | 1 | 19 (Search) | app_settings R, alert R, fetch_run CR, goal R, bond_position CR, holding R, issuer_company CRU, bond_instrument CRU, monthly_payment R, data_source R, watchlist_entry C, source_snapshot C, change_log C, instrument_change C |
| `backend/src/features/settings/` | settings | 5 | 19 (Settings) | app_settings RU, alert D |
| `backend/src/features/about/` | about | 3 | 13 (About) | app_settings R, alert R, fetch_run R, update_check RU |
| `backend/src/features/sync/` | sync | 2 | — (engine) | fetch_run CRU, source_snapshot C, bond_instrument RU, app_settings R |
| `backend/src/features/oauth/` | oauth | 3 | — (engine) | app_settings RU |
| `backend/src/features/feedback/` | feedback | 2 | — (engine) | feedback_outbox CRU |
| `backend/src/shared/health/` | system | 1 | — (engine) | — |

## Shared folders

| Folder | Holds |
|---|---|
| `backend/src/shared/config/` | Settings loading (port, data folder, timeouts) |
| `backend/src/shared/logging/` | JSON log lines (see `errors-and-logs.md`) |
| `backend/src/shared/health/` | `GET /health` |
| `backend/src/shared/metrics/` | Counters for requests, fetches and jobs |
| `backend/src/shared/` (middleware) | Request ID, Nonce guard, Idempotency-Key, Schema check, Response mapper, Job scheduler |
| `backend/src/shared/` (data) | Connection, DB writer, Transaction (unit of work) |
| `backend/src/shared/gateways/` | Source gateways (one per Data Source), Fetch policy, Google, GitHub Releases, Feedback desk gateways |

## Features not owned by one page

- App shell, Essentials and App frame features (14) are front-end; their backend needs are covered by the shared middleware, `sync` and `health`.
- `sync`, `oauth` and `feedback` have no page of their own; they serve Settings, About and the app bar.

Total: 226 features on the list; 50 API calls; 17 tables.