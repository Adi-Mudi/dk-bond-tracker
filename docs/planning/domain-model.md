# Domain model — DK Bond Tracker

| | |
|---|---|
| Version | 0.3.3-dev.3+true-counts · 2026-12-26 |
| State | pass 1 (§1–§6) locked 2026-12-18 (PROVISIONAL, `docs/planning/locks/domain-model-pass1-v0.2.0.json`); pass 2 (§7 onward) in progress |
| Owner | the Developer (data owner); Claude keeps it generated and current |
| Reviewers | the Developer as product owner, database designer and back-end lead (one person), with AGY (first) and Kimi (last); AGY and OpenCode until 2026-12-22 |
| Generated | by `docs/reviews/requirements/gen_domain_model.py` from the locked database design — do not edit by hand |

## 1. Sources and precedence

The model is generated from the locked database design: the logical diagram `design/db/erd/logical_erd.json`, `design/db/schema.sql`, the data dictionary `design/db/dictionary.json`, the database glossary `design/db/conceptual/glossary.json` and the conceptual design `design/db/conceptual/conceptual_design.json`. The early architecture domain model (`design/architecture/dk_bond_tracker_domain_model_v1.json`, 2026-12-02) is kept only as the recorded input of the database design; where the two differ, this model and the database design win. The meaning of every domain term is in `docs/planning/glossary.csv` and in the database glossary.

## 2. Bounded contexts and context map

One app, one owner, one database on the phone: the four contexts are the subject areas of the locked database design. They share one database and talk only through the engine's services, never by reaching into another context's tables from the screens.

| Context | Entities | Who writes |
|---|---|---|
| A · Bond reference | Issuer Company, Data Source, Bond Instrument, Instrument Change, Instrument Rating | the fetch merge only (never the owner directly); Issuer Company may be created when the owner saves an ISIN (DBC-39) |
| B · Investor positions | Goal, Bond Position, Watchlist Entry, Holding, Monthly Payment, Change Log | the owner, through the app rules |
| C · Notifications | Alert | the engine (alert rules) |
| D · System (app operation) | Source Snapshot, Fetch Run, Job Run, App Settings, Feedback Outbox, Update Check, Market Day, Market Trade | the engine (settings by the owner) |

```mermaid
flowchart LR
  A[A · Bond reference] -->|facts tracked by| B[B · Investor positions]
  A -->|rating changes warn| C[C · Notifications]
  B -->|payouts remind| C
  D[D · System] -->|fetch runs fill| A
  D -->|settings shape| C
```

## 3. Entities

Identifier strategy: every entity has a generated identifier, a ULID stored as 26 characters (`id`), except the two subtypes Watchlist Entry and Holding, whose identifier is their Bond Position's (`bond_position_id`), and Source Snapshot, which is identified by its three parents. Natural keys that never change are kept as unique keys (for example the ISIN, the NSDL issuer code). The identifier is fixed at creation and never changes.

| Entity | Table | Context | Kind | Definition (what it is) | Identifier · other unique keys |
|---|---|---|---|---|---|
| Issuer Company | `issuer_company` | A | entity | The company that issued a bond, identified by its NSDL issuer code (ISIN characters 4-7); at most one of its ISINs may be active at a time, and investment in it is capped by the company limit. | {id} · {issuer_code} |
| Data Source | `data_source` | A | entity | One of the 17 websites bond details are fetched from; has a priority rank used when sources disagree. | {id} · {source_code} |
| Bond Instrument | `bond_instrument` | A | entity | The merged, trusted facts of one bond, identified by its ISIN; fetched, never typed by the user. | {id} · {isin} |
| Instrument Change | `instrument_change` | A | history | One value of a Bond Instrument that changed at a refresh, with old value, new value and the reporting source. | {id} · {bond_instrument_id, changed_field, changed_at} |
| Goal | `goal` | B | entity | A savings target over a date window that Bond Positions can be assigned to. | {id} · {goal_name, start_on, end_on} |
| Bond Position | `bond_position` | B | entity | The user's interest in one ISIN at one broker, from the day it is saved; a Watchlist Entry first, possibly a Holding later. | {id} · {bond_instrument_id, broker_name, saved_at} |
| Watchlist Entry | `watchlist_entry` | B | subtype | The considering phase of a Bond Position; removed only by the user (guarded Remove). Approval-based expiry is coming soon (DBC-H2). | {bond_position_id} |
| Holding | `holding` | B | subtype | The owned phase of a Bond Position, created by entering purchase details; permanent, never deleted. | {bond_position_id} |
| Monthly Payment | `monthly_payment` | B | entity | The payout of one Holding for one month: interest, principal, maturity redemption or early exit. | {id} · {holding_id, payout_month} |
| Change Log | `change_log` | B | history | Append-only record of each user or job action on a Bond Position. | {id} · {bond_position_id, action_code, changed_field, logged_at} |
| Alert | `alert` | C | entity | A notification raised for the user, e.g. rating change, payment due or delayed, fetch failure. | {id} · {alert_type, holding_id, payout_month} |
| Source Snapshot | `source_snapshot` | D | junction | The raw facts one Data Source returned for one Bond Instrument in one fetch; kept one day, then cleared. Realises the link 'Bond Instrument is supplied by Data Source'. | {fetch_run_id, bond_instrument_id, data_source_id} |
| Fetch Run | `fetch_run` | D | system | One manual fetch of bond facts from the data sources: when it started and finished, why, and its outcome. App-owned. | {id} · {started_at} |
| Job Run | `job_run` | D | system | One run of a midnight job (raw data clear, alert retention) for one date. App-owned. | {id} · {job_type, run_on} |
| App Settings | `app_settings` | D | system | The single row of the owner's app preferences on this install (privacy, alerts, company limit, backup state). App-owned, not a business entity (Conceptual 11.3). | {id} · {install_key} |
| Feedback Outbox | `feedback_outbox` | D | system | One feedback message waiting to be sent to support; removed after a successful send. App-owned. | {id} · {idempotency_key} |
| Update Check | `update_check` | D | system | The single row holding the latest app-release check and whether the owner dismissed or postponed it. App-owned. | {id} · {install_key} |
| Instrument Rating | `instrument_rating` | A | entity | What one website said about one rating of one Bond Instrument: agency, grade, day and kind (valid, earlier or ended), with the first and the last time it was said. | {id} · {bond_instrument_id, coalesce(data_source_id, ''), rating_agency, coalesce(agency_name, ''), statement_kind, coalesce(grade, ''), coalesce(sent_grade, ''), coalesce(outlook, ''), coalesce(rating_action, ''), coalesce(rating_watch, ''), coalesce(rated_on, ''), first_seen_at} · {bond_instrument_id, data_source_id, rating_agency, agency_name, statement_kind, grade, sent_grade, outlook, rating_action, rating_watch, rated_on, first_seen_at} |
| Market Day | `market_day` | D | entity | — | {trade_on} |
| Market Trade | `market_trade` | D | entity | — | {trade_on, isin} |

