# Database inputs baseline v1.0 — DK Bond Tracker (Path B)

- **Status: BASELINED, signed** (§20). Date 2026-12-10. Changes only through change control (§12); a change makes v1.1.
- Purpose: the one record of everything the database design received and rests on. Checklist `tools/checklists/design/05_database.json` › S3 Inputs · Path B. The working notes of the entry stage are in `design/db/logical/L0_entry_gate.md`. This file consolidates them and adds what was missing.
- Ids: inputs are `IN-…` (§3), fields are `FR-…` (`design/db/coverage/field_register.csv`), requirements are `DBC-…` (IN-01).

> **Output line (S3-12.1):** Database inputs — path: **B (with requirements)**, entities: **17 tables in 4 subject areas (bond reference · investor positions · notifications · system)**, top queries: **Q1–Q12 (§7)**, scale: **single user, ≤ 500 bonds in use / 10k ledger rows (NFR-CAP-001), 12.2 MB at 10-year heavy use** (plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031), together 48.6 MB), compliance: **no PHI, no PCI; one optional email address (owner's own); DPDP-Act personal-use exemption; GDPR principles applied by design; DPIA not required** — recorded and sourced.

## 1. Path choice (S3-1.1, 1.2, 1.4, 2.24 · S1-3.2)
- **Path B chosen** on 2026-12-09, at the start of the L0 gate. **Path A (direct database) was not used**, and its page is not ticked.
- Reason (Path B triggers):
  - the requirements phase already ran: global PRD, page PSRS, NFR, Security Plan and Domain Model exist (§3);
  - the work is **contract-bound**: the signed OpenAPI contract v0.2.9 forbids guessing fields.
- Path fit was checked against the checklist comparison table:
  - requirements approved: yes (§20);
  - canonical sequence (requirements → design): yes.
- **Fallback rule:** if the requirements baseline is withdrawn or proves too thin, the switch to Path A is recorded here with the date and reason. The Path A Input Gate is then completed before design continues. No switch has happened.

## 2. Stakeholders and data roles (S3-2.22 · S1-3.1)

| Stakeholder group | Who | Note |
|---|---|---|
| Business | Developer (product owner and the only user) | decides scope and rules |
| Engineering | Developer; db-claude lane (Claude, data modeller); backend lane (engine); frontend lane | |
| Analytics | **n/a**: no reporting store, no analytics copy (Security Plan erasure_map: "no analytics copies") | |
| Compliance | Developer (self-assessed; no external compliance officer) | §9 |

| Data role | Holder | Decides |
|---|---|---|
| Data owner | **Developer** | approves requirements, the inputs baseline, the freeze, the merge, and the retention rules |
| Data steward | **Developer** | value lists and reference data (the 17 data sources, enums), data-quality targets (§15) |
| Data modeller | **db-claude lane (Claude)**, under the owner's approval | the model, keys, types and rules; proposes, never self-approves |
| DBA | **n/a as a person**: on-device SQLite has no server. DBA duties are automated: `tools/db-changelog/migrate.py` (versioned, atomic upgrades), startup `quick_check` / `foreign_key_check`, pragmas (P5) | the owner approves every new schema version |

## 3. Input artifact register (S3-2.15, 2.10, 2.1–2.8 · S3-11.9)

| Id | Input | Version · date | Status | Location |
|---|---|---|---|---|
| IN-01 | Database requirements (DBC-01..44, H1..H4) | v1.6 · 2026-12-10 | **approved** (§20) | `docs/planning/db_claude_core_rules_psrs_20261209.json` |
| IN-02 | Global PRD | v1.1 · 2026-11-30 | draft; page rules superseded where DBC says so (IN-01 `supersedes_items`) | `docs/planning/dk_bond_tracker_global_prd_20261130.json` |
| IN-03 | Global RTM | v1.1 · 2026-11-30 | draft | `docs/planning/dk_bond_tracker_global_rtm_20261130.json` |
| IN-04 | Page requirements: watchlist, portfolio, dashboard, goals, alerts, settings, about, search, app_frame, essentials, isin_autofetch, isin_lookup_forms | dated in file names (2026-11-12 … 2026-11-30) | baseline for screens | `docs/planning/*_psrs_*.json` |
| IN-05 | Contract: OpenAPI + 14 schemas + shared conventions | **v0.2.9** · signed 2026-12-03 | frozen | `contracts/openapi.yaml`, `contracts/schemas/`, `contracts/shared-conventions.json` |
| IN-06 | API style + stage selection | v1.0.0 · 2026-12-03 | frozen, signed | `contracts/api_style_selection.json`, `contracts/stage_selection.json` |
| IN-07 | Non-functional requirements (NFR) | v1.0.6 · signed pack NFR-P4 2026-12-05 | approved | `legacy/pre-professional/docs/planning/dk_bond_tracker_nfr_v1.json` (reference only) |
| IN-08 | Security Plan | v1.1.0 · 2026-12-06 | approved | `legacy/pre-professional/docs/planning/dk_bond_tracker_security_plan_v1.json` (reference only) |
| IN-09 | Domain Model | v1.1.0 · approved for DB input 2026-12-06 | approved for this use | `design/architecture/dk_bond_tracker_domain_model_v1.json` |
| IN-10 | Glossary (requirements) / business glossary (DB) | `docs/planning/glossary.csv` and `glossary.json` **v0.2.8** — current versions in git (`git log -1 -- <file>`); v0.2.8 added property terms (checklist batch 5) | DB glossary approved with conceptual freeze `v0.2.3-db-claude-conceptual` | `docs/planning/glossary.csv`, `design/db/conceptual/glossary.json` |
| IN-11 | Locked front end (18 locked screens, Nordic Mist) | registry as of 2026-12-10 | locked | `design/frontend/stitch/confirmed/`, `design/frontend/stitch/confirmed/STITCH_LOCK_REGISTRY.json` |
| IN-12 | Developer rulings (session 2026-12-09/10) | recorded in IN-01 and L0 (`L0_entry_gate.md` @ commit `8810845d` 2026-12-10) | approved | `design/db/logical/L0_entry_gate.md`, IN-01 changelog |
| IN-CON-* | One input per contract schema (14) | as IN-05 | | `design/db/coverage/coverage_tracker.csv` |

Domain Model (2.1), feature data needs (2.2), NFR (2.3), security flags (2.4), glossary (2.7) and user roles (2.8) are all received through IN-02 … IN-10. The user role is a single actor, the device owner (IN-09, IN-08 ROPA).

## 4. Requirements quality screen (S3-2.12, 3.1)
- **Per requirement (ISO/IEC/IEEE 29148):** each of the 48 items in IN-01 was checked.
  - **Singular:** one SHALL per item.
  - **Unambiguous:** ambiguities were settled by developer rulings D1–D5 (L0 §1).
  - **Feasible:** proven by the physical build; all tests pass (98 on 2026-12-11).
  - **Verifiable:** each item has given/when/then acceptance criteria, a check method and a test case.
  - Result: **48 / 48 pass**. Failures found earlier were returned to requirements and fixed (IN-01 changelog v1.1–v1.5, L5 G1–G4, L6).
- **Whole set:**
  - **Complete:** all 50 contract operations are covered (L5 §2).
  - **Consistent:** conflicts with older page rules are listed in `supersedes_items`.
  - **Feasible** and **comprehensible:** plain-language texts, with a glossary.
  - **Validatable:** a test case binding per item.
  - Result: **pass**.

## 5. Priority, scope and dependencies (S3-2.16, 2.17, 2.18, 2.6, 2.11)
- **Priority (MoSCoW):**
  - **Must** = DBC-01..44 (MVP).
  - **Won't (this release)** = DBC-H1..H4 (coming soon / v1.1).
  - Schema build order follows dependencies: reference → master → transactions → history → system (P6 build order; checklist references 0–7).
- **Out of scope (the database will NOT store or answer):**
  - multi-user data or tenants;
  - a server database;
  - data export (ST-D1);
  - OAuth tokens or lock secrets (Android Keystore only);
  - an analytics or reporting copy;
  - automatic fetch or automatic watchlist deletion (DBC-11/12, H2/H3);
  - tax computation;
  - other investors' data.
- **Assumptions:**
  - the engine's SQLite is ≥ 3.37 (checked at start);
  - one engine process is the only writer (NFR-CAP-002);
  - the device clock gives the local date ("today" rule, P4 §3);
  - bonds are held in whole units (DBC-33).
- **Dependencies:**
  - the 17 public data websites (read-only);
  - Google Drive (backup, user-owned);
  - Android Keystore and file-based encryption;
  - contract v0.2.9.
- **Parallel rule** (AGENTS.md Q11, single track):
  - one track works at a time;
  - requirements for a next increment are prepared only when the owner opens that track.
  - Hand-off points: DB → backend (engine duties list), contract flags → contract owner, front-end flags → frontend lane (IN-01).
- **Pending backlog (arrival):** see §17.

## 6. Change control (S3-2.13)
1. **Request:** a developer ruling or an audit finding.
2. **Schema impact:** noted in the stage record (L/P files or this file).
3. **New baseline:** IN-01 or this file gets a new version, with a changelog row.
4. **Change:** made in DrawDB MCP, then re-export, regenerate (`build_changelog.py`, `gen_docs.py`), test, and tag.
- **Decider:** the Developer (data owner), within 2 working days (normally the same session).
- After a release, a schema change is a new `db/on-device/vNNN/` folder (ADR-0005).

## 7. Workload (S3-2.19, 4.3, 6.1–6.5 · S3-11.1)
- **Workload class: OLTP.** It is a local, single-user transactional store: many small reads and few small writes. There is no analytics or streaming workload. Sources: IN-06 ("ledger + engine + goals + SQLite"), NFR-CAP-002 (single writer + WAL).
- **Who reads and writes:** only the engine's repository layer (`contracts/layer_contract.json` 3.1). The Flutter UI never opens the file.
- **Ratio:**
  - **read-heavy, about 20 : 1** (estimate: every screen open reads, and writes happen only on user actions and fetches);
  - **peak** = one fetch (11 snapshot rows + 1 merge) or one Move (schedule rows ≤ 12 × tenure years, one transaction);
  - **average** = a few writes per day.
- **Latency targets:**
  - warm screen open ≤ 2.0 s p95 (NFR-PERF-001);
  - ≤ 3.0 s p95 at maximum volume (NFR-CAP-001);
  - cold open ≤ 3.5 s (NFR-PERF-004).
  - Measured query times are ≤ 0.03 ms once indexed (P3).
- **Throughput:** no separate target for a single user; the latency targets govern.
- **Consistency:** every user action is one transaction (L4 transactions). Readers never block the writer (WAL).

**Access-pattern matrix** (one row per read/write path; frequency is per user per day, estimated):

| # | Operation (contract) | Input | Reads / writes | Output | Predicates · order · paging · expected rows | Frequency | Latency |
|---|---|---|---|---|---|---|---|
| Q1 | createBond, lookupIsin (company check) | ISIN, name | R issuer_company, v_bond_position | duplicate? | `normalised_name =` / issuer code · 0–1 row | few | ≤ 2 s screen |
| Q2 | getCashflowMatrix | year | R monthly_payment | 12 × holdings cells | `payout_month BETWEEN` · ≤ 3,000 rows | daily | ≤ 2 s |
| Q3 | getDashboard, getPayoutSchedule | from-month | R monthly_payment (unpaid) | next payouts | `recorded_at IS NULL AND payout_month >=` · ORDER BY month · LIMIT 20 | many | ≤ 2 s |
| Q4 | getDashboard (returns ledger) | — | R monthly_payment (paid) | sums per month | GROUP BY month · ≤ 120 groups | many | ≤ 2 s |
| Q5 | getPayments | position | R monthly_payment | rows of one holding | `holding_id =` · ORDER BY month · ≤ 120 | several | ≤ 2 s |
| Q6 | getAlerts | cleared-at | R alert | feed | `dismissed_at IS NULL AND raised_at >` · ORDER BY raised_at DESC · LIMIT 50 | many | ≤ 2 s |
| Q7 | midnight purge | retention days | D alert | count | `raised_at <` · bulk | 1 | background |
| Q8 | getBondHistory | position | R change_log, instrument_change | history | `bond_position_id =` · ORDER BY time · ≤ 100 | few | ≤ 2 s |
| Q9 | lookupIsin | ISIN | R bond_instrument | 0–1 bond | `isin =` | few | ≤ 2 s |
| Q10 | getSyncState | — | R fetch_run | last run | ORDER BY started_at DESC · LIMIT 1 | every screen | ≤ 2 s |
| Q11 | getGoalDetail | goal | R bond_position | linked positions | `goal_id =` · ≤ 50 | few | ≤ 2 s |
| Q12 | getBonds | — | R bond_position, watchlist_entry | watchlist | `moved_at IS NULL` · ≤ 500 | many | ≤ 2 s |
| W1 | createBond | form | W bond_position, watchlist_entry, change_log (+ issuer_company, bond_instrument) | id | 1 transaction | few | ≤ 2 s |
| W2 | moveBond | purchase | W holding, monthly_payment × N, watchlist_entry, change_log | holding | 1 transaction | rare | ≤ 2 s |
| W3 | createPayment, updatePayment | sheet | W monthly_payment (+ deletes after early exit) | payment | 1 transaction | monthly | ≤ 2 s |
| W4 | fetch (refresh, ISIN entry) | ISIN | W fetch_run, source_snapshot × 11, bond_instrument, instrument_change | facts | 1 merge transaction | few | network-bound |
| W5 | Remove | ISIN typed + hold | D change_log, watchlist_entry, bond_position | — | 1 transaction + WAL checkpoint | rare | ≤ 2 s |
| W6 | midnight job | date | D source_snapshot, alert; W job_run | rows purged | once per date | 1 | background |
| W7 | updatePrefs, alerts, goals, feedback, update check | form | W app_settings, alert, goal, feedback_outbox, update_check | row | 1 transaction | few | ≤ 2 s |

All 50 operations with their tables are listed in L5 §2 and the CRUD owner of every table in L5 §3.

**Retry and idempotency (S3-6.5):**

| Write path | What makes a retry safe |
|---|---|
| HTTP | `Idempotency-Key` header (`contracts/shared-conventions.json`) |
| createBond | B1 refuses a second active position for the company, so a retried save cannot duplicate |
| Move | holding PK = position, so a second Move is refused; payment rows are UNIQUE (holding, month) |
| Fetch | each attempt is its own `fetch_run`; snapshot PK is (run, bond, source); a merge with unchanged values writes no change rows |
| Feedback | `idempotency_key` UNIQUE |
| Midnight job | UNIQUE (job_type, run_on) |
| Alerts | UNIQUE (type, holding, month) |

## 8. Volume, growth and retention (S3-4.2, 7.1, 7.2, 3.4)

| Entity / table | Fresh install | 1 year (typical, estimate) | 10 years heavy (measured, P3/P5) | Kept |
|---|---|---|---|---|
| data_source | 11 | 11 | 11 | permanent (DBC-15) |
| issuer_company, bond_instrument | 0 | ~50 | 400 | while on the Watchlist or in the Portfolio; only looked up 24 hours (DBC-32, CR-041) |
| bond_position / watchlist_entry | 0 | ~40 | 400 | until Remove (watching) / permanent once held (DBC-22/23) |
| holding | 0 | ~25 | 250 | permanent (DBC-23) |
| monthly_payment | 0 | ~300 | 30,000 | permanent (later unrecorded rows deleted after early exit, DBC-38) |
| change_log | 0 | ~2,000 | 20,000 | with its position |
| instrument_change | 0 | ~200 | ~2,000 | with its bond (append-only, DBC-32) |
| alert | 0 | ~540 | 5,400 | `notification_retention_days` 1–365, or never (DBC-36) |
| source_snapshot | 0 | ≤ 11 × fetches of one day | same | **1 day** (DBC-14) |
| fetch_run, job_run | 0 | ~500 / 365 | ~5,000 / 3,650 | permanent, small (DBC-14) |
| goal | 0 | ~5 | 20 | permanent (archive only) |
| app_settings, update_check | 1 / 1 | 1 / 1 | 1 / 1 | permanent |
| feedback_outbox | 0 | few | few | until sent |
| **File size** | 308 KB | ~1.5 MB | **12.2 MB** | plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031), together 48.6 MB |

