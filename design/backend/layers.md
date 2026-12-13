# Backend layers

Low-level design. Version `1.0.0+first-layers`. Pictures: `backend_design_overview.html` / `.drawio`.

The Backend engine is one local Python (Flask) program on `127.0.0.1:5000`, inside the app. It has three layers. A layer calls only the layer below it; results come back up; no layer skips another.

## 1 · Communication layer: receives all work

| Part | Job |
|---|---|
| Request ID | Gives every request an ID; every log line carries it |
| Nonce guard | Checks the Loopback nonce (`X-DKBT-Nonce`); only this app may call the engine |
| Feature routes | One controller per feature; maps HTTP to one service call (`api-route-plan.md`) |
| Schema check | Validates body and query against the contract; bad input → `400 validationError` |
| Response mapper | JSON out (camelCase); errors as `application/problem+json` |
| Job scheduler | Starts timed work: Sync, Alert rules, midnight Job Run, Update Check, Feedback Outbox retry, first start |

Rule: no business rule and no SQL here.

## 2 · Service layer: business rules

One service per feature (`service-layer-plan.md`): Watchlist, Portfolio, Goals, Alerts, Search, Dashboard, Sync, Settings, About, OAuth, Feedback. Shared parts: Domain rules (TDS on interest only, goal totals, DS-03 merge, cooldowns), Transaction (unit of work), Logger.

Rules: all business rules live here; a service calls repositories for the database and gateways for the internet, never SQL or HTTP itself.

## 3 · Data access layer: repositories and gateways

| Part | Talks to | Rules |
|---|---|---|
| Connection | SQLite | Pragmas on open: `busy_timeout`=5000, `foreign_keys`=ON, WAL, `synchronous`=NORMAL, `secure_delete`=ON, `trusted_schema`=OFF |
| DB writer | SQLite | The only writer; `BEGIN IMMEDIATE`; short commits |
| Repositories | SQLite only | One per feature; SQL only; no network |
| Service gateways | Google, GitHub Releases, Feedback desk | HTTPS; opt-in; the Google gateway alone reads the token from the Android Keystore |
| Source gateways | 11 Data Sources | One per source; maps raw data to BondMaster facts with provenance |
| Fetch policy | Used by source gateways | robots.txt, token bucket, 60 s cooldown, backoff with jitter, circuit breaker |

## Transactions

- A write request = one unit of work = one transaction through the DB writer.
- A fetch never holds a transaction open while waiting on the network: fetch first, then save in one short transaction.
- Database triggers (60) enforce the table rules; the service does not repeat them.