**Names across the layers** (from `conceptual_design.json` §10). The database and this model use the entity names above; the contract groups some of them into one resource. The mapping is fixed, but the names are not yet the same in every layer:

| Entity | Contract schema | Screens |
|---|---|---|
| Bond Position + Watchlist Entry (+ Bond Instrument facts) | `bond` with watchState = watching | Watchlist |
| Bond Position + Holding (+ Bond Instrument facts) | `bond` with watchState = holding | Portfolio, holding |
| Bond Instrument (+ Source Snapshot) | `bond-master` | bond facts |
| Monthly Payment | `payment` | payment, payout |
| Goal | `goal` | Goals |
| Alert | `alert` | Alerts |
| App Settings | `prefs` | Settings |
| Fetch Run, Job Run | `sync-result` | sync |
| Update Check | `about` | About, update |

## 4. Relationships

Read each row child → parent. Ownership follows the aggregates of the conceptual design (§12.6): inside an aggregate the root owns its members and controls their lifecycle; every other link is a plain reference between two roots. Cardinality is child end : parent end.

| # | Child → parent | Reading | Cardinality | Ownership | On delete |
|---|---|---|---|---|---|
| R14 | Market Trade → Market Day (`market_trade.trade_on`) | Each Market Trade is read with exactly one Market Day; a day may have many, one for each bond traded; cleared with its day. | 0..N : 1..1 | Market Day owns it: both are in the Market Day aggregate; the member is created and changed with its root | cascade |
| R11 | Bond Instrument → Issuer Company (`bond_instrument.issuer_company_id`) | Each Bond Instrument is issued by exactly one Issuer Company; a company may issue many. | 0..N : 1..1 | none — a reference from Bond Instrument to Issuer Company: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R3 | Bond Position → Bond Instrument (`bond_position.bond_instrument_id`) | Each Bond Position tracks exactly one Bond Instrument; a Bond Instrument may be tracked as many positions. | 0..N : 1..1 | none — a reference from Bond Position to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R4 | Bond Position → Goal (`bond_position.goal_id`) | Each Bond Position may be assigned to one Goal (filled once); a Goal may group many positions. | 0..N : 0..1 | none — a reference from Bond Position to Goal: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R8 | Change Log → Bond Position (`change_log.bond_position_id`) | Each Change Log row records a change of exactly one Bond Position; a position may have many. | 0..N : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R6 | Holding → Bond Position (`holding.bond_position_id`) | Each Holding is exactly one Bond Position; a position may become one Holding (at Move). | 0..1 : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R1 | Instrument Change → Bond Instrument (`instrument_change.bond_instrument_id`) | Each Instrument Change changes exactly one Bond Instrument; a Bond Instrument may be changed by many. | 0..N : 1..1 | Bond Instrument owns it: both are in the Bond Instrument aggregate; the member is created and changed with its root | restrict |
| R2 | Instrument Change → Data Source (`instrument_change.data_source_id`) | Each Instrument Change is reported by exactly one Data Source; a Data Source may report many. | 0..N : 1..1 | none — a reference from Instrument Change (member of the Bond Instrument aggregate) to Data Source: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R12 | Instrument Rating → Bond Instrument (`instrument_rating.bond_instrument_id`) | Each Instrument Rating rates exactly one Bond Instrument; a Bond Instrument may have many, one for each sentence of a website. | 0..N : 1..1 | Bond Instrument owns it: both are in the Bond Instrument aggregate; the member is created and changed with its root | restrict |
| R13 | Instrument Rating → Data Source (`instrument_rating.data_source_id`) | Each Instrument Rating may be said by one Data Source; a Data Source may say many. | 0..N : 0..1 | none — a reference from Instrument Rating (member of the Bond Instrument aggregate) to Data Source: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R7 | Monthly Payment → Holding (`monthly_payment.holding_id`) | Each Monthly Payment is paid on exactly one Holding; a Holding may receive many. | 0..N : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| M:N | Source Snapshot → Data Source (`source_snapshot.data_source_id`) | A Source Snapshot is what one Data Source reported for one Bond Instrument in one fetch (resolves the many-to-many). | 0..N : 1..1 | none — a reference from Source Snapshot (member of the Fetch Run aggregate) to Data Source: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| M:N | Source Snapshot → Bond Instrument (`source_snapshot.bond_instrument_id`) | (the other side of the same many-to-many) | 0..N : 1..1 | none — a reference from Source Snapshot (member of the Fetch Run aggregate) to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| — | Source Snapshot → Fetch Run (`source_snapshot.fetch_run_id`) | A Source Snapshot belongs to the Fetch Run that produced it; cleared with it. | 0..N : 1..1 | Fetch Run owns it: both are in the Fetch Run aggregate; the member is created and changed with its root | cascade |
| R5 | Watchlist Entry → Bond Position (`watchlist_entry.bond_position_id`) | Each Watchlist Entry is exactly one Bond Position; every position starts as one. | 1..1 : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R9 | Alert → Bond Instrument (`alert.bond_instrument_id`) | Each Alert may warn about one Bond Instrument; a Bond Instrument may be warned about by many. | 0..N : 0..1 | none — a reference from Alert to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R10 | Alert → Holding (`alert.holding_id`) | Each Alert may remind about one Holding; a Holding may trigger many. | 0..N : 0..1 | none — a reference from Alert to Holding (member of the Bond Position aggregate): two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |

The many-to-many between Bond Instrument and Data Source is resolved by the join entity Source Snapshot. No relationship crosses to an outside system by a foreign key (§5).

## 5. Ownership

All 17 entities are **owned**: the app creates, reads, updates or deletes them on the phone and is their system of record. Four of them hold **facts from outside** (Bond Instrument, Instrument Change, Instrument Rating, Issuer Company, Market Day, Market Trade, Source Snapshot): the app stores its own merged copy, and the outside source is named below. Nothing is shared with another app or server.

| Outside thing | Owned by | How the app gets it | What the app keeps |
|---|---|---|---|
| Bond facts on the data websites | the 17 data websites in `data_source` (NSDL India Bond Info, Bond Central, India Bonds, Grip, EZBond, GoldenPi, NSDL, CDSL, BSE, NSE, CRISIL, ICRA, CARE, Acuite, India Ratings, RBI, SEBI) | explicit fetch by the owner (triggerSync); scheduled auto-fetch is coming soon (DBC-H3) | the app keeps its own merged copy as Bond Instrument; raw replies are kept 1 day as Source Snapshot |
| App releases | GitHub Releases | API call by the daily update check (checkUpdates) | the app keeps only the last check result (Update Check) |
| Google account and Gmail | Google, under the owner's own account | OAuth sign-in and Gmail API calls (alert e-mail copy, feedback) | the app keeps the e-mail address and grant state in App Settings; the mails live in Gmail |
| Google Drive backup file | Google Drive (appDataFolder) | designed (design/security/backup-encryption.json) | in version 1, switched off until its proofs pass |

## 6. Class diagram

Entities with their identifier and foreign keys; the attributes are in the data dictionary (`design/db/dictionary.json`). The full picture of the tables is the DrawDB diagram `design/db/erd/logical_erd.json`.

```mermaid
classDiagram
  class issuer_company {
    +id PK
  }
  class data_source {
    +id PK
  }
  class bond_instrument {
    +id PK
    +issuer_company_id FK
  }
  class instrument_change {
    +id PK
    +bond_instrument_id FK
    +data_source_id FK
  }
  class goal {
    +id PK
  }
  class bond_position {
    +id PK
    +bond_instrument_id FK
    +goal_id FK
  }
  class watchlist_entry {
    +bond_position_id PK
  }
  class holding {
    +bond_position_id PK
  }
  class monthly_payment {
    +id PK
    +holding_id FK
  }
  class change_log {
    +id PK
    +bond_position_id FK
  }
  class alert {
    +id PK
    +bond_instrument_id FK
    +holding_id FK
  }
  class source_snapshot {
    +fetch_run_id PK
    +bond_instrument_id PK
    +data_source_id PK
  }
  class fetch_run {
    +id PK
  }
  class job_run {
    +id PK
  }
  class app_settings {
    +id PK
  }
  class feedback_outbox {
    +id PK
  }
  class update_check {
    +id PK
  }
  class instrument_rating {
    +id PK
    +bond_instrument_id FK
    +data_source_id FK
  }
  class market_day {
    +trade_on PK
  }
  class market_trade {
    +trade_on PK
    +isin PK
  }
  market_day "1" -- "*" market_trade : trade_on
  issuer_company "1" -- "*" bond_instrument : issuer_company_id
  bond_instrument "1" -- "*" bond_position : bond_instrument_id
  goal "0..1" -- "*" bond_position : goal_id
  bond_position "1" -- "*" change_log : bond_position_id
  bond_position "1" -- "0..1" holding : bond_position_id
  bond_instrument "1" -- "*" instrument_change : bond_instrument_id
  data_source "1" -- "*" instrument_change : data_source_id
  bond_instrument "1" -- "*" instrument_rating : bond_instrument_id
  data_source "0..1" -- "*" instrument_rating : data_source_id
  holding "1" -- "*" monthly_payment : holding_id
  data_source "1" -- "*" source_snapshot : data_source_id
  bond_instrument "1" -- "*" source_snapshot : bond_instrument_id
  fetch_run "1" -- "*" source_snapshot : fetch_run_id
  bond_position "1" -- "1" watchlist_entry : bond_position_id
  bond_instrument "0..1" -- "*" alert : bond_instrument_id
  holding "0..1" -- "*" alert : holding_id
```