- **Query recency** (S3-7.2):
  - screens read the current month ± 12 months (schedule, matrix, alerts);
  - history screens read all rows of one position.
- **Legal minimums: none** (IN-08 ROPA 2026-12-06, `legal_minimums=NONE`). The data belongs to one person for personal use.
  - Indian income-tax record keeping is the user's own responsibility; the app keeps holdings and payments permanently anyway.
- Retention per class with its basis is in `design/db/governance/retention-and-erasure.md`.

## 9. Compliance, privacy and classification (S3-2.4, 4.5, 8.1, 8.2, 10.1–10.6)
- **PHI: none. PCI: none** (no card data; bank-credit amounts only).
- **Personal data:**
  - the owner's optional email address (`app_settings.email_address`) and optional feedback text (`feedback_outbox.message_body`), both classified **confidential**;
  - everything else is the owner's own financial records (internal) or public market data.
  - Correction to IN-08 "pii: none collected": the email address is personal data. It is optional, the owner's own, and used only to send the owner's alerts.
- **Law:** the user and the device are in India.
  - The Digital Personal Data Protection Act 2023 does not apply to personal data processed by an individual for a personal or domestic purpose (s. 3(c)(i)). The app is a personal tool, the developer never receives the data, and there is no server.
  - GDPR principles (minimisation, storage limitation, by design, Art. 5/25) are applied as good practice (IN-08).
