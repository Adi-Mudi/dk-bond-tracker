# FEAT-236 First start

| | |
|---|---|
| Feature | FEAT-236 First start |
| Spec version | 0.12.5 |
| Status | Approved |
| Template | 1.0.0 |
| User story | As the engine, when the app starts and finds no database of its own (trigger: the first start after an install or after the update over the old app), I want to create the starting rows and bring over every row of the old app, so that the owner opens the new app with the bonds, payments and goals the old app held. |
| Page and design | Engine (no screen) · `locked back-end design design/backend/async-jobs/async-catalog.json` |
| Contract | none — an engine job; no operation of the contract calls it |
| Tables | `data_source` C, `app_settings` C, `update_check` C, `issuer_company` C, `bond_instrument` C, `instrument_rating` C, `goal` C, `bond_position` C, `watchlist_entry` C, `holding` C, `monthly_payment` C, `alert` C — `design/db/schema.sql` |
| Glossary terms | Backend engine, Data Source, App Settings, Update Check, Issuer Company, Bond Instrument, Goal, Bond Position, Watchlist Entry, Holding, Monthly Payment, Alert, Fault screen, ISIN, TDS, Company limit |
| NFR | NFR-CAP-001, NFR-CAP-002, NFR-CMP-002, NFR-OBS-001, NFR-REL-001, NFR-REL-005 |
| Security | SEC-01, SEC-18 |
| Interface | none |
| Constraints | DC-001, DC-005, DC-011, DC-018, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude), checked section by section by the PM before review; OpenCode, Kimi and AGY review |
| Outline approval | PROVISIONAL — Claude for the Developer (delegation of 2026-12-17), 2026-12-22; the Developer signs at the end |
| Reviewer | pending — OpenCode, Kimi and AGY (independent auditors, not the author), step 7 audit |
| Content hash | 3d19dbfc0bc33b4203879b4261ffe7ff9873f5373f4046af678cfaa634968dcb |

## 1. Goal and non-goals

- **Problem:** The new app installs as an update of the old app and both name their database file `bonds.db` with different tables, so without this feature the engine stops at its first start on every phone that has the old app, and the owner's bonds, payments and goals are out of reach.
- **Goal:** At the first start the engine creates its database with the 11 Data Source rows, one App Settings row and one Update Check row; when the old app's file is there, it first brings over every old bond, payment and goal with equal counts and equal paise totals, names each row that cannot come over in an Alert, keeps the old file as `legacy-bonds.db` and removes the old Google tokens from it.
- **Non-goals:**
  1. Showing the brought-over data — the Watchlist, Portfolio, Payouts and Goals features (FEAT-009 and the features after it).
  2. Fetching fresh bond facts for the imported bonds — FEAT-237 Fetch merge, on the owner's first Fetch or refresh (DBC-12: no fetch at engine start).
  3. Connecting Google again — the owner does it in Settings; every old `gmail_` key (the tokens and the client secret) is removed, never copied.
  4. Restoring a Google Drive backup — the backup and restore features.
  5. Deleting `legacy-bonds.db` — the app never deletes it (legacy import §2).
  6. Any later schema upgrade — the migrations of `tools/db-changelog/migrate.py`, which run after this feature.
  7. Exporting or sharing anything (DC-011).

## 2. Acceptance criteria

### Terms used in the criteria

- **Old file:** `files/bonds.db` whose `application_id` is 0 and which holds the tables `bonds` and `payment_ledger` (the old app 1.0.8 to 1.0.12, `legacy/src/db.py`).
- **Our file:** `files/bonds.db` whose `application_id` is the new app's (`tools/db-changelog/migrate.py`).
- **Foreign file:** a `files/bonds.db` that is neither the old file nor our file.
- **Starting rows:** the 11 Data Source rows of `design/db/seed-data-plan.json` (NSDL to SEBI, merge priority 1 to 11), one App Settings row with its defaults and a new install key, and one Update Check row with status `notChecked`.
- **Missing and unreadable:** a detail is missing when the old cell is empty (NULL or blank). A value that is there but cannot be read — a date not in the form YYYY-MM-DD or not a real date, an amount or quantity that is not a number — is unreadable, never missing.
- **Old Google keys:** every `alert_prefs` row of the old file whose key starts with `gmail_`; the old app writes six: `gmail_access_token`, `gmail_refresh_token`, `gmail_token_expiry`, `gmail_user`, `gmail_client_id` and `gmail_client_secret`.
- **Rows that do not fit:** the cases of legacy import §4 — a bond with an unreadable date, amount or quantity, a bond without a valid ISIN, a second unfinished bought bond of one company, a watched bond of a company with a bought one, a goal without its dates or amount.
- **Finished bond:** an old bought bond whose end date (or maturity date) is on or before the import day — the old app's own rule "Matured" (`legacy/src/engine.py`).
- **Alert copy of the import (exact, English):** title "Not brought over from the old app" with the message "Old bond <ISIN>: <reason>. Please add it by hand." or "Old goal <name>: <reason>. Please add it by hand."; reasons: "the ISIN is not valid", "the <field> \"<value>\" is not a date", "the <field> \"<value>\" is not a number", "the <field> \"<value>\" is below 0", "its company already has a bought bond that is not finished", "the new app's rule <rule> refuses it", "a paid payment of the month \"<month>\" cannot be read", for a goal "the name is missing", "the monthly amount is missing", "the dates are missing" or "the end date is not after the start date"; <field> is one of purchase date, start date, end date, maturity date, amount, quantity, watch investment, face value, coupon, expected yield, monthly amount; "not a number" also covers NaN and infinity, and "not a date" any text after the date other than a time. Title "Please complete this bond" with the message "<ISIN> came in as a Watchlist entry: <what> in the old app. Move it to the Portfolio; its <n> recorded payment(s) come(s) with it.", where <what> is one of "the purchase date was missing", "the amount was missing", "the quantity was missing", "the quantity was 0", "the quantity was not a whole number".
- **Paise total:** the sum of every money value in whole paise (rupees × 100, exact decimal, half up), per table.
- **Start budget:** a start that runs migrations answers its health check within 10 s on the reference phone (NFR-REL-005; `design/backend/runtime-config/runtime-detail.json` S10-L3-5.3); the app shell waits up to 15 s for that first answer, then shows the start-up error. The job's own timeout of 1 minute (`design/backend/async-jobs/async-catalog.json`, job `firstStart`) is only an outer limit.
- **Fault screen copy:** "We could not open the app right now." with the button "Try again" and the help line of the locked board (`design/frontend/stitch/confirmed/app-start/fault.html`); while the flag DRIVE_BACKUP is off no backup can exist, so the help line is "Do not remove the app: this deletes your saved data." (`app_start_design_notes.md`, confirmed by the Developer 2026-12-20).

### Functional requirements

Each requirement is one behaviour, numbered inside this spec, and realised by the acceptance criteria named in its row. Type: all are functional; the numbers they depend on live in the NFR, security and constraint documents named in the header.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-236.FR-001 | When the engine starts and finds no `files/bonds.db`, the engine shall create our file and write the starting rows before it opens the port. | Must | job firstStart; seed-data-plan | no | every later feature reads these rows | Draft | test | AC-1 |
| FEAT-236.FR-002 | When the starting rows already exist, the engine shall write no second copy of any of them. | Must | job firstStart idempotency | no | a start after a stop never doubles a row | Draft | test | AC-2 |
| FEAT-236.FR-003 | When the engine finds the old file, the engine shall bring over every old bond, paid payment and goal into a new file in one transaction, before the migrations run. | Must | DC-018, NFR-CMP-002, legacy import §2 | no | the update keeps every row of the owner's data | Draft | test | AC-3 |
| FEAT-236.FR-004 | Before the import commits, the engine shall check that every old row is either brought over or named as a row that does not fit, and that the paise totals agree; on any difference it shall roll back. | Must | legacy import §2 step 4 | no | a silent loss of money rows is never possible | Draft | test | AC-3, AC-6 |
| FEAT-236.FR-005 | When the import commits, the engine shall keep the old file as `legacy-bonds.db` and remove every old Google key from it, with or without a value, so that no byte of them stays in it. | Must | legacy import §2 steps 5 and 6 | yes — from SEC-01 | the old file stays as a safety copy without secrets | Draft | test | AC-3 |
| FEAT-236.FR-006 | If a row does not fit, then the engine shall leave it in `legacy-bonds.db` and write one Alert that names it and the reason. | Must | legacy import §4 and §6 | no | no row is dropped without the owner knowing | Draft | test | AC-4, AC-8 |
| FEAT-236.FR-007 | If a bought bond lacks its purchase date, quantity or amount, or holds a part of a unit, then the engine shall bring it over as a Watchlist Entry and write one Alert that names it and the number of its recorded payments. | Must | legacy import §4, approved 2026-12-20 | no | the owner moves it to the Portfolio with the right values and the payments come with it | Draft | test | AC-5 |
| FEAT-236.FR-008 | If the engine stops at any step of the import, then at the next start it shall finish the import from the file names it finds, without bringing any row over twice. | Must | legacy import §2 table | yes — from NFR-REL-001 | a kill during the first start never loses or doubles a row | Draft | test | AC-7 |
| FEAT-236.FR-009 | If `files/bonds.db` is a foreign file, or the import check fails, then the engine shall change no file and the app shall show the fault screen. | Must | legacy import §2 steps 2 and 4 | no | an unknown file is never overwritten | Draft | test | AC-6 |
| FEAT-236.FR-010 | When the first start ends, the engine shall write one `job_finished` log event with the job type `firstStart` and the counts it created and brought over, and no ISIN, name or amount. | Should | NFR-OBS-001 log rules | yes — from the log rules | the Developer can read what happened from the log on the phone | Draft | test | AC-1, AC-3, XC-4 |
| FEAT-236.FR-011 | When an old bought bond is finished, the engine shall record its last paid payment as the final exit (`maturityRedemption`, principal 0, the note "From the old app; the principal was not recorded there"); a finished bond without any paid payment shall stay unfinished. | Must | legacy import §4 | yes — from DBC-01 | without the final exit the bond would block its company for ever | Draft | test | AC-8 |
| FEAT-236.FR-012 | When an old bought amount is above the company maximum (the company limit plus its buffer of 5,000 rupees, DBC-05), the engine shall record the override with the old amount and the import time. | Should | legacy import §4, DBC-06 | no | the purchase already happened; the limit applies to new purchases | Draft | test | AC-8 |