## 7. Entity details (pass 2)

Lifecycle states and their allowed transitions are in `design/db/coverage/state-models.json`; no feature may put an entity into a state that is not listed there. Volumes, history and deletion come from `design/db/coverage/entities.json`.

| Entity | Lifecycle states | Rows at launch → after 12 months (growth driver) | History rule | Optimistic locking | Reference data owner |
|---|---|---|---|---|---|
| Issuer Company | — (goes with its last bond) | 0 → ~50 (new issuers looked up) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Data Source | active / disabled | 17 → 17 (fixed list) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | the Developer; seeded at install, changed only by a database change request |
| Bond Instrument | listing / liquidity values; kept while on the Watchlist or in the Portfolio | 0 → ~50 (ISINs looked up) | full row history (via instrument_change): every fact change kept with source and time (DBC-28, B11) | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Instrument Change | — (append-only) | 0 → ~200 (fact changes found by fetch) | event log: append-only change events of official facts (B11) | none: append-only or written once, never edited | — |
| Goal | active → achieved / archived | 0 → ~5 (goals created) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Bond Position | watching → holding → finished | 0 → ~40 (bonds saved) | full row history (via change_log): fill-once values; every fill logged (DBC-24) | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Watchlist Entry | watching → moved / removed | 0 → ~40 (bonds saved) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Holding | on-going → maturing → matured; danger with its reason (derived) | 0 → ~25 (bonds bought) | audit columns + change_log: fill-once; moved / filled actions logged | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Monthly Payment | scheduled → recorded | 0 → ~300 (holdings × payout cycles) | audit columns: recorded rows never change (B7); recorded_at = the event time | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Change Log | — (append-only) | 0 → ~2,000 (user actions on positions) | event log: user actions + old/new values (DBC-24) | none: append-only or written once, never edited | — |
| Alert | raised → read → dismissed | 0 → ~540 (payout/rating/maturity events) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Source Snapshot | — (written by a fetch, cleared after 1 day) | 0 → ≤ 17 × fetches of one day (fetches (cleared daily)) | none: raw, 1 day, never edited | none: append-only or written once, never edited | — |
| Fetch Run | running · succeeded · partial · failed (`run_outcome`) | 0 → ~500 (manual fetches) | event log: one row per fetch | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Job Run | running · done · failed (`run_outcome`) | 0 → ~365 (nights) | event log: one row per job per date | `row_version` (raised by 1 on every change; ADR-0008) | — |
| App Settings | — (one row, changed in place) | 1 → 1 (single row) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Feedback Outbox | pending · sent · failed (`send_status`) | 0 → few (feedback sent) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Update Check | notChecked · upToDate · updateAvailable · error (`check_status`) | 1 → 1 (single row) | audit columns: created_at / updated_at; single user, so who = the owner | `row_version` (raised by 1 on every change; ADR-0008) | — |
| Instrument Rating | said (first to last time) → no longer said; removed only with its bond | 0 → ~2,000 (rating sentences of the websites) | event log: every sentence kept with its first and last time; only last_seen_at moves (B11, DBC-41) | none: append-only or written once, never edited | — |
| Market Day | read or no file; the latest 30 trading days are kept | 0 → ~35 (trading days of NSE, holidays among them) | none: the latest 30 trading days, never edited | none: append-only or written once, never edited | — |
| Market Trade | — (never edited; goes with its day) | 0 → ~10,000 (bonds traded on a day × 30 days) | none: with its trading day | none: append-only or written once, never edited | — |

- **Every entity in a feature spec exists here first.** A feature spec that needs an entity not in this model stops until the model (and the database design) is changed by a change request and approved again.
- **Identifiers are not guessable.** Every exposed id is a ULID: 26 characters with 80 random bits after the time part, not sequential (`design/db/conventions.json`, ADR-0002; `design/security/security-design.json`). With one owner on one phone there is no other user whose ids could be guessed.
- **One editor.** There is one owner; the row version still stops a lost update between two screens or a screen and a background job.

## 8. Attributes (pass 2)

All 284 attributes of the 20 entities are listed in the data dictionary `design/db/dictionary.json` (generated from the locked diagrams): name, meaning, domain, SQLite type, required or optional (with what NULL means), key role, foreign key with delete behaviour, default, validity rule (CHECK), privacy class and source element. This model does not copy them; it fixes the shared rules.

**The one shared type list** (`design/db/conventions.json`):

