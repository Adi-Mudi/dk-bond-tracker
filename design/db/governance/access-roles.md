# Access roles — bonds.db

| Role | Who | Access | How enforced |
|---|---|---|---|
| Engine (repository layer) | the app's local Python engine | read/write | the only code that opens the file (`contracts/layer_contract.json` 3.1) |
| Flutter UI | app front end | **none directly**; only through the engine API on `127.0.0.1` | IF-P1 transport, LoopbackNonce |
| Owner (user) | device owner | through app screens only | app lock (biometric / timeout) |
| Other apps | — | **none** | Android app sandbox, private internal storage (DBC-42) |
| Developer | — | **none to user data**; schema changes ship as new versions | no server, no telemetry of user data |
| Data roles | owner / steward / modeller / DBA | see `design/db/inputs/inputs_baseline.md` §2 | |

There are no database user accounts: SQLite has no logins. Least privilege is achieved through the sandbox plus a single process.

## Role × entity access (from Requirements Coverage)

`design/db/coverage/role-access.csv` lists C/R/U/D per role (owner via the app · engine jobs · install) for every table. It is generated FROM `crud-matrix.csv`, so the two always agree (checklist S4-4.7).

**Hand-over:** Security Design and Back End authorisation take this matrix as their input (`design/db/coverage/handover.md` H6). In this app the matrix is enforced by the engine, the only code that opens the file; the database has no logins to enforce it.