Status moves Draft → Implemented → Partial → Verified only when the mapped test cases pass on a named build (§8 Results, traceability matrix). An edited requirement raises the spec version and marks its cases "reassess"; a split or merged requirement gets new numbers and the old ones are retired, never reused.

### Acceptance criteria

1. **FEAT-236.AC-1 Fresh install** (FR-001, FR-010) — Given the app's files folder holds no `bonds.db`, when the engine starts, then within the start budget (1) our file exists, (2) it holds 11 Data Source rows with merge priority 1 to 11, exactly 1 App Settings row with a 26-character install key and exactly 1 Update Check row with status `notChecked`, (3) no bond, goal, payment or Alert row exists, and (4) the health check answers 200 with status ok. Data: C E-data_source.priority_rank, C E-app_settings.install_key, C E-update_check.check_status; seed-data-plan, rule P6.
2. **FEAT-236.AC-2 Second start** (FR-002) — Given our file after the first start of AC-3 (5 Holdings, 7 Monthly Payments), when the engine starts again, then (1) the counts stay 11 Data Source rows, 1 App Settings row and 1 Update Check row, (2) the install key is the same as before, and (3) every Holding and Monthly Payment row is unchanged, value for value. Data: R E-data_source.priority_rank, R E-app_settings.install_key, R E-holding.invested_minor; job firstStart idempotency.
3. **FEAT-236.AC-3 Update over the old app** (FR-003, FR-004, FR-005, FR-010) — Given the old file holds 5 bought bonds, 2 watched bonds, 7 paid payments and 2 goals that all fit, when the engine starts, then within the start budget (1) our file holds 5 Holdings, 7 Bond Positions, 7 Monthly Payments and 2 Goals, (2) the paise totals of invested amounts and received payments equal the old totals, (3) the old file is renamed `legacy-bonds.db` and holds no `gmail_` key, and (4) no Alert is written. Data: C E-issuer_company.company_name, C E-bond_instrument.isin, C E-watchlist_entry.bond_position_id, C E-holding.invested_minor, C E-monthly_payment.received_minor, C E-goal.goal_name; legacy import §3, rules B1, B4, B17.
4. **FEAT-236.AC-4 Rows that do not fit** (FR-006) — Given the old file holds 4 bonds that fit, 1 bond with the ISIN INE000A0000X (its last character is not a digit) and the goal "House" without a monthly amount, when the engine starts, then (1) the 4 bonds are brought over, (2) the bad bond and the goal stay in `legacy-bonds.db`, and (3) exactly 2 Alerts are written with the title "Not brought over from the old app", one with the message "Old bond INE000A0000X: the ISIN is not valid. Please add it by hand." and one with "Old goal House: the monthly amount is missing. Please add it by hand." Data: C E-alert.title, C E-alert.message; legacy import §4.
5. **FEAT-236.AC-5 Bought bond with a missing detail** (FR-007) — Given the old file holds a bought bond INE601U07236 with no purchase date and 3 paid payments, when the engine starts, then (1) INE601U07236 is a Watchlist Entry and not a Holding, (2) its 3 payments stay in `legacy-bonds.db`, and (3) one Alert has the title "Please complete this bond" and the message "INE601U07236 came in as a Watchlist entry: the purchase date was missing in the old app. Move it to the Portfolio; its 3 recorded payments come with it." A bought bond with a quantity of 2.5 gets the same Alert with "the quantity was not a whole number" in place of "the purchase date was missing". Data: C E-watchlist_entry.bond_position_id, C E-alert.message; legacy import §4, approved by the Developer 2026-12-20.
6. **FEAT-236.AC-6 File the engine cannot use** (FR-004, FR-009) — Given `files/bonds.db` is a foreign file, or a test makes the import count check fail, when the engine starts, then (1) `files/bonds.db` keeps its exact bytes (same SHA-256), (2) no `legacy-bonds.db` is written and no `bonds.new.db` is left, and (3) the app shows the fault screen copy. Data: none — nothing stays written: `bonds.new.db` is rolled back and removed; the engine stops before the port opens.
7. **FEAT-236.AC-7 Stop during the import** (FR-008) — Given the old file of AC-3, when the engine is stopped after each one of the import steps 3, 4, 5 and 6 (once for each of the six stop points named in TC-15) and then started again, then after the last start (1) the counts and paise totals equal those of AC-3, (2) no row exists twice, and (3) `legacy-bonds.db` holds no `gmail_` key. Data: C E-holding.invested_minor, C E-monthly_payment.received_minor; legacy import §2 file-name table.
8. **FEAT-236.AC-8 Old rows that meet the new rules** (FR-006, FR-011, FR-012) — Given the old file holds the finished bought bond INE444D07013 (end date 2026-02-01) with the paid payments of 230.40 and 30,230.40 rupees, the bought bond INE222B07017 of 2,50,000.75 rupees, the bought bond INE111A07014, a second unfinished bought bond INE111A07022 of the same company and the watched bond INE111A07030 of that company, when the engine starts, then (1) the payment of 30,230.40 rupees of INE444D07013 is a Monthly Payment of type `maturityRedemption` with principal 0 and the note "From the old app; the principal was not recorded there", (2) the Bond Position of INE222B07017 records the override of 25,000,075 paise, (3) INE111A07022 and INE111A07030 stay in `legacy-bonds.db`, each named in an Alert "Not brought over from the old app" whose message ends "its company already has a bought bond that is not finished. Please add it by hand." Data: C E-monthly_payment.payment_type, C E-monthly_payment.principal_minor, C E-bond_position.limit_override_minor, C E-alert.message; legacy import §4 and §6, rules DBC-01, DBC-06.

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-236.XC-1 | SEC-01 | Given the project source tree, when the import-boundary check runs, then (1) it finds no Flutter file that opens `bonds.db`, `bonds.new.db` or `legacy-bonds.db`, and (2) the import code lives only in the engine. |
| FEAT-236.XC-2 | SEC-18 | Given an old bond whose ISIN, date, amount or quantity does not pass the engine's checks (pattern and check digit, a real date in the form YYYY-MM-DD, an amount or quantity that is a number and not below 0), when the import reads it, then (1) the row stays in `legacy-bonds.db` and is named in an Alert "Not brought over from the old app" that quotes the value, and (2) no value is invented or changed to make it pass; an amount of exactly 0 is a value and comes over. |
| FEAT-236.XC-3 | privacy (SEC-01) | Given the old file holds the six old Google keys, five with a value and `gmail_user` empty, when the import has finished, then (1) no key that starts with `gmail_` is in `legacy-bonds.db`, (2) a byte search of `legacy-bonds.db` finds none of the values, and (3) the App Settings e-mail address is empty. |
| FEAT-236.XC-4 | audit (NFR-OBS-001) | Given any first start, when it ends, then (1) the engine log holds one `job_finished` event with the job type `firstStart` and its counts — one per table and `notBroughtOver`, the number of rows that did not fit — and (2) no ISIN, company name, goal name or amount appears in it — neither of a row that came over nor of one that stays. |
| FEAT-236.XC-5 | performance (NFR-REL-005, NFR-CAP-001) | Given an old file at the data volume of NFR-CAP-001 (500 bonds and 10,000 ledger rows: here 10,000 paid payments, with 20 goals), when the engine starts 20 times on the reference phone, each time from a fresh copy of that file, then (1) the health check answers 200 within 10 s in every one of the 20 starts (the worst case, as NFR-REL-005 measures it); the shell's 15 s wait is not a target. |
| FEAT-236.XC-6 | reliability (NFR-REL-001) | Given the import is running, when the process is killed at a random moment, then (1) after the next start the counts and paise totals equal those of an import without a kill. |
| FEAT-236.XC-7 | accessibility | none — the feature has no screen of its own; the fault screen is the app shell's, built from the locked board. |