| Domain | Stored as | Meaning of time / rounding |
|---|---|---|
| identifier | TEXT, ULID (26 characters) | — |
| code | TEXT, a value of the signed contract's enum | — |
| text | TEXT, UTF-8 (NFC), with a maximum length | — |
| amount (`_minor`) | INTEGER, whole paise, ≥ 0 | money in Indian rupees (INR) only; typed amounts stored exactly; calculated amounts rounded once, half-up to the paisa (DBC-17) |
| percent (`_percent`) | INTEGER, percent × 10,000 (0 to 1,000,000) | four decimals kept exactly; no rounding on store |
| count | INTEGER, whole number in a range | — |
| date (`_on`) | TEXT `YYYY-MM-DD` | a local calendar date, never a UTC instant |
| month | TEXT `YYYY-MM` | a local calendar month |
| instant (`_at`) | INTEGER, epoch milliseconds, UTC | an instant; the contract sends RFC 3339 with 3 fraction digits and `Z` |
| boolean | INTEGER 0 / 1 | — |
| document | TEXT, JSON (one column only: `bond_instrument.field_sources`) | — |

- **Required or optional:** 152 required, 132 optional; every optional attribute says what NULL means.
- **Size limits:** 37 of the 41 text attributes carry a maximum length in their CHECK; the other one, `issuer_company.normalised_name`, is derived from the company name (which has its limit) by the engine. Lists are not stored as columns; each list in the contract has a maximum page size.
- **Personal data:** every attribute has a privacy class (public, internal, confidential · personal); the classification and its basis are in `design/db/governance/classification.json`. Personal data: only `app_settings.email_address` (needed by the e-mail alert copy, FEAT-160 / FEAT-233) and the feedback message in `feedback_outbox` (needed by feedback, FEAT-210 / FEAT-235); OAuth tokens and lock secrets live in the Android Keystore, never in the database.
- **Enumerations:** every code attribute takes the values of the signed contract's enum; all values with their meaning are in `design/db/coverage/code-lists.json`. A new value needs a contract change request and a database change request.
- **Derived attributes:** values calculated from others (goal target, months, saved, health, pace; bond tenure; value per unit; totals) are never stored; they are computed at read time (DBC-31), and each has its formula in `design/db/coverage/data-requirements-inventory.json` (category derived).
- **Audit attributes:** every table that is changed carries `created_at` and `updated_at`; there is one owner, so who changed a row is always the owner and no created-by column is kept (ADR-0007). Change Log, Instrument Change and Source Snapshot are append-only or written once and carry their own time column.
- **Multi-language:** not applicable: English only (HO-FE-04).
- **Validity rules:** every attribute has its rule in the dictionary's CHECK column (format, range, allowed values).

## 9. Invariants (pass 2)

The 43 business rules of the locked database design (`design/db/coverage/business-rules.json`) are the invariants. Each is a plain, testable statement with its own tests; it belongs to the entity whose database object enforces it (two or more entities = the relationship between them).

