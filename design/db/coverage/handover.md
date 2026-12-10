# Hand-over list — decided in Requirements Coverage, built or proved later (S4-12.7)

Each item was decided here; the target subtab (or lane) builds or proves it. Status is updated when the target closes it.

| # | Item decided here | Source | Target subtab / lane | Proof expected | Status |
|---|---|---|---|---|---|
| H1 | Goal re-activation (achieved/archived → active) refused by the service, not a trigger | `state-models.md` §3 | Back End (engine service) | engine test: refusal | open — backend lane |
| H2 | Fetch run and job run: no backward transition (service-only) | `state-models.md` §5–§6 | Back End (engine fetch / midnight job) | engine test | open — backend lane |
| H3 | Feedback outbox: sent → pending refused (service-only) | `state-models.md` §7 | Back End (engine outbox) | engine test | open — backend lane |
| H4 | 7 engine-side rules C-SCHED, C-STATUS, C-GOAL, C-TOTALS, C-CREDITDAY, X-MERGE, X-MIDNIGHT | `business-rules.csv` | Back End + Verification | executable `TC-*` acceptance tests | open by phase — backend build |
| H5 | 68 calculated contract fields are computed at read time with the formulas in `data-requirements-inventory.csv` (column `derived`) | `definitions.py` FORMULA, DBC-31 | Back End (engine read models) | contract tests per field | open — backend lane |
| H6 | Role access: owner via the app, engine jobs, install (`role-access.csv`, built from `crud-matrix.csv`) | `role-access.csv`, `governance/access-roles.md` | Security Design + Back End authorisation | access test: UI never opens the file; engine is the only writer | open — backend / security |
| H7 | Request fields that are not stored (59 `FM-op-*` rows: filters, paging, Idempotency-Key headers, OAuth values) | `field-mapping.csv` | Back End (validation) | contract tests; OAuth values only in the Android Keystore (SEC-15) | open — backend lane |
| H8 | GAP-CK2-02 waiver: contract requires company/name that can be empty after an offline save | `gap-log.csv` | Contract owner | contract change or waiver renewal before 2027-01-09 | waived until 2027-01-09 |
| H9 | Data-level acceptance tests for the app (beyond the all SQLite tests (98 on 2026-12-11)) | `requirement-extraction.csv` `TC-*` ids | Verification | test run at build step 8 | open by phase |
| H10 | Every future model commit names its requirement or gap ids | `coverage-report.md` (model versions table) | Logical / Physical / Migrations | commit messages from now on | active rule |