### Criteria that do not apply

- **Copy and localisation:** the app is English only (Test Plan §9.5); the Alert texts of AC-4, AC-5 and AC-8, the payment note of AC-8 and the fault screen copy are the exact English copy.
- **Defaults:** the App Settings defaults are the column defaults of `design/db/schema.sql` (company limit 10,000,000 paise with a buffer of 500,000 paise).
- **Lists:** none — the feature shows no list.
- **Notifications:** the Alerts of AC-4, AC-5 and AC-8 are rows in the Alerts list; no e-mail is sent (no Google connection exists at this point).
- **Destructive actions:** none for the owner — the old file is renamed, never deleted; only the old Google keys are removed from it.
- **Event-driven system behaviour:** written in EARS as FR-001 to FR-012 above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker** (must pass before release), **Accepted risk** (known, owner named) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | The old file exists with the old tables and no row in them. | Our file with the starting rows only; `legacy-bonds.db` kept; no Alert. | Blocker |
| 2 | Duplicate | The old file holds two unfinished bought bonds of one company. | The one bought first comes over; the other stays and is named in an Alert (legacy import §6, DBC-01; AC-8). | Blocker |
| 3 | Permission | The files folder cannot be written. | The settings check refuses the folder before the log or the database opens: `startup_failed` with the key `DKBT_DATA_DIR`, exit code 2; no file is created; the shell shows its start-up error (TC-2). | Blocker |
| 4 | Outside-call failure | — | Not applicable — the first start makes no outside call (works offline). | Not applicable |
| 5 | Concurrency | The app shell polls the health check while the import runs. | The port is not open yet, so the shell gets "connection refused", which it treats as starting (`runtime-detail.json` S10-L3-5.2); no request reaches a table before the import and the migrations end. | Blocker |
| 6 | Boundary values | A payment of 0.01 rupees, an amount of 10,000,000.005 rupees and a coupon of 8.125 percent. | 1 paisa; 1,000,000,001 paise (half up); 81,250 in coupon units (percent × 10,000). | Blocker |
| 7 | Malformed data | An old purchase date "31-02-2026" and an amount "abc". | Each value is unreadable, not missing: the row does not fit, stays in `legacy-bonds.db` and is named in an Alert "Not brought over from the old app" (XC-2); it never becomes a Watchlist Entry. | Blocker |
| 8 | Timing and interruption | The process is killed between the two renames of step 5. | The next start finds `legacy-bonds.db` and `bonds.new.db` and does the second rename (AC-7). | Blocker |
| 9 | Special characters | A company name with "&", an apostrophe and a Hindi word; an ISIN in lower case with spaces. | Names come over byte for byte; the ISIN is trimmed and turned to capitals before the check. | Blocker |
| 10 | Three kinds of empty | An old bond with rating NULL, broker "" and no `credit_day` column value. | Each comes over as an empty value of the new column; none is invented. | Blocker |
| 11 | Time | An old `created_at` of "2024-03-10 23:59:59" and an empty `created_at`. | UTC milliseconds of that time; the import time for the empty one. | Blocker |
| 12 | Must-not rules | — | The engine must not delete `legacy-bonds.db`, must not copy an old Google key, must not invent a value, must not import twice and must not open the port before the first start ends. Each is tested by counting rows and reading the files after the start. | Blocker |
| 13 | Blockers versus accepted risks | An old app version older than 1.0.8 (signed with a debug key, legacy import §1). | It cannot be updated in place; the owner installs the new app beside it after a manual copy. | Accepted risk — owner: the Developer; 1.0.7 was a test build |
| 14 | State check | Each of: no file, our file, old file, old file plus `bonds.new.db`, `legacy-bonds.db` plus `bonds.new.db`, foreign file. | The actions of the legacy import §2 table: create, start, import, import again, second rename, fault screen. | Blocker |
| 15 | Network loss mid-action | — | Not applicable — no network is used. | Not applicable |
| 16 | Scale limits | 500 bonds, 10,000 paid payments and 20 goals in the old file (NFR-CAP-001). | Ready within 10 s in the worst of 20 starts (XC-5). | Blocker |
| 17 | Role change mid-session | — | Not applicable — one owner, one role, and the first start has no session. | Not applicable |
| 18 | Partial success | 9 bonds fit and 1 does not. | The 9 come over in the same transaction; the 1 is named in an Alert; the counts check passes because the 1 is on the list. | Blocker |
| 19 | Combined conditions | A killed import of an old file that also holds a row that does not fit. | After the next start: one Alert for that row, not two. | Blocker |
| 20 | Error copy | — | The exact texts are in §2: the fault screen copy and the Alert texts of AC-4, AC-5 and AC-8 and the payment note of AC-8. | Blocker |
| 21 | Offline and sync conflict | The phone is offline at the first start. | The first start completes; nothing waits for the network. | Blocker |
| 22 | App lifecycle | Android stops the app in the background during the import (DC-005). | Same as a kill: the next start finishes the import (AC-7). | Blocker |
| 23 | Rate limit reached | — | Not applicable — no outside call. | Not applicable |
| 24 | Edit conflict | — | Not applicable — no screen edits a row during the first start; the port opens after it. | Not applicable |
| 25 | Other user's data | — | Not applicable — one owner on one phone. | Not applicable |
| 26 | Deep link into the feature | — | Not applicable — an engine job has no deep link. | Not applicable |
| 27 | Old app version | The old app 1.0.8, 1.0.9 or 1.0.12 is updated to the new app. | Each one imports with equal counts and paise totals (legacy import §5 tests; TC-27). | Blocker |

## 4. Business rules and dependencies

### Business rules

The rules live once in the global catalog (`design/db/coverage/business-rules.json`, from the core data rules `docs/planning/db_claude_core_rules_psrs_20261209.json`); this feature obeys these, owned by the Developer:

| Rule or constraint | Statement | Where this feature meets it |
|---|---|---|
| DBC-01 (rule B1) | One unfinished bought bond per company. | §3 row 2; legacy import §6 |
| DBC-05, DBC-06 | The company maximum is the company limit plus its buffer; a purchase above it records an override. | an old amount above the company maximum comes over with the override recorded (legacy import §4, FR-012, AC-8) |
| DBC-28 | Official bond facts come from a data source; the next fetch replaces the imported ones. | `field_sources` = `{"all":"oldApp"}` (legacy import §3) |
| DC-018 | The first release updates the old app in place and keeps every row. | FR-003, FR-004; AC-3 |
| B4 | The Move from the Watchlist to the Portfolio is one-way; its time is written once. | a bought bond with a missing detail comes in as a Watchlist Entry (AC-5); its payments come in with the owner's Move |
| B17 | Nothing is recorded after a recorded final exit; at most one final exit per holding. | the last payment of a finished bond is its final exit (AC-8) |

### Dependencies

| Operation | Features that use it |
|---|---|
| none | — |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `data_source` C | `createBond`, `lookupIsin`, `searchEntities` |
| `app_settings` C | `autoFetchConsent`, `autoFetchSync`, `checkExtraLock`, `createBackup`, `disconnectDrive`, `disconnectGmail`, `dismissAlert`, `getAbout`, `getAlerts`, `getBond`, `getBonds`, `getDashboard`, `getGoals`, `getPrefs`, `listBackups`, `oauthCallback`, `removeExtraLock`, `restoreBackup`, `setExtraLock`, `setWatchSort`, `startDriveConnect`, `startGmailConnect`, `testEmailAlert`, `triggerSync`, `updatePrefs` |
| `update_check` C | `checkUpdates`, `disconnectGmail`, `dismissUpdate`, `getAbout`, `oauthCallback`, `retryFeedback`, `sendFeedback`, `startGmailConnect` |
| `issuer_company` C | `applyLookup`, `createBond`, `deleteWatchBond`, `getBondDetail`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getWatchDetail`, `lookupIsin`, `searchEntities` |
| `bond_instrument` C | `applyLookup`, `createBond`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getSyncState`, `getWatchDetail`, `getWatchMonths`, `lookupIsin`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `setWatchSort`, `triggerSync`, `updateBond` |
| `instrument_rating` C | `createBond`, `deleteWatchBond`, `getWatchDetail`, `lookupIsin`, `searchEntities` |
| `goal` C | `archiveGoal`, `createGoal`, `getBondFacts`, `getGoalDetail`, `getGoals`, `moveBond`, `searchEntities`, `updateGoal` |
| `bond_position` C | `createBond`, `deleteWatchBond`, `getBondFacts`, `getBondHistory`, `getBonds`, `getDashboard`, `getGoalDetail`, `getGoals`, `getWatchDetail`, `getWatchMonths`, `lookupIsin`, `moveBond`, `searchEntities`, `setWatchSort`, `updateBond` |
| `watchlist_entry` C | `createBond`, `deleteWatchBond`, `getAlerts`, `getBonds`, `getDashboard`, `getWatchDetail`, `moveBond`, `searchEntities`, `setWatchSort` |
| `holding` C | `createBond`, `getAlert`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getGoalDetail`, `getGoals`, `getPayments`, `moveBond`, `searchEntities`, `updatePayment` |
| `monthly_payment` C | `applyLookup`, `archiveGoal`, `autoFetchConsent`, `autoFetchSync`, `checkExtraLock`, `clearAlerts`, `createBackup`, `createBond`, `createGoal`, `createPayment`, `disconnectDrive`, `disconnectGmail`, `dismissAlert`, `dismissUpdate`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getGoalDetail`, `getGoals`, `getPayments`, `markAllAlertsRead`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `removeExtraLock`, `removeInvalidBond`, `restoreBackup`, `retryFeedback`, `searchEntities`, `sendFeedback`, `setExtraLock`, `setListingStatus`, `setWatchSort`, `testEmailAlert`, `triggerSync`, `updateBond`, `updateGoal`, `updatePayment`, `updatePrefs` |
| `alert` C | `clearAlerts`, `dismissAlert`, `getAbout`, `getAlert`, `getAlerts`, `getBond`, `getBonds`, `getDashboard`, `getGoals`, `getPrefs`, `markAllAlertsRead`, `triggerSync`, `updatePrefs` |