| Rule | Invariant | Belongs to | Enforced in | Database object | Tests | Source |
|---|---|---|---|---|---|---|
| B1 | one bought bond per company (issuer code or normalised name); before that the same ISIN once per broker; "Zerodha", "Kite" and "Zerodha-Kite" are one broker (broker_key) | Bond Position + Issuer Company | both | `tr_bond_position_bi_b1_one_active, tr_bond_position_bu_b1_same_broker, tr_issuer_company_au_b1_rename, v_bond_position` | test_p2_rules.B1_OneActivePerCompany test_p7_audit_fixes.Rules test_p14_cr016.CompanyRule | DBC-01 DBC-02 DBC-03 |
| B2 | invested ≤ company limit (or acknowledged override) + Rs 5,000 at Move | Holding | both | `tr_holding_bi_b2_company_limit` | test_p2_rules.B2_CompanyLimit | DBC-04..08 |
| B3 | one purchase per position | Holding | database | `pk_holding` | test_p2_rules.B4_B5_B6_Move | DBC-10 |
| B4 | Move is one-way; moved_at write-once | Watchlist Entry + Holding | database | `tr_watchlist_entry_*_b4_*, tr_holding_*_b4_*` | test_p2_rules.B4_B5_B6_Move | WL-E4 |
| B5 | a holding is never deleted | Holding | database | `tr_holding_bd_b5_permanent` | test_p2_rules.B4_B5_B6_Move | DBC-23 |
| B6 | human-only Remove of a watching position, no trace | Watchlist Entry | both | `tr_watchlist_entry_bd_b6, fk Restrict` | test_p2_rules.B1_OneActivePerCompany test_p5_storage | DBC-11 DBC-22 |
| B7 | entered values fill-once | Bond Position + Holding + Monthly Payment | database | `tr_*_bu_b7_fill_once` | test_p2_rules.B7_FillOnce | DBC-24 |
| B8 | a recorded payment is one complete set (regular or early exit); TDS ≤ 10 % of interest | Monthly Payment | database | `ck_monthly_payment_recorded_at` | test_p2_rules.B8_B9_B16_Payments test_p7_audit_fixes.Rules | DBC-25 DBC-40 PF-E3 PF-E9 |
| B9 | one payment row per holding and month | Monthly Payment | database | `uq_monthly_payment_*` | test_p2_rules.B8_B9_B16_Payments | DBC-16 |
| B17 | nothing is recorded after a recorded final exit; at most one recorded final exit per holding | Monthly Payment | database | `tr_monthly_payment_bi_b17, tr_monthly_payment_bu_b17` | test_p13_cr011.FinalExit | DBC-37 |
| B18 | a Move keeps only the bought entry; the other brokers' entries of the ISIN are removed in the same step | Holding | database | `tr_holding_ai_b18_drop_other_brokers` | test_p14_cr016.CompanyRule | DBC-10 |
| B10 | official facts written only by the fetch merge; ISIN and issuer link never change | Bond Instrument + Issuer Company | both | `tr_bond_instrument_bu_identity, tr_issuer_company_bu_code` | test_p2_rules.Reference | DBC-28 |
| B11 | history is never changed; it goes only with a bond that nobody holds or watches (the log: with its position) | Instrument Change + Instrument Rating + Change Log | database | `tr_instrument_change_*_b11, tr_instrument_rating_*_b11, tr_change_log_*_b11` | test_p2_rules.B11_B12_History | DBC-24 DBC-28 DBC-32 |
| B12 | raw data kept one day, never edited | Source Snapshot | both | `tr_source_snapshot_bu_b12, midnight job` | test_p2_rules.B11_B12_History test_p7_audit_fixes.Rules | DBC-13 DBC-14 |
| B13 | an override needs its acknowledgement time | Bond Position | database | `ck_bond_position_limit_override_acknowledged_at` | test_p2_rules.B2_CompanyLimit | DBC-07 |
| B14 | alert targets by type; one reminder per holding, month and type | Alert | database | `ck_alert_holding_id, uq_alert_1` | test_p2_rules.B14_Alerts test_p7_audit_fixes.Rules | DBC-41 AL-L1 |
| B15 | a final exit counts only when recorded | Bond Position | database | `v_bond_position.is_active` | test_p2_rules.B1_OneActivePerCompany test_p4_views | DBC-37 |
| B16 | after a recorded early exit only later unrecorded rows may be deleted | Monthly Payment | database | `tr_monthly_payment_bd_b16` | test_p2_rules.B8_B9_B16_Payments | DBC-38 |
| R-ISIN | ISIN = 12 characters, uppercase; characters 4-7 = issuer code | Bond Instrument | database | `ck_bond_instrument_isin, tr_bond_instrument_bi_issuer_code` | test_p2_rules.Domains test_p2_rules.Reference | WL-C2 WL-X4 DBC-03 |
| R-MONEY | money in whole paise ≥ 0; calculated amounts rounded once half-up | every entity with an amount attribute (a domain rule, §8) | both | `ck_*_minor` | test_p2_rules.Domains | DBC-17 |
| R-PERCENT | percent stored × 10,000 within 0 … 100 % | every entity with a percent attribute (a domain rule, §8) | database | `ck_*_percent` | test_p2_rules.Domains | DBC-18 |
| R-DATE | dates YYYY-MM-DD, months YYYY-MM, instants UTC epoch ms | every entity with a date, month or instant attribute (a domain rule, §8) | database | `ck_*_on, ck_*_payout_month, ck_*_at` | test_p2_rules.Domains | DBC-19 |
| R-ENUM | value lists = contract enums | every entity with a code attribute (a domain rule, §8) | database | `ck_* IN (…)` | test_p2_rules.Domains | DBC-20 |
| R-TEXT | required text is not blank; lengths limited | every entity with a text attribute (a domain rule, §8) | database | `ck_* length` | test_p7_audit_fixes.Rules | AGY P7#7 |
| R-ALERT-HIST | alert type, severity and raised time never change | Alert | database | `tr_alert_bu_dbc30_history` | test_p7_audit_fixes.Rules | DBC-30 |
| R-ONE-ROW | settings and update check hold exactly one row | App Settings + Update Check | database | `tr_app_settings_*_single_row, tr_update_check_*_single_row` | test_p2_rules.Technical test_p7_audit_fixes.Rules | ST-O1 AB-F2 |
| R-NEVER-DEL | goals and data websites are never deleted | Goal + Data Source | database | `tr_goal_bd_never, tr_data_source_bd_never` | test_p2_rules.Reference test_p7_audit_fixes.Rules | DBC-15 GL-17 |
| R-KEPT | a bond on the Watchlist or in the Portfolio is never deleted, nor a company with a bond | Bond Instrument aggregate (with Issuer Company) | database | `tr_bond_instrument_bd_in_use, tr_issuer_company_bd_in_use` | test_p2_rules.Reference | DBC-32 |
| R-IDEMP | feedback idempotency key is a UUID and unique | Feedback Outbox | database | `ck/uq feedback_outbox.idempotency_key` | test_p2_rules.Domains | WL-X5 PF-X5 |
| C-GROSS | gross = received + TDS; interest = gross − principal; tdsApplied = TDS > 0 | Monthly Payment | database view | `v_payment` | test_p4_views | DBC-25 DBC-26 PF-E5 |
| C-ACTIVE | watch state and active flag defined once | Bond Position | database view | `v_bond_position` | test_p4_views test_p7_audit_fixes.Rules | DBC-01 DBC-37 |
| C-SCHED | scheduled gross / expected net from official facts × quantity; net = gross − 10 % TDS | Monthly Payment (with Holding and Bond Instrument facts) | service (engine) | `—` | TC-DBC-27 (engine acceptance) | DBC-27 PF-E1 |
| C-STATUS | holding status (Danger with its reason, Maturing, On-going, Matured) at read time | Holding | service (engine) | `—` | TC-DBC-29 (engine acceptance) | DBC-29 PF-H3 PF-H4 |
| C-GOAL | goal total months, target = monthly × months, saved, health, pace, missed months | Goal | service (engine) | `—` | TC-GL-14 TC-GL-15 TC-GL-08 (engine acceptance) | DBC-31 GL-14 GL-15 GL-08 GL-20 GL-21 |
| C-TOTALS | dashboard KPIs, matrix totals, ledger sums = sums of stored rows | none stored: read-time totals over Holding and Monthly Payment | service (engine) | `— (P3 queries Q2/Q4)` | TC-PF-P3 TC-DB-R2 (engine acceptance) | DBC-17 PF-P3 DB-R2 |
| C-CREDITDAY | credit day = holding day else own value else official day; not known without one | Holding (with Bond Instrument facts) | service (engine) | `—` | TC-DBC-34 (engine acceptance) | DBC-34 |
| X-MERGE | fetch merge: highest-priority source wins per field; every rating sentence of every website SHALL be stored with the bond; change history written | Bond Instrument aggregate (with Issuer Company) | service (engine) + database | `B10/B11 triggers, field_sources` | TC-DBC-41 + test_p2_rules.Reference | DBC-28 DBC-41 BR11 |
| X-CLEAN | Only What the Owner Keeps: a bond that nobody holds or watches goes with everything about it, with its last entry or 24 hours after its last Fetch | Bond Instrument aggregate (with Issuer Company) | service (engine) + database | `R-KEPT, B11, secure_delete` | TC-DBC-32 + test_p2_rules.Reference | DBC-32 DBC-43 |
| X-COPY | the safety copy of a database update is deleted 30 days later, only beside a healthy database | the database file (start of the engine) | service (engine) | `— (a file, no table)` | TC-DBC-49 (engine acceptance) | DBC-49 |
| X-RISK | a risky bond is stored only with the owner's confirmation of that risk; one rule for every issuer | Watchlist Entry | service (engine) | `—` | TC-DBC-50 (engine acceptance) | DBC-50 |
| X-MIDNIGHT | midnight job once per date: clear raw data, purge expired alerts, checkpoint, vacuum | Job Run | service (engine) + database | `uq_job_run, incremental vacuum` | TC-DBC-14 + test_p7_audit_fixes.Migrations | DBC-14 DBC-36 DBC-43 |
| X-REMOVE | Remove = change log → watchlist entry → position in one transaction + WAL checkpoint | Bond Position aggregate | service (engine) + database | `B6, secure_delete` | test_p5_storage | DBC-22 DBC-43 |
| X-MOVE | Move = holding + schedule rows + moved_at + log in one transaction | Bond Position aggregate | service (engine) + database | `B2, B4, B9` | test_p2_rules.B4_B5_B6_Move | WL-E4 DBC-16 |