- **Purpose and lawful basis** (S3-10.1):

| Data set | Purpose | Basis |
|---|---|---|
| Positions, payments, goals | personal finance tracking | the owner's own use |
| Email | alert delivery | the owner's consent, by entering it |
| Feedback text | support | consent, by pressing Send |
| Drive backup | recovery | consent (OAuth) |

  Nothing else is collected.
- **DPIA: not required.** There are no special-category data, no monitoring, no profiling, a single user, on-device processing, and no transfer to the developer. Decided by the Developer (data owner) on 2026-12-10 (§20).
- **Residency and transfers** (S3-10.2):
  - the data lives on the owner's phone;
  - the backup goes to the owner's own Google Drive, in the Google account's region; it is encrypted on the device before upload (DBC-44), so its content is not readable by Google;
  - the app makes no other transfer;
  - the market sites are read only.
- **Tenant and security scope:** one device = one user = one file. The isolation boundary is the Android app sandbox (DBC-42). Confidential columns are marked in `design/db/governance/classification.csv`.
- **Audit requirement:** "who changed what" must be queryable for positions, through `change_log` (actor, field, old/new, time; kept with its position, DBC-24), and for official facts, through `instrument_change` (source, field, old/new; kept with its bond, DBC-32).
- **Classification per entity:** `design/db/governance/classification.csv`, refined per column there.
- **Data-subject rights** (S3-10.5):

