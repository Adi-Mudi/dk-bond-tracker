# Domain model — DK Bond Tracker

| | |
|---|---|
| Version | 0.1.1+ownership-wording · 2026-12-18 |
| State | pass 1 (outline) — entities, identifiers, relationships, ownership; pass 2 (attributes, rules, events) follows after the pass 1 lock |
| Owner | the Developer (data owner); Claude keeps it generated and current |
| Reviewers | the Developer as product owner, database designer and back-end lead (one person), with AGY and OpenCode |
| Generated | by `docs/reviews/requirements/gen_domain_model.py` from the locked database design — do not edit by hand |

## 1. Sources and precedence

The model is generated from the locked database design: the logical diagram `design/db/erd/logical_erd.json`, `design/db/schema.sql`, the data dictionary `design/db/dictionary.md`, the database glossary `design/db/conceptual/glossary.json` and the conceptual design `design/db/conceptual/conceptual_design.md`. The early architecture domain model (`design/architecture/dk_bond_tracker_domain_model_v1.json`, 2026-12-02) is kept only as the recorded input of the database design; where the two differ, this model and the database design win. The meaning of every domain term is in `docs/planning/glossary.csv` and in the database glossary.

## 2. Bounded contexts and context map

One app, one owner, one database on the phone: the four contexts are the subject areas of the locked database design. They share one database and talk only through the engine's services, never by reaching into another context's tables from the screens.

| Context | Entities | Who writes |
|---|---|---|
| A · Bond reference | Issuer Company, Data Source, Bond Instrument, Instrument Change | the fetch merge only (never the owner directly); Issuer Company may be created when the owner saves an ISIN (DBC-39) |
| B · Investor positions | Goal, Bond Position, Watchlist Entry, Holding, Monthly Payment, Change Log | the owner, through the app rules |
| C · Notifications | Alert | the engine (alert rules) |
| D · System (app operation) | Source Snapshot, Fetch Run, Job Run, App Settings, Feedback Outbox, Update Check | the engine (settings by the owner) |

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
| Data Source | `data_source` | A | entity | One of the 11 websites bond details are fetched from; has a priority rank used when sources disagree. | {id} · {source_code} |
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

**Names across the layers** (from `conceptual_design.md` §10). The database and this model use the entity names above; the contract groups some of them into one resource. The mapping is fixed, but the names are not yet the same in every layer:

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
| R11 | Bond Instrument → Issuer Company (`bond_instrument.issuer_company_id`) | Each Bond Instrument is issued by exactly one Issuer Company; a company may issue many. | 0..N : 1..1 | none — a reference from Bond Instrument to Issuer Company: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R3 | Bond Position → Bond Instrument (`bond_position.bond_instrument_id`) | Each Bond Position tracks exactly one Bond Instrument; a Bond Instrument may be tracked as many positions. | 0..N : 1..1 | none — a reference from Bond Position to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R4 | Bond Position → Goal (`bond_position.goal_id`) | Each Bond Position may be assigned to one Goal (filled once); a Goal may group many positions. | 0..N : 0..1 | none — a reference from Bond Position to Goal: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R8 | Change Log → Bond Position (`change_log.bond_position_id`) | Each Change Log row records a change of exactly one Bond Position; a position may have many. | 0..N : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R6 | Holding → Bond Position (`holding.bond_position_id`) | Each Holding is exactly one Bond Position; a position may become one Holding (at Move). | 0..1 : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R1 | Instrument Change → Bond Instrument (`instrument_change.bond_instrument_id`) | Each Instrument Change changes exactly one Bond Instrument; a Bond Instrument may be changed by many. | 0..N : 1..1 | Bond Instrument owns it: both are in the Bond Instrument aggregate; the member is created and changed with its root | restrict |
| R2 | Instrument Change → Data Source (`instrument_change.data_source_id`) | Each Instrument Change is reported by exactly one Data Source; a Data Source may report many. | 0..N : 1..1 | none — a reference from Instrument Change (member of the Bond Instrument aggregate) to Data Source: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R7 | Monthly Payment → Holding (`monthly_payment.holding_id`) | Each Monthly Payment is paid on exactly one Holding; a Holding may receive many. | 0..N : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| M:N | Source Snapshot → Data Source (`source_snapshot.data_source_id`) | A Source Snapshot is what one Data Source reported for one Bond Instrument in one fetch (resolves the many-to-many). | 0..N : 1..1 | none — a reference from Source Snapshot (member of the Fetch Run aggregate) to Data Source: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| M:N | Source Snapshot → Bond Instrument (`source_snapshot.bond_instrument_id`) | (the other side of the same many-to-many) | 0..N : 1..1 | none — a reference from Source Snapshot (member of the Fetch Run aggregate) to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| — | Source Snapshot → Fetch Run (`source_snapshot.fetch_run_id`) | A Source Snapshot belongs to the Fetch Run that produced it; cleared with it. | 0..N : 1..1 | Fetch Run owns it: both are in the Fetch Run aggregate; the member is created and changed with its root | cascade |
| R5 | Watchlist Entry → Bond Position (`watchlist_entry.bond_position_id`) | Each Watchlist Entry is exactly one Bond Position; every position starts as one. | 1..1 : 1..1 | Bond Position owns it: both are in the Bond Position aggregate; the member is created and changed with its root | restrict |
| R9 | Alert → Bond Instrument (`alert.bond_instrument_id`) | Each Alert may warn about one Bond Instrument; a Bond Instrument may be warned about by many. | 0..N : 0..1 | none — a reference from Alert to Bond Instrument: two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |
| R10 | Alert → Holding (`alert.holding_id`) | Each Alert may remind about one Holding; a Holding may trigger many. | 0..N : 0..1 | none — a reference from Alert to Holding (member of the Bond Position aggregate): two aggregates, each keeps its own lifecycle; the delete is blocked while the reference exists | restrict |