| depends on → | FEAT-236 |
|---|---|
| FEAT-236 | — |

Clients of the contract this feature uses: none — an engine job that runs before the port opens; the app shell only waits for the health check.

What crosses each link, and whether this feature's change crosses it:

- **The features after it** (FEAT-231, FEAT-234, FEAT-237 and every page feature): they read the rows this feature creates. This feature writes them in the shape of the locked schema and changes no column or rule, so no reader sees a different shape.
- **Shared tables:** the operations listed above read or write the same tables later; this feature runs before any of them can run, because the port opens after it.

Result: no dependent is affected.

## 5. Paths

### Happy path

The owner updates the old app to the new app, opens it, and the engine brings over the old data and creates its starting rows.

- **Starting state:** the old app 1.0.8, 1.0.9 or 1.0.12 is installed with its `files/bonds.db`; the new app was installed over it as an update (same application id and signing key); the app shell starts the engine with its start environment.
- **Steps:**
  1. The engine reads its settings and starts its log.
  2. The engine looks at `files/bonds.db` and finds the old file.
  3. The engine deletes a left-over `bonds.new.db`, creates it with the schema, opens the old file read-only and copies every row in one transaction.
  4. The engine checks the counts and the paise totals and commits.
  5. The engine closes both files and renames `bonds.db` to `legacy-bonds.db` and `bonds.new.db` to `bonds.db`.
  6. The engine removes every old Google key from `legacy-bonds.db` with secure delete.
  7. The engine opens our file, runs the migrations and writes the starting rows that are still missing.
  8. The engine writes the `job_finished` log event of the job `firstStart`, makes the nonce and opens the port.
- **Finished when:** our file holds every old row that fits and the starting rows, each row that does not fit is named in an Alert, `legacy-bonds.db` holds no old Google key, and the health check answers 200 with status ok.

### Alternate routes (still a successful outcome)

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 Fresh install | no `files/bonds.db` | steps 1, 7, 8 | our file with the starting rows only |
| A2 Normal start | our file | steps 1, 7, 8; step 7 writes nothing new | unchanged data |
| A3 Finish an import | old file with `bonds.new.db`, or `legacy-bonds.db` with `bonds.new.db`, or an old Google key still in `legacy-bonds.db` | the step that the legacy import §2 table names, then on | as the happy path |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | the start environment lacks a value | `Settings.from_env` raises | the fault screen copy | tap "Try again" |
| 2 | a foreign file | neither our id nor the old tables | the fault screen copy | tap "Try again"; follow the help line |
| 3 | a disk or SQLite error | the write raises | the fault screen copy; the old file unchanged | tap "Try again" |
| 4 | the count or paise check fails | a difference after the copy | the fault screen copy; rolled back, the old file unchanged | send feedback from the next working start; the Developer reads the log |
| 5 | killed between the renames | the file names at the next start | nothing — the next start does the second rename | open the app again |
| 6 | killed before the old Google keys are removed | `gmail_` keys still in `legacy-bonds.db` | nothing — the next start removes them | open the app again |
| 7 | a migration fails | `migrate.MigrationError` | the fault screen copy; our file unchanged (migrate rolls back) | tap "Try again" |
| 8 | the port is taken | Waitress cannot bind | the fault screen copy | tap "Try again" |

### Failures the app handles

The engine ends with a non-zero exit code and the log event `startup_failed` or `db_open_failed`; the app shell then shows the fault screen with "Try again". No failure leaves a half-written file in place: the import writes only `bonds.new.db` until its commit, and the renames follow the legacy import §2 table.

### Screen states

| State | Shown |
|---|---|
| Idle | none — the feature has no screen; the shell shows the start screen of the locked board |
| Loading | the start screen of the locked board while the port is not open yet: the shell gets "connection refused" and treats it as starting (`runtime-detail.json` S10-L3-5.2) |
| Empty | none — a fresh install opens the empty Watchlist (other features) |
| Error | the fault screen copy with "Try again" |
| Partial | none — rows that do not fit show as Alerts in the Alerts list (other features) |
| Success | the first page of the app (other features) |
| Conflict | none — no screen edits a row during the first start |
| Offline | none — the first start works offline |

### Flow diagram