| Right | How it is met |
|---|---|
| Access | every stored value is visible in the app |
| Rectification | by product rule, entered values are fill-once (DBC-24); a wrong watchlist entry is removed and re-entered; holdings are permanent (DBC-23), a deliberate owner ruling |
| Erasure | Remove (no trace, DBC-22/43; with the last entry also the facts, ratings and history of the bond, DBC-32); a safety copy of a database update can hold the bond for at most 30 days (DBC-49); uninstall / clear data deletes the file; the owner deletes the Drive backup |
| Portability | **not offered in MVP**: no export (ST-D1, owner ruling); the backup file is the only copy-out |

- **Disposal methods** (S3-10.6, NIST SP 800-88):

| Data | Method |
|---|---|
| Rows | SQL DELETE with `secure_delete = ON` + WAL checkpoint TRUNCATE (**clear**) |
| Whole file | delete on uninstall / clear data; Android file-based encryption gives a **cryptographic erase** on device reset |
| Drive backup | encrypted, so deleting it or its key is a **cryptographic erase** |

## 10. Technical inputs (S3-9.1–9.3, 11.5, 11.6)
- **Engine:** SQLite ≥ 3.37, STRICT tables (P0; Select tab). **Source systems:** the 12 data websites (fetch, read-only) and the retired legacy `bonds.db` (its code is reference only; the owner's data in it is imported at the first start after the update: DC-018, `design/db/operations/legacy-import.md`; corrected 2026-12-20, the earlier text said no data migration).
- **Freshness:** official facts are as fresh as the last manual fetch, and their age is shown (`last_fetched_at`, top bar).
- **Cost:** the app has **no running cost**. There is no server, and storage is ≤ 48.6 MB on the device (12.2 MB plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031)) plus the owner's own Drive.
- **Languages and time:** English UI. Text is stored as UTF-8, because company names may contain non-ASCII. The user's time zone is India, Asia/Kolkata (IST): dates are shown as DD-MM-YYYY, instants are stored in UTC epoch-ms, dates as YYYY-MM-DD (DBC-19), and "today" is the device-local date.
- **Offline and on-device:** **yes.** All data lives on the device, the app works offline after the first fetch (NFR-PERF-002), and nothing syncs back (the only off-device copy is the backup). Conflict rule: **none needed** (single writer, single device). Owner: the Developer.