- **Layers:** 11 rules are enforced in both the engine's service layer and the database; the others in one place (the database for 25, the engine for 7). The contract cites the rule it upholds (a B rule or a DBC requirement) on 13 of its 62 operations. Both are open points of this model, not yet closed.

## 10. Domain events (pass 2)

There is no message broker. An event is an in-process callback registered with `tx.on_commit`: it runs only after the write is committed and is dropped on a rollback (`design/backend/layers/layers-detail.json` S3-L2-4.12). The one durable outbound queue is `feedback_outbox`, written in the same transaction (S3-L2-4.13). The app sends no analytics.

| Event (job) | Fires when | Payload (job input, JSON Schema) | Consumer | Version |
|---|---|---|---|---|
| midnightJobRun | scheduler (00:00 device-local; engine-start catch-up) | runOn, missedDates | MaintenanceService.midnight_job_run → PortfolioService, SyncService, AlertsService, OauthService.retry_pending_revokes (Stage 6 D6-5, CX-S6-2) | schemaVersion 1 |
| watchlistExpiry | none in version 1 — OFF (DBC-11: no automatic deletion; WL-X7, ST-X5 superseded). With DBC-H2 (coming soon): the scheduler after midnightJobRun | runOn | MaintenanceService.watchlist_expiry → WatchlistService | schemaVersion 1 |
| alertRules | tx.on_commit of a sync merge; after midnightJobRun | today | MaintenanceService.alert_rules → AlertsService | schemaVersion 1 |
| alertEmailCopy | tx.on_commit of alertRules (if e-mail alerts on) | alertIds | OauthService Gmail gateway | schemaVersion 1 |
| autoFetchSync | scheduler per the auto-fetch setting (never at engine start, DS-05; off until DBC-H3) | sourceCodes | MaintenanceService.sync_on_the_auto_fetch_setting → SyncService | schemaVersion 1 |
| updateCheck | scheduler (first run after 24 h) | currentVersion | MaintenanceService.update_check → AboutService | schemaVersion 1 |
| feedbackOutboxRelay | scheduler every 15 min while rows are pending; engine start; retryFeedback request (same sender lock) | maxRows | MaintenanceService.feedback_outbox_retry → FeedbackService → feedback gateway → Google wrapper (Gmail API, both routes; Stage 6 D6-1, CX-S6-1); a row is not attempted and no attempt counted while no Gmail grant exists | schemaVersion 1 |
| firstStart | app.py start-up (composition root) | — | MaintenanceService.first_start → legacy import (when the old app's file is there), SyncService, SettingsService, AboutService | schemaVersion 1 |

Every payload is a closed JSON Schema (`additionalProperties: false`) with `schemaVersion` 1, so a payload with an unknown field is refused. The back-end design does not yet write the rule for adding a field (which version change it needs).

## 11. Boundaries (pass 2)

- **A new feature checks the model first.** Before a feature spec goes to the contract, it is checked for an entity not in this model or a changed context or ownership; if so, this model (and the database design) is changed by change request and approved again before the spec continues. A spec that names an entity without a context and ownership decision is returned.
- **Tenancy:** not applicable: one owner on one phone; no entity is shared between tenants.

## 12. Retention and delete style (pass 2)

| Entity | Delete style | Retention | End of retention | Children on delete |
|---|---|---|---|---|
| Issuer Company | hard delete with its last bond (DBC-32); refused while a bond names it (trigger) | with its last bond | delete — with its last bond | bond_instrument.issuer_company_id → Restrict |
| Data Source | never (trigger) | permanent | none (permanent) | instrument_change.data_source_id → Restrict; instrument_rating.data_source_id → Restrict; source_snapshot.data_source_id → Restrict |
| Bond Instrument | hard delete when nobody holds or watches it (DBC-32); refused while in use (trigger) | while on the Watchlist or in the Portfolio; only looked up: 24 hours | delete — with the last entry, or 24 hours after the last Fetch when only looked up | alert.bond_instrument_id → Restrict; bond_position.bond_instrument_id → Restrict; instrument_change.bond_instrument_id → Restrict; instrument_rating.bond_instrument_id → Restrict; source_snapshot.bond_instrument_id → Restrict |
| Instrument Change | hard delete only with its bond (DBC-32); refused while the bond is in use (trigger B11) | with its bond | delete — with its bond | — |
| Goal | never (trigger; archive) | permanent | none (permanent) | bond_position.goal_id → Restrict |
| Bond Position | hard delete by Remove only while not held (B6); no trace (DBC-22/43) | until Remove (watching) / permanent once held | delete — human Remove (watching only) | change_log.bond_position_id → Restrict; holding.bond_position_id → Restrict; watchlist_entry.bond_position_id → Restrict |
| Watchlist Entry | hard delete by Remove (B6) | until Remove / permanent once moved | delete — human Remove | — |
| Holding | never (B5) | permanent | none (permanent) | alert.holding_id → Restrict; monthly_payment.holding_id → Restrict |
| Monthly Payment | hard delete of later unrecorded rows after a recorded early exit (B16); recorded rows never | permanent (later unrecorded rows deleted after early exit) | delete — early-exit clean-up (B16) | — |
| Change Log | hard delete only with its watching position (B6) | with its position | delete — with its position (Remove) | — |
| Alert | hard delete by the retention purge, or with its bond (DBC-32) | notification_retention_days or never | delete — midnight job retention purge (notification_retention_days) | — |
| Source Snapshot | hard delete by the midnight clear, or with its bond (DBC-32) | 1 day (midnight clear) | delete — midnight job (rawDataClear, job_run) | — |
| Fetch Run | never in MVP (kept) | permanent | none (permanent) | source_snapshot.fetch_run_id → Cascade |
| Job Run | never | permanent | none (permanent) | — |
| App Settings | never (trigger) | permanent | none (permanent) | — |
| Feedback Outbox | hard delete after a successful send | until sent | delete — engine after a successful send | — |
| Update Check | never (trigger) | permanent | none (permanent) | — |
| Instrument Rating | hard delete only with its bond (DBC-32); refused while the bond is in use (trigger B11) | with its bond | delete — with its bond | — |
| Market Day | hard delete when 30 newer trading days are stored | the latest 30 trading days | delete — by the next reading of the trading days | market_trade.trade_on → Cascade |
| Market Trade | hard delete with its trading day (cascade) | with its trading day | delete — with its trading day | — |

Personal data (`design/db/governance/retention-and-erasure.json`): the e-mail address is kept until the owner clears it or uninstalls the app; switching e-mail alerts off only stops the sending (consent withdrawn), it does not delete the address. A feedback message is deleted from the database after a successful send. The owner erases everything else by removing records or uninstalling the app (inputs §9).

## 13. Change log

| Version | Date | Change | Change request |
|---|---|---|---|
| 0.1.0 | 2026-12-18 | pass 1 created from the locked database design (§1–§6) | — (new document) |
| 0.1.1 | 2026-12-18 | ownership per aggregate; SEBI in the data sources (audit round 1) | — (before the pass 1 lock) |
| 0.2.0 | 2026-12-18 | pass 1 locked; pass 2 §7 entity details, §8 attributes | — (pass 2 addition; §1–§6 unchanged) |
| 0.3.0 | 2026-12-18 | pass 2 §9 invariants, §10 events, §11 boundaries, §12 retention and delete style, §13 change log | — (pass 2 addition; §1–§6 unchanged) |
| 0.3.1 | 2026-12-18 | §12: the e-mail address is kept until cleared or uninstall; alerts off only stops sending (audit round 1) | — (pass 2 wording) |
| 0.3.3 | 2026-12-26 | §5 names all 17 data websites; §7 has their number and the limit of raw replies | CR-034 |

A change to §1–§6 needs a change request and a new pass 1 lock record; a database change request that changes the generated sections is named here.