The many-to-many between Bond Instrument and Data Source is resolved by the join entity Source Snapshot. No relationship crosses to an outside system by a foreign key (§5).

## 5. Ownership

All 17 entities are **owned**: the app creates, reads, updates or deletes them on the phone and is their system of record. Four of them hold **facts from outside** (Bond Instrument, Instrument Change, Issuer Company, Source Snapshot): the app stores its own merged copy, and the outside source is named below. Nothing is shared with another app or server.

| Outside thing | Owned by | How the app gets it | What the app keeps |
|---|---|---|---|
| Bond facts on the data websites | the 11 data websites in `data_source` (the depositories NSDL and CDSL, the regulators RBI and SEBI, the exchanges NSE and BSE, and the rating agencies) | explicit fetch by the owner (triggerSync); scheduled auto-fetch is coming soon (DBC-H3) | the app keeps its own merged copy as Bond Instrument; raw replies are kept 1 day as Source Snapshot |
| App releases | GitHub Releases | API call by the daily update check (checkUpdates) | the app keeps only the last check result (Update Check) |
| Google account and Gmail | Google, under the owner's own account | OAuth sign-in and Gmail API calls (alert e-mail copy, feedback) | the app keeps the e-mail address and grant state in App Settings; the mails live in Gmail |
| Google Drive backup file | Google Drive (appDataFolder) | held until the backup encryption design (SEC-P7) | out of scope for version 1 |

## 6. Class diagram

Entities with their identifier and foreign keys; the attributes are in the data dictionary (`design/db/dictionary.md`). The full picture of the tables is the DrawDB diagram `design/db/erd/logical_erd.json`.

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
  issuer_company "1" -- "*" bond_instrument : issuer_company_id
  bond_instrument "1" -- "*" bond_position : bond_instrument_id
  goal "0..1" -- "*" bond_position : goal_id
  bond_position "1" -- "*" change_log : bond_position_id
  bond_position "1" -- "0..1" holding : bond_position_id
  bond_instrument "1" -- "*" instrument_change : bond_instrument_id
  data_source "1" -- "*" instrument_change : data_source_id
  holding "1" -- "*" monthly_payment : holding_id
  data_source "1" -- "*" source_snapshot : data_source_id
  bond_instrument "1" -- "*" source_snapshot : bond_instrument_id
  fetch_run "1" -- "*" source_snapshot : fetch_run_id
  bond_position "1" -- "1" watchlist_entry : bond_position_id
  bond_instrument "0..1" -- "*" alert : bond_instrument_id
  holding "0..1" -- "*" alert : holding_id
```