## 11. System of record, reference data and quality (S3-11.2, 11.3, 5.4)
- **This database is the system of record for the owner's data:** positions, holdings, payments, goals, alerts, settings and the change log.
- **It is a kept copy of external reference data:** `bond_instrument` and `issuer_company` facts, whose systems of record are the depositories, exchanges and rating agencies. The merged copy is kept while the bond is on the Watchlist or in the Portfolio (DBC-32, CR-041), with the winning source recorded per field (`field_sources`).
- **Code standards:** ISIN = ISO 6166 (issuer code = characters 4–7); dates = ISO 8601; currency = INR only (ISO 4217; single currency, not stored). Country and language lists are not needed. The value lists are the contract enums (DBC-20).
- **Quality expectations** (ISO/IEC 25012; rules in `design/db/governance/quality-rules.md`):

| Characteristic | Expectation |
|---|---|
| Accuracy | official facts only from fetch, highest-priority source wins (BR11), disagreeing rating kept (DBC-41) |
| Completeness | user-required values NOT NULL; official facts may be empty until a fetch (DBC-39) |
| Consistency | 100 % of rows pass CHECK, keys and triggers (enforced, tested) |
| Currentness | age always shown; manual refresh |

## 12. Inputs coverage (S3-11.4, 11.9–11.15 · S3-5.x)
- **Coverage tracker:** `design/db/coverage/coverage_tracker.csv` (71 inputs → tables → C/L/P → status → owner → date; 67 / 71 = 94.4 % at batch 1).
- **Field register:** `design/db/coverage/field_register.csv` (all 188 contract fields → column / derived / constant).
- **Coverage %:** `design/db/coverage/README.md` (reported at every gate from now on).
- **Data dictionary:** `design/db/dictionary.md` (205 columns, each with a definition, type and owner).
- Entities, lifecycle, ownership, single home per fact, and the delete policy are in `design/db/conceptual/conceptual_design.md` (§3–§7) and L4.
- **Merged inputs:** page designs become subject areas A–D in one master ERD; name clashes are settled through the glossary (C-stage records).