```mermaid
stateDiagram-v2
    [*] --> Look: engine starts
    Look --> Create: no bonds.db
    Look --> Open: our file
    Look --> Import: old file, or old file with bonds.new.db
    Look --> Rename2: legacy-bonds.db with bonds.new.db
    Look --> Fault: foreign file
    Import --> Check: rows copied
    Check --> Fault: counts or totals differ, rolled back
    Check --> Rename1: committed
    Rename1 --> Rename2: bonds.db to legacy-bonds.db
    Rename2 --> Tokens: bonds.new.db to bonds.db
    Tokens --> Open: old Google keys removed
    Create --> Open: our file created
    Open --> Seed: migrations run
    Seed --> Ready: starting rows written once
    Ready --> [*]: port opens
    Fault --> [*]: fault screen
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The owner closes the app during the first start: Android stops the engine; the next start continues from the file names (AC-7). |
| Prerequisites | The new app is installed as an update of the old one (same application id and signing key, legacy import §1); otherwise the old file is not in the app's folder and the start is a fresh install. |
| Multi-actor steps | Two actors: the app shell (starts the engine, shows the start or fault screen) and the engine (does the work). The owner does nothing until the first page shows. |
| Timing and expiry | The start budget is 10 s (NFR-REL-005); the start screen shows until the health check answers 200, and the shell shows its start-up error after 15 s without an answer or when the engine ends with a fault. |
| Reversal | None in the app: the import keeps `legacy-bonds.db`, so the Developer can re-run the import from it by hand if a defect is found. |
| Cross-device continuation | Not supported: the data stays on one phone; a Drive backup is a separate feature. |
| End states | Fresh (starting rows only) · Imported (old rows plus starting rows, Alerts for rows that do not fit) · Unchanged (a normal start) · Fault (no file changed, fault screen). |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner; the engine acts for the system and no screen is involved.
- **New versus returning owner:** a new owner gets a fresh install (route A1); an owner of the old app gets the import (happy path); the same rules apply to both.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| none from the owner | — | the feature reads the old file only | `legacy-bonds.db` (kept, not in the Drive backup) and the tables of the header |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | C E-data_source.priority_rank, C E-app_settings.install_key, C E-update_check.check_status; seed-data-plan, rule P6. |
| AC-2 | R E-data_source.priority_rank, R E-app_settings.install_key, R E-holding.invested_minor; job firstStart idempotency. |
| AC-3 | C E-issuer_company.company_name, C E-bond_instrument.isin, C E-watchlist_entry.bond_position_id, C E-holding.invested_minor, C E-monthly_payment.received_minor, C E-goal.goal_name; legacy import §3, rules B1, B4, B17. |
| AC-4 | C E-alert.title, C E-alert.message; legacy import §4. |
| AC-5 | C E-watchlist_entry.bond_position_id, C E-alert.message; legacy import §4, approved by the Developer 2026-12-20. |
| AC-6 | none — nothing stays written: `bonds.new.db` is rolled back and removed; the engine stops before the port opens. |
| AC-7 | C E-holding.invested_minor, C E-monthly_payment.received_minor; legacy import §2 file-name table. |
| AC-8 | C E-monthly_payment.payment_type, C E-monthly_payment.principal_minor, C E-bond_position.limit_override_minor, C E-alert.message; legacy import §4 and §6, rules DBC-01, DBC-06. |

### New data elements

None — the feature adds no table, column or stored field (`design/db/coverage/data-requirements-inventory.json` unchanged); CR-022 only lists the import's table writes in the coverage lists.

### History and deletion

`legacy-bonds.db` is kept for good as the safety copy and is never part of the Drive backup; the 30 days of a copy before a database update (DBC-49) do not count for it. The Alert "Please complete this bond" goes with its bond (DBC-32, FEAT-237). The imported rows follow the retention of their tables (`design/db/governance/retention-and-erasure.json`). The old Google keys (tokens and client secret) are deleted with secure delete and a vacuum, so no byte of them stays.

### Error paths, their tests and safe answers

Every row of the §5 error table gets its own test case in §8; the only text the owner sees is the fault screen copy or an Alert text of §2, so no path, stack trace or SQL reaches the screen.

## 8. Test cases

Every test case verifies exactly one criterion. Common to all cases unless a row says otherwise: **owner** the Developer; **test data** synthetic only, never a real `bonds.db` — old files built by the test with the old schema of `legacy/src/db.py` (read only, the way `design/db/verification/legacy_import_proof.py` builds them); **setup** an empty temporary files folder per case; **after** the folder is deleted. Automated cases live in `apps/backend/tests/` and carry the IDs in their names (for example `test_FEAT236_AC1_TC1_fresh_install`); manual cases live here.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-236.TC-1 | AC-1 | positive | an empty files folder | 1. Start the engine. | our file holds 11 Data Source rows, 1 App Settings row, 1 Update Check row `notChecked`; no bond, goal, payment or Alert row; the health check answers 200 with status ok | integration | feature, regression · automated | critical |
| FEAT-236.TC-2 | AC-1 | negative | a files folder that the engine cannot write | 1. Start the engine the way the app starts it. | exit code 2 (`startup_failed`, key `DKBT_DATA_DIR`) before the port opens; the folder stays empty | integration | feature · automated | scheduled |
| FEAT-236.TC-3 | AC-2 | positive | our file after the first start of TC-5 | 1. Start the engine again. | 11, 1 and 1 rows; the same install key; every Holding and Monthly Payment row unchanged | integration | feature, regression · automated | critical |
| FEAT-236.TC-4 | AC-2 | negative | our file from which the test deleted 2 Data Source rows | 1. Start the engine. | the 2 missing rows are written again; the other 9 are unchanged, value for value; still 1 App Settings row | integration | feature · automated | scheduled |
| FEAT-236.TC-5 | AC-3 | positive | an old file with 5 bought bonds, 2 watched bonds, 7 paid payments and 2 goals | 1. Start the engine. | 5 Holdings, 7 Bond Positions, 7 Monthly Payments, 2 Goals; paise totals equal; `legacy-bonds.db` with no `gmail_` key; 0 Alerts | integration | feature, regression · automated | critical |
| FEAT-236.TC-6 | AC-3 | boundary | an old file with a payment of 0.01 rupees, an amount of 10,000,000.005 rupees and a coupon of 8.125 percent | 1. Start the engine. | 1 paisa, 1,000,000,001 paise and 81,250 coupon units | unit | feature · automated | critical |
| FEAT-236.TC-7 | AC-3 | negative | an old file with an open month (amount typed, paid 0) | 1. Start the engine. | the open month is not a Monthly Payment; the counts check still passes | integration | feature · automated | scheduled |
| FEAT-236.TC-8 | AC-4 | positive | an old file with 4 good bonds, 1 bond INE000A0000X and the goal "House" without a monthly amount | 1. Start the engine. | 4 bonds brought over; 2 Alerts with the exact texts of AC-4; both rows still in `legacy-bonds.db` | integration | feature, regression · automated | critical |
| FEAT-236.TC-9 | AC-4 | negative | an old file with only good rows | 1. Start the engine. | 0 Alerts | integration | feature · automated | scheduled |
| FEAT-236.TC-10 | AC-5 | positive | an old bought bond INE601U07236 without purchase date and with 3 paid payments | 1. Start the engine. | a Watchlist Entry, no Holding; the Alert text of AC-5 with "3 recorded payments" | integration | feature, regression · automated | critical |
| FEAT-236.TC-11 | AC-5 | negative | an old bought bond with a quantity of 2.5 units | 1. Start the engine. | a Watchlist Entry, no Holding; the AC-5 Alert with "the quantity was not a whole number" | integration | feature · automated | scheduled |
| FEAT-236.TC-12 | AC-6 | positive | a foreign `bonds.db` (other application id, no old tables) | 1. Start the engine. | the file's SHA-256 is unchanged; no `legacy-bonds.db`, no `bonds.new.db`; the engine ends with `db_open_failed` | integration | feature, regression · automated | critical |
| FEAT-236.TC-13 | AC-6 | negative | an old file and a test hook that forgets one row that does not fit, so the check finds a difference | 1. Start the engine. | rolled back: the old file's SHA-256 is unchanged; no `legacy-bonds.db` and no `bonds.new.db`; the engine ends with exit code 3 and the `db_open_failed` event | integration | feature · automated | critical |
| FEAT-236.TC-14 | AC-6 | positive | the app with a foreign `bonds.db` on the phone | 1. Open the app. | the fault screen copy and "Try again" show | manual | feature · manual only | scheduled |
| FEAT-236.TC-15 | AC-7 | positive | the old file of TC-5 and a stop hook at each of the six stop points: new file made, in the import, import done, between the renames, renamed, keys removed | 1. Start the engine once per stop. 2. Start it twice without a stop. | invested and received paise totals and the counts of TC-5; no row twice; no `gmail_` key | integration | feature, regression · automated | critical |
| FEAT-236.TC-16 | AC-7 | negative | `legacy-bonds.db` and `bonds.new.db`, no `bonds.db` | 1. Start the engine. | the second rename is done; nothing is imported again | integration | feature · automated | critical |
| FEAT-236.TC-17 | XC-1 | positive | the project source tree | 1. Run the import-boundary check. | 0 Flutter files open `bonds.db`, `bonds.new.db` or `legacy-bonds.db` | static | regression · automated | critical |
| FEAT-236.TC-18 | XC-1 | negative | a test copy of the tree with one planted Dart file that opens `legacy-bonds.db` | 1. Run the import-boundary check. | exactly 1 violation, naming the planted file | static | regression · automated | critical |
| FEAT-236.TC-19 | XC-2 | negative | an old bought bond with the purchase date "31-02-2026" and one with the amount "abc" | 1. Start the engine. | no Bond Position and no Watchlist Entry; both stay in `legacy-bonds.db`; 2 Alerts "Not brought over from the old app" | integration | feature · automated | critical |
| FEAT-236.TC-20 | XC-3 | negative | an old file with the six old Google keys, five holding known test values and `gmail_user` empty | 1. Start the engine. 2. Search the bytes of `legacy-bonds.db` for each value. | no key and no value found; the App Settings e-mail address is empty | integration | regression · automated | critical |
| FEAT-236.TC-21 | XC-4 | positive | the old file of TC-8 | 1. Start the engine. 2. Read the log. | one `job_finished` event of `firstStart` with the counts and 2 rows that did not fit; the ISINs of both bonds, Fit Ltd, Bad Ltd, House and the amount are in no log line | integration | regression · automated | critical |
| FEAT-236.TC-22 | XC-5 | boundary | an old file with 500 bonds, 10,000 paid payments and 20 goals | 1. Start the engine on the reference phone 20 times, each from a fresh copy. 2. Measure until the health check answers 200. | the slowest of the 20 within 10 s | manual | regression · manual only | scheduled |
| FEAT-236.TC-23 | XC-6 | negative | the old file of TC-5 and a kill at a random moment, 20 runs | 1. Start and kill. 2. Start again. | after each run the counts, the invested and received paise totals of TC-5 and no `gmail_` key | integration | regression · automated | scheduled |
| FEAT-236.TC-24 | AC-8 | positive | the old file of AC-8 | 1. Start the engine. | the final exit of INE444D07013, the override of INE222B07017 and the 2 Alerts of AC-8 | integration | feature, regression · automated | critical |
| FEAT-236.TC-25 | AC-8 | negative | an old finished bought bond without any paid payment | 1. Start the engine. | a Holding without a final exit; no `maturityRedemption` row | integration | feature · automated | scheduled |
| FEAT-236.TC-26 | AC-8 | boundary | an old bought amount of exactly the company limit plus its buffer, and one of 1 paisa more | 1. Start the engine. | no override for the first; the override for the second | integration | feature · automated | scheduled |
| FEAT-236.TC-27 | AC-3 | positive | a phone or emulator with the old app 1.0.8, then 1.0.9, then 1.0.12 and its bonds | 1. Install the new app over it. 2. Open it. | counts and paise totals equal those of the old app's own screens; the first page opens | manual | regression · manual only | critical |
| FEAT-236.TC-28 | XC-2 | boundary | an old bought bond with the amount 0 and one with the amount -0.01 | 1. Start the engine. | the first is a Holding with 0 paise invested; the second stays in `legacy-bonds.db` with the Alert "Old bond … : the amount \"-0.01\" is below 0. Please add it by hand." | integration | feature · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1 | TC-2 | not applicable — the criterion has no range |
| AC-2 | TC-3 | TC-4 | not applicable — no range |
| AC-3 | TC-5, TC-27 | TC-7 | TC-6 |
| AC-4 | TC-8 | TC-9 | not applicable — no range |
| AC-5 | TC-10 | TC-11 | not applicable — no range |
| AC-6 | TC-12, TC-14 | TC-13 | not applicable — no range |
| AC-7 | TC-15 | TC-16 | not applicable — no range |
| AC-8 | TC-24 | TC-25 | TC-26 |
| XC-1 (SEC-01) | TC-17 | TC-18 | not applicable |
| XC-2 (SEC-18) | — | TC-19 | TC-28 |
| XC-3 (privacy) | — | TC-20 | not applicable |
| XC-4 (audit) | TC-21 | not applicable | not applicable |
| XC-5 (performance) | — | — | TC-22 |
| XC-6 (reliability) | — | TC-23 | not applicable |
| XC-7 | none — no screen of its own, nothing to test | — | — |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| TC-1 … TC-28 | unexecuted | — | — | — | — |

The traceability matrix row of FEAT-236 points to these cases; a run updates this table and the matrix in the same change. When a criterion changes, its cases are marked "reassess" here before the next sign-off.

### Exploratory charter

Not required: FEAT-236 is risk class Normal; the Test Plan §9.10 charter applies to high-risk features. The last test of legacy import §5 — the update over the old app 1.0.8, 1.0.9 and 1.0.12 — is TC-27, run by hand on a phone or emulator.

## 9. Open questions, assumptions and decisions

### Open questions

None blocking. No question stops this spec's approval.

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-20 | the Developer | A bought bond without purchase date, quantity or amount comes over as a Watchlist Entry. | legacy import §4 |
| 2026-12-20 | Claude for the Developer, PROVISIONAL | Two unfinished bonds of one company: the one bought first comes over. | DBC-01; legacy import §6 |
| 2026-12-22 | Claude for the Developer, PROVISIONAL | FEAT-236 holds the import of the old app's data as well as the starting rows. | MVP part 1 "Install over the old app, bonds inside" (feature order) and the start sequence D8-3 |
| 2026-12-22 | Claude for the Developer, PROVISIONAL | The import's table writes are listed in the coverage lists as `SYS-LEGACY-IMPORT` (CR-022). | the spec and the traceability matrix read the tables from there |

### Assumptions

1. We assume the old app 1.0.8 to 1.0.12 writes the tables of `legacy/src/db.py`, because the update test of 2026-12-20 read them on Android 9 and Android 16. If that is not true, the field map of legacy import §3 and the cases of §8 must be revisited.
2. We assume the Developer's phone holds less than the capacity design of 500 bonds, because the old app was used by one owner. If that is not true, XC-5 must be measured with the real size.

### Unknowns

None open: this spec holds no clarification marker, and no unknown can change the architecture, a security boundary, the cost or a criterion. The import was proven on the real schema by `design/db/verification/legacy_import_proof.py` (2026-12-20).

### Boundaries for the builder

1. Do not change the schema or add a migration — the schema is locked; the import writes the existing tables.
2. Do not open `bonds.db`, `bonds.new.db` or `legacy-bonds.db` from Flutter code (SEC-01).
3. Do not delete `legacy-bonds.db`, and do not copy a Google token.
4. Do not open the port before the first start ends.
5. Do not add a package without the adoption rule.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | 0.5.0 (round 1), 0.7.0 (round 2), 0.8.0 (round 2 repairs, checked by Claude); approved as 0.9.0 (lock record `docs/planning/locks/FEAT-236-v0.9.0.json`) |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | OpenCode — developer reviewer; Kimi — tester; AGY — security reviewer; the Developer — product owner (PROVISIONAL, signs at the end). No designer: the feature has no screen. |
| Where | the step 7 audit of the implementation flow and its pull request into `feat` |
| In review → verdict | 2026-12-22 → 2026-12-22 (within the 2 working days). Round 1 on 0.5.0: FAIL from all three (AGY 3 real, Kimi 11 real, OpenCode 7 real, 4 of them found by all three), repaired in 0.6.0 and 0.7.0. Round 2 on 0.7.0: AGY PASS-WITH-MINORS (0 real, 2 minor); Kimi FAIL (3 real, 8 minor); OpenCode FAIL (3 real, 2 minor); all repaired in 0.8.0. Round 2 was the last round (at most 2): the repairs were checked by Claude with the spec lint, the legacy import proof, the tests and the project checks, not audited again. |
| Outcome | approved with conditions |
| Rationale | Every real finding of both rounds is repaired and checked; the legacy import proof runs the import with a stop at each of the six stop points and keeps every old row; 30 acceptance tests are written first (26 fail for the right reason, 4 already hold). |
| Open risks | an old app version older than 1.0.8 cannot be updated in place — accepted risk, owner the Developer (§3 row 13) |
| Conditions and deadlines | (1) the AI Build Gate (condition C4 of `docs/build/build-plan.json`) is closed before step 8 — checkpoint 7.7; (2) the manual cases TC-14, TC-22 and TC-27 are run at step 15 before the release; (3) the runbook entry for a failed first start is written in the build (step 10), handoff line 6.7 |
| Follow-ups | the size (OQ-12, handoff 6.1); the success-measure date and the review date when the version 1 release date is fixed (handoff 4.9, 4.11) |

### Review items

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms defined once; the exact Alert copy of the import is in the terms |
| Completeness | pass | every step has its error path (§5); six stop points |
| Consistency | pass | the legacy import design, its proof and the seed plan agree with §2 |
| Correctness | pass | every number has its source (10 s start budget, 11 seed rows, paise rule, company maximum) |
| Testability | pass | 28 cases, each for one criterion (§8) |
| Scope | pass | one problem; seven named non-goals |
| Contracts and data | pass | no contract or schema change (§12); the import design changed under CR-023 |
| Release safety | pass | roll forward; `legacy-bonds.db` kept (§12) |
| Dependencies | pass | none before it; every later feature reads its rows (§4) |

## 11. Four-layer outline

- **Front end:** none — Engine (no screen); the feature has no screen of its own.
- **Contract:** none — an engine job; no operation of the contract calls it.
- **Database:** `data_source` C, `app_settings` C, `update_check` C, `issuer_company` C, `bond_instrument` C, `instrument_rating` C, `goal` C, `bond_position` C, `watchlist_entry` C, `holding` C, `monthly_payment` C, `alert` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** engine job `firstStart` (`design/backend/async-jobs/async-catalog.json`) → service `MaintenanceService.first_start` → repositories; no controller and no HTTP route; each write is one transaction (NFR-CAP-002); database CRUD rows SYS-INSTALL SYS-LEGACY-IMPORT.
- **Privacy:** `app_settings.email_address` (retention per `design/db/governance/retention-and-erasure.json`).
- **Security:** SEC-01, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-REL-001; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-023.
- **Domain entities:** Data Source, App Settings, Update Check, Issuer Company, Bond Instrument, Instrument Rating, Goal, Bond Position, Watchlist Entry, Holding, Monthly Payment, Alert.
- **Observability:** the job and start-up events of the engine log (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Import step:** the import of the old app's data runs in the start sequence before the migrations (`design/backend/runtime-config/runtime-outline.json` D8-3), as `design/db/operations/legacy-import.json` describes; NFR-CMP-002 and DC-018 are its requirements.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no — no contract operation |
| Adds a required input | no |
| Tightens validation | no |
| Changes a field's type or meaning | no |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking — no contract change at all.

### Parallel window

Not applicable — no breaking change, and the engine ships in the same APK as the app.

### Data migration

The feature is itself the data migration from the old app: it follows `design/db/operations/legacy-import.json` (one transaction, a count and paise check before commit, the old file kept, a safe stop at every step) and NFR-CMP-002. It adds no table or column to the locked schema, so no schema migration exists for it.

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | none — no code or test exists yet; the cases of §8 are new | accept — no impact |
| Criteria to rewrite | none in other specs | accept — no impact |
| Stored-data volume | the owner's old rows plus 13 starting rows; `legacy-bonds.db` stays beside it (the old file's size) | accept — within the capacity design |
| Security | no new entry point: the engine reads a file in its own app folder; the old Google keys are removed | accept — no impact |
| Privacy | the e-mail address column starts empty; the old Google keys are removed, not copied | accept — no impact |
| Store and legal | no new permission; no Play Data safety form (GitHub Releases, ADR-0007) | accept — no impact |
| Cost | 0 money per month | accept — no impact |
| Support and docs | one release-note line: "Your bonds, payments and goals from the old app come over at the first start; connect Google again in Settings." | do — in the feature pull request |
| Old app versions | 1.0.8, 1.0.9 and 1.0.12 update in place; 1.0.7 cannot (§3 row 13) | accept — accepted risk |

Every decision above: Claude for the Developer, 2026-12-22, PROVISIONAL until the Developer signs at the end.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — yes, confirmed.

All three hold, so no deprecation window is needed.

### Launch records

| Record | This feature |
|---|---|
| Analytics events | none — the app sends no analytics (ADR-OBS-0001); evidence comes from the local log (`job_finished` of `firstStart`) |
| Success metric | 100 % of the old rows kept on the Developer's phone (NFR-CMP-002), read from the `job_finished` event of `firstStart` |
| Rollout | no feature flag; ships on in the version 1 APK; kill-switch owner: the Developer, by a new APK |
| Post-launch review date | the day the Developer updates the own phone |
| Guardrail metrics | 0 rows lost (NFR-CMP-002); 0 crashes at the first start |
| Experiment | none — not an experiment |
| Health signals and alerts | the `job_finished` (`firstStart`) and `db_open_failed` log events; the Alerts for rows that do not fit |
| Rollback path | roll forward: Android installs no older version (DC-004); `legacy-bonds.db` keeps the old data, so a fixed APK can import again from it |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — the APK is installed by hand from GitHub Releases (ADR-0007) |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store review (GitHub Releases) |
| User communication | the release-note line above |
| Support briefed | the Developer is the only support (DC-020) |
| Localised before launch | English only (Test Plan §9.5); nothing to translate |
| Sunset plan | not applicable — the feature is not being removed |

## 13. Approval and version history

- **Outline approval (pass 1):** header, §1 and §11 approved PROVISIONAL on 2026-12-22 for the Developer (product owner and tech lead), recorded by Claude under the Developer's delegation of 2026-12-17; the Developer signs at the end.
- **Approval of the whole spec:** version 0.9.0 approved with conditions on 2026-12-22 (§10), PROVISIONAL — recorded by Claude under the Developer's delegation of 2026-12-17; the Developer signs at the end. `docs/planning/locks/FEAT-236-v0.9.0.json` holds the SHA-256 of §1–§12 (checked by `tools/versioning/check_locks.py`). Any later edit is a new version with its reason and a new review. Version 0.10.0 (2026-12-23, the Alert copy line of §2 after the code audit S1013) is approved PROVISIONAL the same way after its round 2 review; `docs/planning/locks/FEAT-236-v0.10.0.json` holds its SHA-256.
- **Readiness:** conditionally ready — the build (step 10) starts after the AI Build Gate (C4) is closed at checkpoint 7.7; the open handoff lines are 4.9, 4.11 (dates set with the version 1 release date), 6.1 (size, OQ-12) and 6.7 (runbook entry, written in the build).
- **Version history:**
  1. 0.1.0 · 2026-12-22 · scaffold from the locked sources (gen_feature_spec.py, engine features read from the database CRUD rows SYS-INSTALL and SYS-LEGACY-IMPORT).
  2. 0.2.0 · 2026-12-22 · pass 1 written (user story, §1) and the outline approved PROVISIONAL.
  3. 0.5.0 · 2026-12-22 · pass 2 written: §2 to §10 and §12; the handoff checklist 1.0.0 run (§13); in review.
  4. 0.6.0 · 2026-12-22 · audit round 1 (AGY, Kimi, OpenCode): every old Google key removed, the client secret included; unreadable values are not missing ones; ISIN INE601U07236 with a valid check digit; the log event is `job_finished` of the catalog; the failed check leaves no `bonds.new.db` (CR-023).
  5. 0.7.0 · 2026-12-22 · audit round 1 (Kimi): start budget 10 s (NFR-REL-005) instead of the job timeout; connection refused while starting; AC-8 and FR-011, FR-012 for finished bonds, the company limit and the company rule; part of a unit in FR-007 and AC-5; TC-24 … TC-27; element IDs in the Data lines; stricter tests; handoff lines 1.3, 4.11, 6.7, 8.4, 8.6 partial.
  6. 0.8.0 · 2026-12-22 · audit round 2 (AGY, Kimi, OpenCode): XC-5 in the worst case of NFR-REL-005; an amount of 0 is a value, below 0 stays (XC-2, TC-28); the full Alert copy of the import; six stop points; company maximum in FR-012; health wording; the database-name rule in the app check (TC-17, TC-18 hold now).
  7. 0.9.0 · 2026-12-22 · approved with conditions (§10), PROVISIONAL; handoff lines closed with the verdict; readiness line; lock record v0.9.0.
  8. 0.10.0 · 2026-12-23 · code audit S1013 (AGY, Kimi): every number the import reads is checked (face value, coupon, expected yield, a goal's monthly amount, a paid payment), so an unreadable value leaves only its row with an Alert and never stops the start; the Alert copy gains those reasons and a goal's own reasons (§2); the new file is made at the newest schema of the release, which is the v001 of legacy import §2 step 3 while v001 is the only version; approved PROVISIONAL again after the round 2 review of the changed line; lock record v0.10.0.
  9. 0.11.0 · 2026-12-26 · FEAT-240 Edit a fetched value is in the feature inventory: only the dependency table of §4 changes; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.11.0.json`.
  10. 0.11.1 · 2026-12-26 · FEAT-240 has no contract link until it is built: only the dependency table of §4 changes; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.11.1.json`.
  11. 0.12.0 · 2026-12-26 · database version 3 (FEAT-237, CR-031): the import of the old app writes the rating into `instrument_rating`; the header, the dependency table of §4 and the lines of §11 name this table; the retention paragraph names the 30 days of the other copies (DBC-49) and the end of the Alert "Please complete this bond" (DBC-32); no criterion and no test case is added or removed; lock record `docs/planning/locks/FEAT-236-v0.12.0.json`.
  12. 0.12.1 · 2026-12-27 · FEAT-240 names its own operations and FEAT-242 is new: only the dependency table of §4 changes; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.12.1.json`.
  13. 0.12.2 · 2026-12-27 · the dependency lines of §4 follow the Watchlist page (FEAT-243 is new); nothing else changed; lock record `docs/planning/locks/FEAT-236-v0.12.2.json`.
  14. 0.12.3 · 2026-12-27 · the dependency lines and the table of §4 follow the final Watchlist page (FEAT-244 to FEAT-250 are new); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.12.3.json`.
  15. 0.12.4 · 2026-12-27 · the list of operations in §4: getLiquidity leaves the line of bond_position, a duplicate key of the contract had put it under Load More (FEAT-044); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.12.4.json`.
  16. 0.12.5 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-236-v0.12.5.json`.

### Handoff checklist (requirements checklist 09, version 1.0.0)

Run 2026-12-22 on spec version 0.5.0 and re-run on 0.8.0 for the lines its changes touch; the lines that waited for the verdict were closed with it on 0.9.0 (§10).

| Line | Check | Result | Evidence |
|---|---|---|---|
| 1.1 | Spec in review | pass | docs/specs/FEAT-236.md header Status In review, §13 — version and content hash recorded |
| 1.2 | Spec lint passes | pass | check_feature_specs.py — 0 errors |
| 1.3 | Feature spec subtab exits ticked | pass | docs/build/FEAT-236-step7.json — the exits of FEAT-236 recorded with the verdict of the step 7 audit (§10) |
| 2.1 | One checklist for every feature | pass | docs/specs/README.md §12 rule 13; docs/specs/FEAT-236.md §13 — checklist 1.0.0 (tools/checklists/requirements/09_handoff-checklist.json); the filled copy is §13 |
| 2.2 | Not applicable needs a reason | pass | docs/specs/FEAT-236.md §2, §3, §12, §13 — every not-applicable line has its reason |
| 2.3 | Order fixed | pass | docs/specs/FEAT-236.md §13 — order: four-layer outline → completeness → design readiness → engineering readiness → sign-offs → approval |
| 2.4 | Gate rule | pass | docs/specs/README.md §12 rule 13 — the build (step 10) waits for the Approved status; Approved 2026-12-22 (§10) |
| 2.5 | Self-contained lines | pass | tools/checklists/requirements/09_handoff-checklist.json — each line carries its own pass condition |
| 2.6 | Evidence link per tick | pass | docs/specs/FEAT-236.md §13 — every line names its evidence |
| 2.7 | Re-run on a new version | pass | docs/specs/README.md §12 rule 9 — a new spec version re-runs the lines its change touches |
| 2.8 | Checklist improved from escapes | pass | docs/specs/README.md §12 rule 14 — an escaped defect adds a line and a new checklist version |
| 3.1 | Front end | pass | docs/specs/FEAT-236.md §11 Front end — not applicable — no screen of its own; the fault screen is the shell's locked board |
| 3.2 | Contract | pass | docs/specs/FEAT-236.md §11 Contract — not applicable — an engine job; no operation calls it |
| 3.3 | Database | pass | docs/specs/FEAT-236.md §11 Database — 11 existing tables, migration no; design/db/coverage/crud-matrix.json rows SYS-INSTALL and SYS-LEGACY-IMPORT (CR-022) |
| 3.4 | Back end | pass | docs/specs/FEAT-236.md §11 Back end — job firstStart → MaintenanceService.first_start → repositories; one transaction per write |
| 3.5 | Supporting lines | pass | docs/specs/FEAT-236.md §11 — entities, privacy, security, NFR, constraints, observability, flag, import step |
| 4.1 | Problem statement written | pass | docs/specs/FEAT-236.md §1 — one-sentence problem |
| 4.2 | Scope in / out written | pass | docs/specs/FEAT-236.md §1 — goal and seven non-goals |
| 4.3 | Acceptance criteria ready | pass | docs/specs/FEAT-236.md §2 — 12 FRs, 8 criteria with FR IDs, failure paths, lint 0 banned words |
| 4.4 | Edge cases listed beyond the four states | pass | docs/specs/FEAT-236.md §3 — 27 edge kinds as scenes |
| 4.5 | Paths and error copy complete | pass | docs/specs/FEAT-236.md §5, §6 — paths, an error path per step, end states, exact copy |
| 4.6 | Accessibility and privacy criteria present | pass | docs/specs/FEAT-236.md §2 XC-3 (privacy), XC-7 (accessibility: not applicable, with the reason) |
| 4.7 | Every fr has a test case | pass | docs/specs/FEAT-236.md §2, §8 — every FR through its criteria to cases; a negative case per criterion and per security criterion |
| 4.8 | Open questions: none blocking | pass | docs/specs/FEAT-236.md §9 — none |
| 4.9 | Success metric stated | partial | docs/specs/FEAT-236.md §12 Launch records — 100 % of the old rows kept (NFR-CMP-002); its target date is the version 1 release, fixed in docs/build/build-plan.json milestones |
| 4.10 | Analytics events listed with stable codes | pass | docs/specs/FEAT-236.md §12 — none — the app sends no analytics (ADR-OBS-0001); the local log event job_finished of firstStart instead |
| 4.11 | Post-launch review date set | partial | docs/specs/FEAT-236.md §12 — 7 days after the version 1 release; the calendar date is set when the version 1 release date is fixed (docs/build/build-plan.json milestones) |
| 4.12 | Impact decision recorded | pass | docs/specs/FEAT-236.md §12 Downstream impact — each finding with decision, who and when |
| 4.13 | Security criteria present | pass | docs/specs/FEAT-236.md §2 XC-1, XC-2, §8 TC-18, TC-19 — a criterion and a negative case per security requirement |
| 4.14 | Performance criteria present | pass | docs/specs/FEAT-236.md §2 XC-5 — 10 s in the worst of 20 starts at the data volume of NFR-CAP-001 (NFR-REL-005) |
| 4.15 | Glossary terms used | pass | docs/specs/FEAT-236.md header Glossary terms; lint — terms checked against the glossary |
| 4.16 | Risk class set | pass | docs/specs/FEAT-236.md header — risk class Normal; review depth: full (three auditors) |
| 4.17 | Ai-drafted content checked | pass | docs/specs/FEAT-236.md header Drafted by — AI drafting marked; checked by the three auditors |
| 4.18 | Readiness rating | pass | docs/specs/FEAT-236.md §13 — readiness line: conditionally ready |
| 5.1 | Screens at the baseline | pass | docs/planning/locks/front-end-design-v1.1.0.json — the fault board is locked; the feature has no screen of its own |
| 5.2 | All states designed | pass | docs/specs/FEAT-236.md §5 Screen states — start and fault screens are on the locked boards; no other state is the feature's |
| 5.3 | Annotations present | pass | docs/specs/FEAT-236.md §2 XC-7 — not applicable — no screen of its own |
| 5.4 | Tokens, not values | pass | not applicable — no screen of its own |
| 5.5 | Copy final with keys | pass | docs/specs/FEAT-236.md §2 — the fault copy of the locked board and the two Alert texts are exact; one locale, English |
| 5.6 | Assets exported with naming rule | pass | not applicable — no asset |
| 5.7 | Data coverage confirmed | pass | docs/specs/FEAT-236.md §7; design/db/coverage/data-requirements-inventory.json — no new element |
| 6.1 | Estimate and owner | partial | docs/planning/feature-inventory.csv — owner the Developer; size is '—' until OQ-12 |
| 6.2 | Dependencies delivered or dated | pass | docs/build/feature-order.json — FEAT-236 depends on no feature (seq 1); the engine start (step 4 foundation) is built |
| 6.3 | Contract mock available | pass | not applicable — no contract operation |
| 6.4 | Test environment and data ready | pass | apps/backend/tests/test_feat236_first_start.py — synthetic old files built from legacy/src/db.py; no real data |
| 6.5 | Technical approach noted | pass | design/db/operations/legacy-import.json; design/db/verification/legacy_import_proof.py — the approach is proven on the real schema; no new pattern or library |
| 6.6 | Rollout plan one line | pass | docs/specs/FEAT-236.md §12 — no flag; ships on; roll forward by a new APK, owner the Developer |
| 6.7 | Operability ready | partial | docs/specs/FEAT-236.md §11, §12 — log events job_finished (jobType firstStart) and db_open_failed are in the event catalog design/backend/errors-logs/errors-detail.json; the runbook entry for a failed first start is written in the build (step 10) |
| 6.8 | Contract operations frozen | pass | not applicable — no contract operation |
| 6.9 | Domain model current | pass | docs/planning/domain-model.md — no new entity or attribute |
| 6.10 | Migration plan ready | pass | docs/specs/FEAT-236.md §12 Data migration — the feature is the data migration of the old app; no schema change |
| 6.11 | External interfaces registered | pass | not applicable — no outside system; the old file is on the phone |
| 6.12 | Constraints checked | pass | docs/specs/FEAT-236.md header Constraints — DC IDs checked; none broken |
| 6.13 | Old app versions covered | pass | docs/specs/FEAT-236.md §3 rows 13 and 27, §12 — 1.0.8 to 1.0.12 in place; 1.0.7 an accepted risk |
| 6.14 | Feature order respected | pass | docs/build/feature-order.json — seq 1, no dependency |
| 7.1 | Security sign-off for high-risk features | pass | docs/specs/FEAT-236.md §10 — AGY, the security reviewer, PASS-WITH-MINORS in round 2; its round 1 findings repaired |
| 7.2 | Privacy sign-off when personal data changes | pass | docs/specs/FEAT-236.md §2 XC-3, §11 Privacy — every old Google key is removed; checked in both audit rounds and signed with the verdict (§10) |
| 7.3 | Three amigos agreement | pass | docs/specs/FEAT-236.md §10 — the Developer (product, PROVISIONAL), OpenCode (development) and Kimi (test) read it in both audit rounds; every finding repaired |
| 7.4 | Handoff walkthrough recorded | pass | docs/specs/FEAT-236.md §10 — the builder is Claude; the walkthrough is the reading of both audit rounds, recorded with the verdict |
| 7.5 | Store and legal updates planned | pass | docs/specs/FEAT-236.md §12 — not applicable — no Play form (ADR-0007); no new data or permission |
| 7.6 | Support and docs planned | pass | docs/specs/FEAT-236.md §12 — the release-note line, owner the Developer, with the feature's pull request |
| 7.7 | Cost approved | pass | docs/specs/FEAT-236.md §12 — not applicable — 0 money (DC-016) |
| 8.1 | Reviewer and date recorded | pass | docs/specs/FEAT-236.md header Reviewer, §10 — OpenCode, Kimi and AGY, not the author; verdict 2026-12-22 |
| 8.2 | Version and hash recorded | pass | docs/specs/FEAT-236.md header Content hash, §13 — version 0.9.0 |
| 8.3 | Status flipped | pass | docs/specs/FEAT-236.md header Status — Approved; lock record docs/planning/locks/FEAT-236-v0.9.0.json |
| 8.4 | Issue and traceability rows created | pass | docs/planning/traceability-matrix.csv row FEAT-236 — TC-1 … TC-28; the FRs trace to their criteria and cases in the spec §2 and §8; issues 494 and 495 (docs/build/FEAT-236-step7.json) |
| 8.5 | Checklist version recorded | pass | docs/specs/FEAT-236.md §13 — checklist 1.0.0 |
| 8.6 | Readiness measured | pass | docs/specs/README.md §12 rule 14 — in review 2026-12-22, verdict 2026-12-22: 0 working days |
| 9.1 | Ticks without evidence | pass | docs/specs/FEAT-236.md §13 — avoided — every line has evidence |
| 9.2 | File drop handoff | pass | docs/specs/FEAT-236.md §10 — the reading of both audit rounds is the handoff (7.4); the spec, the tests and the step 7 record are in the repository |
| 9.3 | Design still moving | pass | docs/planning/locks/front-end-design-v1.1.0.json — avoided — the boards are locked |
| 9.4 | Silent not-applicable | pass | docs/specs/FEAT-236.md §13 — avoided — every not-applicable has a reason |
| 9.5 | Contract assumed | pass | not applicable — no contract operation |
| 9.6 | Checklist frozen in time | pass | docs/specs/README.md §12 rule 14 — avoided — escapes add lines |
| 10.1 | All groups ticked | pass | this record — groups 1–9 each answered |
| 10.2 | Exit ticks | pass | docs/specs/FEAT-236.md §10 — the verdict of the step 7 audit is recorded; the exits are ticked |