## 13. Data risks (S3-11.8)

| # | Risk | Likelihood | Impact | Control | Owner |
|---|---|---|---|---|---|
| R1 | Loss: phone lost or broken | medium | high | encrypted Drive backup; backup age shown (NFR-REL-004) | Developer |
| R2 | Leak: lost unlocked phone, or backup file exposed | low | high | private storage + device encryption + app lock + encrypted backup (DBC-42/44) | Developer |
| R3 | Wrong data: sources disagree, or a site changes format | medium | medium | priority rank, per-field source, dissenting rating, manual refresh, history | Developer |
| R4 | Upgrade failure | low | high | atomic per-version migration, refuse newer/foreign/damaged, links checked before commit (P7) | Developer |
| R5 | Growth surprise | low | low | 12.2 MB at 10 years heavy, plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031), together 48.6 MB; incremental vacuum; raw data 1 day | Developer |
| R6 | Wrong user entry (fill-once, no edit) | medium | medium | guarded flows, change log, Remove for watching entries | Developer |
| R7 | Device SQLite too old | low | high | engine refuses SQLite < 3.37 with a clear error | Developer |

## 14. Backup, recovery and availability (S3-7.4, 11.7)

| Measure | Target | Source |
|---|---|---|
| **RPO** | committed local writes: **zero loss** on crash (NFR-REL-001); off-device: **the last successful Drive backup**, its age shown | NFR-REL-004 |
| **RTO** | restart ≤ **10 s** (NFR-REL-005); full restore ≤ **5 min** for ≤ 10k ledger rows (NFR-REL-007) | |
| **Availability SLO** | **100 %** clean local database start after abnormal exit (NFR-REL-006). There is no server uptime target: the database is a local file, available whenever the app runs | |

The details are in P5 §6 and `design/db/operations/backup-and-restore.md`.

## 15. Data quality targets
See §11 and `design/db/governance/quality-rules.md`.

## 16. Partitioning (S3-7.3)
**n/a.** It is a single file of ≤ 48.6 MB (12.2 MB plus the rating sentences, estimated 36.4 MB (404 bytes × 90,000 rows; CR-031)), with no tenants and no time partitions.

## 17. Open questions and pending inputs (S3-3.5, 2.11, 11.11)

| # | Item | Owner | Due |
|---|---|---|---|
| O1 | Liquibase CLI cross-check needs the `sqlite-jdbc` download | Developer (approve) | before build step 8 (db-build) |
| O2 | Backup-key recovery on a new phone (backup password) | backend lane | backup feature design |
| O3 | 10 contract flags (IN-01 `contract_flags`) | contract owner | next contract revision |
| O4 | Front-end flags: storage text, schema-version row, company-limit field and override dialog (IN-01 `front_end_design_needed`) | frontend lane | next design pass |
| O5 | DBC-H1 re-buy · H2 expiry with approval · H3 auto-fetch · H4 multi-broker | Developer | with their release (coming soon / v1.1); no calendar date: v1.1 is not yet scheduled, reviewed at each release plan |
| O6 | On-device GO run of the built schema (S1-1.7) | backend lane + Developer | build step 8 |

## 18. Input review (S3-12.7)
- The inputs were walked through on 2026-12-09 by the Developer (owner) and the db-claude modeller in the L0 gate session. Findings D1–D5 and C1–C7 were all closed (L0 §1–§3).
- This consolidated baseline was audited by AGY and OpenCode (checklist batch 1, 2026-12-10). Their findings are fixed in this version.

## 19. Risk acceptance (S3-2.23)
Path B produces a full ERD, migrations and traceability up front. The owner accepts the named risk: detail designed now may churn if requirements change. This is limited by the single-track rule and the parked items H1–H4.

## 20. Sign-off (S3-2.14, 4.6, 12.4, 12.8)

| Item | Decision |
|---|---|
| Requirements baseline IN-01 v1.6 | **approved** |
| This inputs baseline v1.0 | **approved, baselined** |
| DPIA required? | **no** (§9) |
| Signed by | **Adi-Mudi, Developer / data owner** |
| Date | **2026-12-10** |
| Evidence | the developer's instruction in the db-claude session, 2026-12-10 ("Question number 1, proceed your recommendation"; the question asked to record this approval) |
