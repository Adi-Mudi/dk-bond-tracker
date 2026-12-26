# FEAT-237 Fetch merge

| | |
|---|---|
| Feature | FEAT-237 Fetch merge |
| Spec version | 0.5.1 |
| Status | Draft |
| Template | 1.0.0 |
| User story | As the engine, started by an answered Fetch (trigger `isinEntry`) and later by a Sync (trigger `refreshIcon`), I want to store what the websites said and the winning value of each fact, so that the owner's saved bonds keep their facts, their history and the rating of every agency. |
| Page and design | Engine (no screen) · `locked back-end design design/backend/service-layer-plan.json (SyncService.trigger_sync)` |
| Contract | none — an engine job; no operation of the contract calls it |
| Tables | `data_source` R, `issuer_company` CU, `bond_instrument` CU, `fetch_run` CU, `source_snapshot` CRD, `instrument_change` C — `design/db/schema.sql` |
| Glossary terms | Fetch, Fetch Run, Source Snapshot, Data Source, Bond Instrument, Issuer Company, Instrument Change, Mismatch, ISIN |
| NFR | NFR-CAP-002, NFR-REL-001 |
| Security | SEC-01, SEC-09, SEC-16, SEC-18 |
| Interface | none |
| Constraints | DC-001, DC-005, DC-011, DC-013, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2 |
| Reviewer | pending |
| Content hash | b77baa98c84572a7503be224d5dfe8f41bb270361fa1a915df5d7378014c47ac |

## 1. Goal and non-goals

- **Problem:** A Fetch joins the answers of the websites for the screen and then forgets them, so the owner's bond cannot be saved with its facts, a lowered rating leaves no trace, and nothing records which website said what.
- **Goal:** After every Fetch that finds the bond, one database transaction holds the Fetch Run, one Source Snapshot per asked website, the winning value and website of each fact, a history row for each changed fact and the latest rating of every agency; after a failed Fetch the stored facts are unchanged and the failure is recorded.
- **Non-goals:**
  1. Asking the websites and choosing the winner — built in FEAT-009 ISIN lookup + Fetch.
  2. Saving the owner's own entries (broker, amounts, note) and the Watchlist Entry — FEAT-021 Source Note + Save + chips.
  3. The company rule and its message — FEAT-011 Duplicate-ISIN error banner.
  4. The Sync buttons and their routes (`triggerSync`, `refreshWatchlist`, `refreshBondFacts`) — FEAT-047 and FEAT-087 Manual Sync, FEAT-103 Instrument facts + Sync this bond. They call the function built here.
  5. Raising Alerts (`ratingChange`, `fetchFailed`) — FEAT-232 Alert rules, which adds its rows inside the transaction built here.
  6. The midnight job — FEAT-231 Midnight job; it calls the clearing function built here (question 4 in §13).
  7. News of RBI and SEBI, and the next interest date: neither is stored, the tables have no column for them.
  8. Typing own values and storing them at Save — FEAT-240 Edit a fetched value and FEAT-021. This feature only keeps its hands off them.
  9. Any new screen, or showing stored facts when no website answers.

### What exists and what this feature adds

| Part | State today | FEAT-237 |
|---|---|---|
| 17 website engines, waiting times, pauses | built (`features/sync/gateways/`, `Round` in `features/sync/service.py`) | no change |
| Winner per fact, with its website | built for nine facts and the rating (`rules.merge`) | adds bond name, series, exchange and start date, which the engines read and the merge drops |
| Ratings of all agencies, ratings that ended | the engine reads all of them and names them when they differ; issue 525 shows them always and is built by the main terminal | stores the latest rating of each agency; the merge result also has to name the website that said a rating ended |
| Outcome of each website | known inside `look_up`, then dropped | hands it on to the storing step |
| Checking the values against the limits of the database | in part: the website engines choose from lists, nothing checks lengths, ranges or the order of dates | new pure function, used for each website before the winner is chosen |
| Comparing with the stored facts | missing | new pure function: stored facts and merged facts in, the facts to store, the history rows and the answer for the form out |
| `features/sync/repository.py` | missing | new: every read and write of its tables |
| One shared write transaction | missing; the first start writes its own `BEGIN IMMEDIATE` | new helper in `shared/db`; FEAT-021 uses it next |
| Making an ID | in `features/maintenance/rules.py`, inside another feature | moves to `shared/`, same code |
| Test files `test_feat237_*.py` | they test website engines, not the storing | new files for the storing |

## 2. Acceptance criteria

### Terms used in the criteria

- **Fetch that finds the bond:** at least one website answers with facts for the exact ISIN, as built in FEAT-009.
- **Stored facts:** the columns of `bond_instrument` that hold values of websites, the company name in `issuer_company`, and the rows of `instrument_rating`.
- **Version 3:** the database version that §11 describes; version 2 is the one of today.
- **Step:** the 26 grades in order AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, BB, BB-, B+, B, B-, CCC+, CCC, CCC-, CC+, CC, CC-, C+, C, C-, D. The endings "(CE)" and "(SO)" and the words "PP-MLD" before a grade do not count, and a sign after AAA or D is dropped. One place or more down is a downgrade, up an upgrade.
- **Unnamed agency:** the agency "Other". Two of them are one agency only when the same website names them.
- **Last grade of an agency:** the grade in its row of `instrument_rating`; without a row the new grade of its newest history row, or, when that row is an end, the old grade there.
- **Bond A, the example:** ISIN INE000X01234, synthetic. At the first Fetch: Example Finance Limited, coupon 9.50 percent, face value 1,00,000 rupees, payout cycle monthly, maturity date 19 Jan 2032, CRISIL AA of 1 Dec 2026, CARE AA of 10 Nov 2026.
- **Newest step:** the change between two ratings of one agency that follow each other by their days, with the latest day.
- **Lowered:** the newest step of an agency is a downgrade.
- **Shown facts:** the facts that the form shows: Company Name, Coupon, Face Value, Payout Cycle, Issuer Type, Listing Status, Maturity Date, Interest Credit Day, Secured bond, and the ratings with their agencies. The bond name, the series, the exchange and the start date are stored but not shown.
- **Confirmed rating:** in this Fetch a website named the stored grade for the same agency, not with an earlier day, or it gave the rating that is now stored.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-237.FR-001 | When the websites have answered a Fetch that found the bond, the engine shall store the Fetch Run, the Source Snapshots, the merged facts and the ratings in one transaction and only then answer. | Must | DBC-13, DBC-15, DBC-32; NFR-CAP-002 | no | a bond can be saved with its facts and the form never shows more than is stored | Draft | test | AC-1, AC-7 |
| FEAT-237.FR-002 | When the stored value of a fact changes, the engine shall write one Instrument Change row with old value, new value and website. | Must | DBC-28, B11 | no | the owner can see later what changed | Draft | test | AC-2 |
| FEAT-237.FR-003 | If no website sends a fact that is stored or confirms a rating that is stored, then the engine shall keep the stored value and, when the form shows it, mark the answer as holding older facts. | Must | DBC-28; the Developer, 2026-12-26 (question 1) | no | a silent website never erases a fact and an old fact never looks new | Draft | test | AC-3 |
| FEAT-237.FR-004 | If a value of a website breaks a limit of the tables, then the engine shall treat it as not sent and use the next website. | Must | SEC-18 | no | one wrong value never blocks the Fetch and never reaches the form | Draft | test | AC-4 |
| FEAT-237.FR-005 | The engine shall keep the latest rating of every agency for each bond, with its day and its website. | Must | DBC-41; the Developer, 2026-12-26 (issue 525) | no | nothing is hidden, whichever website answers | Draft | test | AC-5 |
| FEAT-237.FR-006 | When an agency gives a lower rating than its own earlier one, the engine shall record a downgrade, and when it gives a higher one an upgrade. | Must | DBC-29; the Developer, 2026-12-26 (question 3) | no | any step down is a danger | Draft | test | AC-6 |
| FEAT-237.FR-007 | When a website sends older ratings of an agency, the engine shall find the newest step among them at the first Fetch. | Must | the Developer, 2026-12-26 (question 3) | no | a bond that was lowered before the first Fetch is seen as lowered | Draft | test | AC-6 |
| FEAT-237.FR-008 | If no website answers or the bond is not found, then the engine shall record the Fetch Run and leave every stored fact as it is. | Must | DBC-14, AF-02 | no | a failed Fetch costs no data and leaves a trace | Draft | test | AC-7 |
| FEAT-237.FR-009 | If the transaction fails, then the engine shall store nothing of it and answer with the error internalError. | Must | NFR-REL-001 | yes — from NFR-REL-001 | a half-written bond is never possible | Draft | test | AC-7 |
| FEAT-237.FR-010 | When the engine opens a database of version 2, the engine shall bring it to version 3 with every row and value kept. | Must | NFR-FLX-001; the Developer, 2026-12-26 (question 2) | no | the places for Unrated, all ratings and never fetched are missing today | Draft | test | AC-8 |
| FEAT-237.FR-011 | When a website says that a bond has no end date, the engine shall store that word and no date. | Must | issue 523 | no | no end date and not known are two different things | Draft | test | AC-1 |
| FEAT-237.FR-012 | After each stored Fetch the engine shall delete the Source Snapshots of earlier days. | Should | DBC-14 | no | raw answers live one day although the midnight job comes later | Draft | test | XC-6 and AC-1 |
| FEAT-237.FR-013 | The merge shall never write an own value of the owner. | Must | FEAT-240; the Developer, 2026-12-26 | no | only the owner changes what the owner typed | Draft | test | XC-3 and AC-2 |
| FEAT-237.FR-014 | When ratings of two unnamed agencies change on one day, or one agency gives two lower grades on one day, the engine shall store each step as its own row. | Must | audit E35, AGY REAL 1 | no | two true steps never stop a Fetch | Draft | test | AC-6 |
| FEAT-237.FR-015 | When a website says that a rating ended, the engine shall write the end with the last grade and compare a later rating of that agency with that grade. | Must | DBC-29; audit E35, AGY REAL 2 | no | an end never hides a step down | Draft | test | AC-6 |
| FEAT-237.FR-016 | If the phone has less free space than 3 times the size of the file, then the engine shall not start the upgrade and shall leave the file as it is. | Must | NFR-REL-001; audit E35, AGY MINOR 5 | no | a full disk never stops an upgrade in the middle | Draft | test | AC-8 |
| FEAT-237.FR-017 | The engine shall count a rating step for Danger when its day is the day of the purchase or later. | Must | DBC-29; audit E35, AGY MINOR 2 | no | the doubtful day counts as a danger | Draft | test | XC-12 and AC-6 |
| FEAT-237.FR-018 | The engine shall treat the broker names "Zerodha", "Kite" and "Zerodha-Kite" as one broker and keep each name as the owner saved it. | Must | DBC-01, FE-D-19; the Developer, 2026-12-26 | no | one bond at one broker is never on the Watchlist twice under two names | Draft | test | XC-13 and AC-8 |

### Acceptance criteria

1. **FEAT-237.AC-1 First Fetch** (FR-001, FR-011, FR-012) — Given bond A is not in the database, when a Fetch by 17 websites finds it and 15 of them answer with facts, 1 does not know the bond and 1 comes too late, then (1) exactly one Bond Instrument holds the facts of the example with the website of each fact, (2) one Fetch Run with the trigger `isinEntry` is finished with the outcome `partial`, (3) 17 Source Snapshots exist, 15 `ok`, 1 `notFound` and 1 `timeout`, all with the same columns, (4) no Instrument Change row exists for a fact, and (5) a second bond that a website calls perpetual holds the mark for no end date and an empty maturity date. Data: C E-bond_instrument.isin, C E-bond_instrument.coupon_percent, C E-bond_instrument.field_sources, C E-fetch_run.run_outcome, C E-source_snapshot.fetch_outcome, C bond_instrument.has_no_end_date (new); DBC-13, DBC-32.
2. **FEAT-237.AC-2 Second Fetch** (FR-002, FR-013) — Given bond A is stored, when a Fetch brings the coupon 9.60 percent from NSDL and every other fact as before, then (1) the stored coupon is 9.60 percent with the website NSDL, (2) exactly one Instrument Change row holds 9.50, 9.60 and NSDL, and (3) a third Fetch with the same answers adds no Instrument Change row. Data: U E-bond_instrument.coupon_percent, C E-instrument_change.old_value, C E-instrument_change.new_value; B10, B11.
3. **FEAT-237.AC-3 Silent website** (FR-003) — Given bond A is stored with its maturity date and the ratings CRISIL AA and CARE AA, when a Fetch finds the bond and no website sends a maturity date, or no website confirms the rating of CARE, then (1) the stored maturity date stays 19 Jan 2032 and the stored CARE AA stays, (2) the answer holds them and `staleData` true, also when only one of the ratings is not confirmed, (3) the form shows the line "Not all facts are from today.", and (4) `staleData` is false only when every stored fact that the form shows was sent and every stored rating was confirmed; a missing series, bond name, exchange or start date does not count. Data: R E-bond_instrument.maturity_on, R instrument_rating.grade (new); DBC-28.
4. **FEAT-237.AC-4 Value outside the limits** (FR-004) — Given Bond Central sends a coupon of 950 percent and India Bonds sends 9.50 percent, when the Fetch ends, then (1) the stored coupon and the coupon in the answer are both 9.50 percent, (2) the log holds one `data_rejected` event with the website, the fact and the rule and without the value, and (3) a coupon that no website sends inside the limits shows as "—" for a bond that has none stored. Data: C E-bond_instrument.coupon_percent; SEC-18, R-PERCENT.
5. **FEAT-237.AC-5 Ratings of all agencies** (FR-005) — Given bond A is stored with CRISIL AA and CARE AA, when a Fetch brings ICRA AA+ of 5 Dec 2026, CARE A+ of 12 Dec 2026, a CRISIL rating of 2024 and no other rating, then (1) three rows exist: CRISIL AA of 1 Dec 2026, CARE A+ and ICRA AA+, (2) the older CRISIL rating changes nothing, and (3) after a website says that the rating of ICRA is withdrawn, the row of ICRA is gone and the other two stay, and (4) an unnamed agency has at most one row for each website, and at most one without a website. Data: C instrument_rating.grade (new), U instrument_rating.rated_on (new), D instrument_rating.grade (new); DBC-41.
6. **FEAT-237.AC-6 Lowered rating** (FR-006, FR-007, FR-014, FR-015, FR-017) — Given the rating rules, when the case of a row below happens, then (1) the engine records the result of that row, compares each agency only with itself, and the answer names agency, old grade and new grade. Data: C E-instrument_change.rating_direction, C instrument_change.rating_agency (new), C instrument_change.rated_on (new); DBC-29.
7. **FEAT-237.AC-7 Failed Fetch** (FR-001, FR-008, FR-009) — Given bond A is stored, when a Fetch ends without an answer of any website, with "not found", or with a full disk, then (1) every stored fact, rating and own entry is unchanged, value for value, (2) the run is recorded as `failed` with `fetchFailed`, as `succeeded` with 0 websites that had the bond, or, for the full disk, only in the log, and (3) the owner sees the message of FEAT-009 for that case and never "Found". Data: C E-fetch_run.run_outcome, C E-fetch_run.error_code; NFR-REL-001.
8. **FEAT-237.AC-8 Upgrade of the database** (FR-010, FR-016, FR-018) — Given a database of version 2 with 40 bonds of which 10 come from the old app, 5 bought bonds, 30 payments and one row in every other table, when the engine starts, then (1) the version is 3, (2) every table has its earlier number of rows and every value of an earlier column is unchanged, (3) each bond with a rating has one row in `instrument_rating`, (4) no link is broken, (5) a copy of the file of version 2 lies beside it, (6) no later start and no Remove deletes or changes that copy, an older one or `legacy-bonds.db`, and (7) with free space below 3 times the size of the file nothing is changed and the fault screen shows `Phone storage is full — free some space and try again.` (words of `design/db/operations/runbooks.md`). Data: R E-bond_instrument.credit_rating, C instrument_rating.grade (new), U E-bond_instrument.last_fetched_at; NFR-FLX-001, ADR-0005.

The rows of AC-6:

| Row | Before | The Fetch brings | Result |
|---|---|---|---|
| a | CARE AA stored | CARE AA- of a later day | downgrade by CARE, from AA to AA- |
| b | CARE lowered from AA to AA- | CRISIL raised from AA to AA+ | upgrade by CRISIL; CARE stays lowered |
| c | CARE lowered from AA to AA- | CARE AA- again (Reaffirm) | no row; CARE stays lowered |
| d | CARE lowered from AA to AA- | CARE AA of a later day | upgrade by CARE; CARE is lowered no longer |
| e | CRISIL AA stored | ICRA A+ for the first time | no step; ICRA has its row in `instrument_rating` |
| f | the bond is not stored | NSE names ICRA AA of 2025 and ICRA AA- of 2026 | downgrade by ICRA, from AA to AA-, with the day of 2026 and the website NSE |
| g | CARE lowered from AA to AA- | CARE is withdrawn | the row of CARE goes; the step stays in the history; one history row for the end: old value AA-, new value empty, agency CARE, day of the end, the website that said it, no direction |
| h | CARE AA- stored at the first Fetch without a history row, then withdrawn as in row g | CARE A+ of a later day | downgrade by CARE, from AA- to A+; CARE has its row again |
| i | the bond is not stored | NSE gives one rating by ICRA with the action Downgrade and no earlier grade | downgrade by ICRA without an old grade |
| j | CARE AA stored | CARE AA(CE), AA(SO) or PP-MLD AA of a later day | no step |
| k | an unnamed agency AA from India Bonds and an unnamed agency AA from Bond Central stored | AA- from both, of the same day | two downgrades, one for each website, and "Found" |
| l | CARE lowered from AA to AA- on 12 Dec 2026 | CARE A+ of the same 12 Dec 2026 in a later Fetch | a second downgrade, from AA- to A+; both rows stay; "Found" |
| m | CARE AA- was withdrawn | CARE AA- of a later day | no step; CARE has its row again, with one history row from AA- to AA- without a direction |
| n | CARE AA- of 10 Nov 2026 was withdrawn on 5 Dec 2026 | a website that still names CARE AA- of 10 Nov 2026 | nothing; the row of CARE does not come back |
| o | the last grade of CARE is AA and the bond is not looked up for a year | CARE AA+ of March and CARE AA of June in one answer | downgrade by CARE, from AA+ to AA: the newest step of the list counts, although the stored grade is equal |
| p | CARE AA- of 12 Dec 2026 stored | CARE AA of the same 12 Dec 2026, from another website | nothing; the weaker CARE AA- stays, as inside one answer; no upgrade |
| q | CARE AA from the old app, without a day and without a website | CARE AA- with a day, from any website | downgrade by CARE, from AA to AA-; the rating of the old app is replaced |

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-237.XC-1 | SEC-01 | Given the project source tree, when the import-boundary check runs, then (1) only `features/sync/repository.py` holds the read and write statements of this feature, and (2) no Flutter file opens the database. |
| FEAT-237.XC-2 | SEC-09 | Given a website whose answer holds an address, a page text and an ISIN in its error, when the Fetch stores the failure, then (1) `error_detail` and `error_message` hold only the kind of failure and the website code, and (2) the answer to the app holds only the error code and the message of FEAT-009. |
| FEAT-237.XC-3 | SEC-16 | Given a watched bond with own values for all 11 facts and a bought bond with payments, when a Fetch brings other values for every fact, then (1) the own values are the same byte for byte, (2) the rows of `bond_position`, `watchlist_entry`, `holding`, `monthly_payment` and `goal` are unchanged, and (3) the ISIN and the company link of the bond are unchanged. |
| FEAT-237.XC-4 | SEC-18 | Given answers with a grade that does not exist, a face value below 0, a credit day of 32, a start date after the maturity date and a company name of 400 characters, when the Fetch ends, then (1) the first four are not stored and not shown, (2) the name is stored and shown with its first 120 characters, and (3) every other fact of the same websites is stored. |
| FEAT-237.XC-5 | company rule (DBC-03, B1) | Given two companies with an active bond each, when a Fetch names the first with the name of the second, then (1) the name is not stored, (2) every other fact is stored, and (3) the form shows the stored name. |
| FEAT-237.XC-6 | privacy and retention (DBC-14) | Given Source Snapshots of yesterday and of today, when a Fetch is stored, then (1) no Source Snapshot of a day before today is left, counted in Indian time, (2) every Fetch Run stays, and (3) a failure of this step is in the log and the Fetch still answers "Found". |
| FEAT-237.XC-7 | audit (NFR-OBS-003) | Given any stored Fetch, when it ends, then (1) the log holds one event with the outcome, the number of websites and the number of history rows, and (2) no ISIN, company name, grade or amount stands in a log line. |
| FEAT-237.XC-8 | performance (writes on loopback, `design/backend/inputs/inputs.json`) | Given 500 bonds in the database on the reference phone, when 20 Fetches are stored, then (1) the time from the last answer to the end of the transaction is at most 300 ms at p95, and (2) the whole Fetch stays inside the 30 s of FEAT-009. |
| FEAT-237.XC-9 | reliability (NFR-REL-001) | Given a Fetch is storing, when the process is killed at a random moment, 20 times, then (1) after each next start the bond is either wholly as before or wholly as after the Fetch, and (2) no Fetch Run has the outcome `running`. |
| FEAT-237.XC-10 | concurrency (NFR-CAP-002) | Given two Fetches of the same ISIN end at the same moment, when both store, then (1) one Bond Instrument exists, (2) two Fetch Runs exist with different start times, and (3) a changed fact has one history row. |
| FEAT-237.XC-11 | accessibility of the one new line | Given the form shows "Not all facts are from today.", when TalkBack reads the form at 200 percent letter size, then (1) the line is read once after the state "Found", and (2) it wraps and nothing is cut at 320 dp. |
| FEAT-237.XC-12 | since the purchase (DBC-29) | Given a bond bought on 10 Dec 2026, when the function for Danger reads its rating history, then (1) a downgrade of 9 Dec does not count, (2) one of 10 Dec and one of 11 Dec count, (3) a downgrade without a day counts by the Indian day on which it was found, (4) a history row without an agency, written before version 3, forms a group of its own and neither ends nor starts the lowering of a named agency, and (5) rows without a direction are passed over. |
| FEAT-237.XC-13 | one broker, three names (DBC-01, B1) | Given a file of version 2 whose bonds of the old app are watched at "Zerodha", at "Kite" and at both, when it is upgraded and used, then (1) every saved name, time and row version is unchanged, also of two entries that are now the same broker, (2) a new entry of the same ISIN at any writing of the three names is refused, with capitals, spaces or without the hyphen, (3) an entry at another broker, also "Kite Bonds", is taken, (4) the one entry at "Kite" can get the name "Zerodha-Kite" while it is watched, but not while an entry at "Zerodha" of the same ISIN exists, (5) a Move keeps the bought entry with its saved name and drops the others, and (6) the ledger shows each name as saved and counts the three as one broker. |

### Criteria that do not apply

- **Copy and localisation:** English only. New on the form is one line: "Not all facts are from today." The lines for a lowered or raised rating belong to issue 525 and stand on the locked board `watchlist_final_add_form.html`.
- **Defaults:** a new bond starts with `is_unrated` 0 and `has_no_end_date` 0.
- **Lists:** none — the feature shows no list.
- **Notifications:** none here; FEAT-232 raises the Alerts from the rows of this feature.
- **Destructive actions:** none for the owner; the engine deletes only raw answers of earlier days and the row of a rating that ended.
- **Event-driven system behaviour:** written in EARS as the requirements above.

## 3. Edge cases

Each scene is testable; its mark is **Blocker**, **Accepted risk** (with its owner) or **Not applicable** (with the reason).

| # | Kind | Scene | Expected | Mark |
|---|---|---|---|---|
| 1 | Empty | A website answers with the ISIN and no other fact. | The bond is stored with empty facts; the form shows "—" and "Not known". | Blocker |
| 2 | Duplicate | The same ISIN is fetched twice in one minute with the same answers. | 2 Fetch Runs, 1 Bond Instrument, 0 new history rows. | Blocker |
| 3 | Permission | The database file cannot be written. | Nothing is stored; "App error"; the log names the kind of fault. | Blocker |
| 4 | Outside-call failure | 4 of 17 websites fail. | The facts of the 13 are stored; outcome `partial`; 4 snapshots with `error` or `timeout`. | Blocker |
| 5 | Concurrency | Two Fetches of one ISIN, or a Fetch and a Sync, end together. | One waits for the other, at most 5 s; the second sees what the first stored (XC-10). | Blocker |
| 6 | Boundary values | Coupon 0, 100 and 100.0001 percent; credit day 1, 31 and 32; name of 120 and 121 characters; AAA and D. | The last of each number is refused; the name is cut to 120; AAA and D are stored. | Blocker |
| 7 | Malformed data | A date "31-02-2027", a grade "AAAA", a face value "abc". | Each counts as not sent; the next website decides. | Blocker |
| 8 | Timing and interruption | Android stops the app after the answers and before the end of the transaction. | Nothing is stored; the next Fetch starts anew (XC-9). | Blocker |
| 9 | Special characters | A company name with "&", an apostrophe and a Hindi word. | Stored and shown the same; "Ltd" against "Limited" is no change. | Blocker |
| 10 | Three kinds of empty | A website sends null, an empty text and "N.A." for the rating. | All three count as not sent; only the clear word for unrated sets `is_unrated`. | Blocker |
| 11 | Time | Fetches at 23:59:59 and 00:00:01 Indian time; two Fetches in the same millisecond. | The snapshots of the first are deleted by the second; the second run of one millisecond gets the next one, because `started_at` is unique. | Blocker |
| 12 | Must-not rules | — | The engine must not store before the websites have ended, must not hold a transaction open while it waits for a website, must not erase a fact because of silence, must not write own values, must not compare two agencies with each other, must not call an ended rating an upgrade. Each one has a case in §8. | Blocker |
| 13 | Blockers versus accepted risks | NSE does not answer at the first Fetch of a bond that was lowered before. | The bond shows without "lowered" until a Fetch with NSE; the step is stored then with its own day. | Accepted risk — owner: the Developer; no other website sends older ratings |
| 14 | State check | Each of: bond not stored, stored without facts, stored from the old app, stored by a Fetch, watched, bought. | The same merge for all; a stored bond without facts gets them without history rows. | Blocker |
| 15 | Network loss mid-action | The line is cut after 6 websites have answered. | The 6 answers are stored as `partial`. | Blocker |
| 16 | Scale limits | 500 bonds and 10,000 history rows; a bond with 10 ratings of one agency. | XC-8 holds; one row in `instrument_rating` for that agency. | Blocker |
| 17 | Role change mid-session | — | One owner, one role. | Not applicable — one role |
| 18 | Partial success | The rating of one agency breaks a limit and the other facts are fine. | The other facts and ratings are stored; the refused rating is in the log. | Blocker |
| 19 | Combined conditions | A bond from the old app has AA of CARE without a day; the first Fetch brings CARE AA- with a day and a new coupon. | One history row for the coupon and one downgrade by CARE, in one transaction. | Blocker |
| 20 | Error copy | — | The messages of FEAT-009 stay; the only new text is "Not all facts are from today." | Blocker |
| 21 | Offline and sync conflict | The phone is offline and the bond is stored. | "Offline", as today; the stored facts stay; the run is `failed`. The form does not show stored facts (non-goal 9). | Blocker |
| 22 | App lifecycle | The app goes to the background during a Fetch and comes back. | The Fetch ends and stores; the form shows the answer, as in FEAT-009. | Blocker |
| 23 | Rate limit reached | The register NSDL asks to wait and no website knows the bond. | A `failed` run with `rateLimited`; the waiting time shows as today. | Blocker |
| 24 | Edit conflict | The owner changes an own value while a Fetch of the same bond stores. | Both stay: they are different columns of different tables; the row versions rise once each. | Blocker |
| 25 | Other user's data | — | One owner on one phone. | Not applicable — one owner |
| 26 | Deep link into the feature | — | An engine job has no link. | Not applicable — no screen |
| 27 | Old app version | An app with database version 2 opens a file of version 3. | It refuses the file and shows the fault screen; nothing is changed. Android does not install an older version over a newer one. | Accepted risk — owner: the Developer; the copy of version 2 lies beside the file |

## 4. Business rules and dependencies

### Business rules

The rules live once in `design/db/coverage/business-rules.csv` and `docs/planning/db_claude_core_rules_psrs_20261209.json`; the owner of all is the Developer.

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-13 | Each Fetch stores the raw answer of each website with the same columns. | AC-1 |
| DBC-14 | Raw answers live one day; the Fetch Run stays. | XC-6 |
| DBC-15, DBC-32 | A merged bond stays for good, also when it was only looked up. | AC-1 |
| DBC-28 (B10) | The websites' facts are written only by the fetch merge. | AC-2, XC-3 |
| DBC-41 | A rating that differs stays known after the raw answers are gone. | AC-5: the rating of every agency stays; new words below |
| DBC-29 | Danger, reason Rating lowered. | AC-6; new words in §11 |
| DBC-03 (B1) | A company is known by its issuer code or its name. | XC-5 |
| DBC-12 | A Fetch runs only when the owner asks for it. | no job starts this merge |
| DBC-01 (B1) | The same ISIN stands once per broker on the Watchlist. | XC-13: three names of one broker |
| B11, B12 | History and raw answers are never edited. | AC-2; only deleting raw answers by day is allowed |

**Words that change with this feature**, in one change request with FEAT-240:

| Place | Today | New |
|---|---|---|
| DBC-41 and rule X-MERGE | "the disagreeing rating SHALL be stored with the bond" | "the latest rating of every agency SHALL be stored with the bond" |
| DBC-29 (3), its acceptance row 2, `dangerReason` in four contract files, `definitions.py` | "the newest rating change since the purchase is a downgrade" | the words of §11, "A lowered rating" |
| `lookupIsin` in the contract | "nothing is saved by this call" | "the facts of the websites are stored; no Watchlist Entry is made" |
| FEAT-009: the sentence that a lookup saves nothing, edge case 8, and XC-3 where it says it | the lookup saves nothing | "the lookup stores the websites' facts and no Watchlist Entry" |
| `staleData` in `contracts/schemas/lookup.json` | "True when offline with last-known facts retained" | add: "or when a fact of this answer comes from an earlier Fetch, or a rating that no website confirmed in this one" |
| migration plan M1 (`design/db/migration-plan.md`) and `design/db/governance/retention-and-erasure.md` | a copy `bonds.before-vN.db` exists before the upgrade; nothing says how long it stays | "the copy stays, the engine never deletes it; it can hold bonds that were removed later; an upgrade needs free space of 3 times the file" |
| B1 in `business-rules.csv`, `L4_integrity_rules.md`, `P2_constraints_triggers.md` | "the same ISIN once per broker"; names are compared without capitals and outer spaces | add: ""Zerodha", "Kite" and "Zerodha-Kite" are one broker (`broker_key`)" |
| `rating` in the design (`bond_instrument.credit_rating`, `rating_agency`, `dissenting_rating`) | columns that are read | "no longer read since version 3; the ratings stand in `instrument_rating`" |

### Dependencies

| Operation | Features that use it |
|---|---|
| none | — |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `data_source` R | `createBond`, `lookupIsin`, `searchEntities` |
| `issuer_company` CU | `applyLookup`, `createBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getWatchMonths`, `lookupIsin`, `moveBond`, `searchEntities` |
| `bond_instrument` CU | `applyLookup`, `createBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getWatchMonths`, `lookupIsin`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync`, `updateBond` |
| `fetch_run` CU | `createBond`, `getAbout`, `getAlerts`, `getBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `getGoals`, `getSyncState`, `lookupIsin`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `source_snapshot` CRD | `createBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `lookupIsin`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `instrument_change` C | `createBond`, `getBondDetail`, `getBondFacts`, `getBondHistory`, `lookupIsin`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync`, `updateBond` |

| depends on → | FEAT-009 | FEAT-020 | FEAT-237 | FEAT-240 |
|---|---|---|---|---|
| FEAT-009 | — |  |  |  |
| FEAT-020 |  | — |  |  |
| FEAT-237 |  |  | — |  |
| FEAT-240 | ● | ● | ● | — |

What crosses each link, and whether this feature's change crosses it:

- **`lookupIsin` (FEAT-009, FEAT-010, FEAT-012, FEAT-022, FEAT-199):** the answer keeps its fields. Its facts and ratings can now be older than today, which `staleData` says. Crossed.
- **`createBond` (FEAT-021):** finds the bond already stored and links to it. Crossed, planned in §11.
- **Every reader of a rating:** reads the shown rating from one engine function instead of `credit_rating`. No such reader is built yet except the lookup. Crossed on paper only.
- **`refreshBondFacts`, `refreshWatchlist`, `triggerSync`:** not built; they call the same function later.
- **Issue 525 (FEAT-009):** the main terminal builds the choice of the shown rating and the line under it; this feature stores what they need. The function that finds the newest step is one and the same; whoever builds first makes it.

## 5. Paths

### Happy path

The owner fetches an ISIN, the engine stores what the websites said, and the form shows exactly that.

- **Starting state:** the app is open and online, the database has version 3, bond A is not stored.
- **Steps:**
  1. The app calls `lookupIsin`; the engine asks the websites with no transaction open.
  2. The engine checks every value against the limits.
  3. The engine chooses the winner of each fact and the latest rating of every agency.
  4. The engine opens one transaction and reads the stored facts.
  5. The engine joins stored and new facts and makes the history rows.
  6. The engine writes company, bond, ratings, run, snapshots and history, and commits.
  7. The engine answers with the joined facts.
  8. The engine deletes the raw answers of earlier days in a second transaction.
- **Finished when:** the form reads "Found" with the facts, and the database holds the same facts, one finished Fetch Run and one Source Snapshot for each asked website.

### Alternate routes (still a successful outcome)

| Route | What decides it | Steps | End state |
|---|---|---|---|
| A1 Known bond, nothing new | all facts equal | as above; step 5 makes no row | a new run and new snapshots; the time of the last Fetch is new |
| A2 Known bond, changed facts | at least one fact differs | as above | new values and one history row for each |
| A3 Fact missing today | a stored fact that the form shows was not sent, or a stored rating was not confirmed | as above; the stored value stays | `staleData` true, and the line on the form |
| A4 Bond not found | the websites answered and none knows it | 1, then the run is written | "Not Found"; no bond is stored |
| A5 Bond saved before without a Fetch | the bond exists with an empty time of the last Fetch | as above | facts filled, no history rows |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | no website answers in time | 30 s or no line | "Offline" or "No answer", the words of FEAT-009 | Try again |
| 2 | a value breaks a limit | the check | the next website's value, the stored value, "—" or "Not known" | nothing is needed |
| 3 | no fact is left | every value was refused | "Found" with empty boxes | fill them with own values (FEAT-240) |
| 4 | the file is busy for more than 5 s | the waiting time of SQLite | "App error" | Try again |
| 5 | a fault in the joining | an exception | "App error"; nothing stored | Try again |
| 6 | disk full, or the database refuses a row | the write raises | "App error"; nothing stored | make room on the phone, Try again |
| 7 | the app was closed | no reader of the answer | nothing; the facts are stored | fetch again |
| 8 | the clearing fails | the write raises | nothing; the Fetch is "Found" | nothing is needed; the next Fetch clears |

### Failures the app handles

`lookupIsin` keeps its answers as built. "Not Found" is no error: it is a 200 with the state `notFound`. The error codes are 400 `validationError`, 429 `rateLimited`, 502 `fetchFailed`, and 500 `internalError` also for a failed transaction. The app shows the messages of FEAT-009 for each; no new code is added.

### Screen states

| State | Shown |
|---|---|
| Idle | as FEAT-009 |
| Loading | "Checking", as FEAT-009; storing belongs to it |
| Empty | "—" and "Not known" for facts nobody sent and nothing stored |
| Error | the messages of FEAT-009 |
| Partial | the facts with the line "Not all facts are from today." |
| Success | "Found" with the facts |
| Conflict | none — the merge and the owner write different tables |
| Offline | "Offline", as FEAT-009 |

### Flow diagram

```mermaid
stateDiagram-v2
    [*] --> Ask: Fetch
    Ask --> Failed: no answer in time
    Ask --> Unknown: nobody knows the bond
    Ask --> Check: facts came
    Check --> Join: values inside the limits
    Join --> Store: stored and new facts joined
    Store --> Error: write fails, rolled back
    Store --> Found: committed
    Found --> Clear: raw answers of earlier days
    Clear --> [*]
    Failed --> Run: run written as failed
    Unknown --> Run: run written, no bond
    Error --> Run: a second short transaction
    Run --> [*]
```

## 6. Flow edges

| Edge | Answer |
|---|---|
| Abandonment and return | The owner leaves the form during a Fetch: the Fetch ends and stores; on return the form shows its answer, as in FEAT-009. |
| Prerequisites | Database version 3 and the 17 Data Source rows of the first start. |
| Multi-actor steps | The owner starts the Fetch, the engine does the rest. |
| Timing and expiry | At most 30 s for the websites and 300 ms at p95 for storing; raw answers live until the first Fetch of the next day. |
| Reversal | None: a stored Fetch is not taken back. A wrong fact is repaired by the next Fetch or by an own value (FEAT-240). |
| Cross-device continuation | Not supported: one phone. The stored facts are part of the backup. |
| End states | Stored (`succeeded` or `partial`, "Found") · Not found (`succeeded` with 0 websites that had the bond, "Not Found") · Failed (`failed`, "Offline", "No answer" or the waiting time) · Not stored (only the log, or a `failed` run, "App error"). |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner; the engine acts after the owner's Fetch.
- **New versus returning owner:** a new owner starts with no bond; an owner of the old app has bonds with the source `oldApp`, which the first Fetch updates with history rows.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| answers of the websites | facts and ratings | the limits of the tables, checked before the choice | `bond_instrument`, `issuer_company`, `instrument_rating` for good; `source_snapshot` for one day |
| the course of the Fetch | start, end, outcome, counts, error code | the word lists of the table | `fetch_run`, for good |
| changes | old value, new value, website, agency, day | written once | `instrument_change`, for good |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | C E-bond_instrument.isin, C E-bond_instrument.coupon_percent, C E-bond_instrument.field_sources, C E-fetch_run.run_outcome, C E-source_snapshot.fetch_outcome, C bond_instrument.has_no_end_date (new); DBC-13, DBC-32. |
| AC-2 | U E-bond_instrument.coupon_percent, C E-instrument_change.old_value, C E-instrument_change.new_value; B10, B11. |
| AC-3 | R E-bond_instrument.maturity_on, R instrument_rating.grade (new); DBC-28. |
| AC-4 | C E-bond_instrument.coupon_percent; SEC-18, R-PERCENT. |
| AC-5 | C instrument_rating.grade (new), U instrument_rating.rated_on (new), D instrument_rating.grade (new); DBC-41. |
| AC-6 | C E-instrument_change.rating_direction, C instrument_change.rating_agency (new), C instrument_change.rated_on (new); DBC-29. |
| AC-7 | C E-fetch_run.run_outcome, C E-fetch_run.error_code; NFR-REL-001. |
| AC-8 | R E-bond_instrument.credit_rating, C instrument_rating.grade (new), U E-bond_instrument.last_fetched_at; NFR-FLX-001, ADR-0005. |

### New data elements

All of version 3; the owner is the Developer, the class is public (facts of the market), except where said. The rows for `design/db/coverage/data-requirements-inventory.csv` come with the change request.

| Element | Meaning | Type and limits | Required |
|---|---|---|---|
| `bond_instrument.is_unrated` | a website says that the bond has no rating, and no agency has a row | 0 or 1 | yes, 0 |
| `bond_instrument.has_no_end_date` | a website says that the bond never ends | 0 or 1; never 1 beside a maturity date | yes, 0 |
| `bond_instrument.last_fetched_at` | changed: can be empty = never fetched | milliseconds above 0 | no |
| `instrument_rating.id` | the row | 26 characters | yes |
| `instrument_rating.bond_instrument_id` | the bond | link | yes |
| `instrument_rating.rating_agency` | the agency | the six words of today | yes |
| `instrument_rating.data_source_id` | the website that said it; empty = from the old app | link | no |
| `instrument_rating.grade` | the grade as shown, such as "AA(CE)" | 1 to 10 characters | yes |
| `instrument_rating.rated_on` | the day of the rating | date | no |
| `instrument_rating.last_seen_at` | when a website said it last | milliseconds above 0 | yes |
| `instrument_change.rating_agency` | whose rating changed | the six words; only when the fact is the rating; empty only in rows written before version 3 | no |
| `instrument_change.rated_on` | the day of the new rating; in the row of an end the day of the end | date; only when the fact is the rating; empty when the website names no day | no |
| `source_snapshot.all_ratings` | the ratings as this website sent them | JSON list, one day | no |
| `source_snapshot.has_no_end_date` | as above, for one website | 0, 1 or empty | no |
| `bond_position.broker_key` | the broker for comparing, worked out from `broker_name` by the database; class internal, as the name | text; never written by the engine | — |

One row for each bond and agency; for the agency "Other" one row for each bond, agency and website. The two unique keys stand in §11, "Keys that let two true ratings pass".

### History and deletion

Facts, runs and history stay for good (DBC-15, DBC-32). Raw answers are deleted after one day. The row of a rating is deleted when a website says that it ended; its history stays, with one row for the end. The copy `bonds.before-v3.db` stays and can hold bonds that the owner removes later (§12). Remove of a Watchlist Entry deletes nothing of this feature.

### Error paths, their tests and safe answers

Every row of the §5 error table has a case in §8. The owner sees only the messages of FEAT-009 and the one new line; no answer holds a path, a statement or a text of a website's error.

## 8. Test cases

Every case verifies one criterion. Common to all unless a row says otherwise: **owner** the Developer; **test data** synthetic bonds and saved answers of `apps/backend/tests/fixtures/`, no call to a real website; **setup** an empty database of version 3 for each case; **after** the folder is deleted. Automated cases live in `apps/backend/tests/test_feat237_store_*.py` and `apps/frontend/test/features/watchlist/` and carry their IDs in their names. Each case is written before its code and fails first.

### Test cases

| TC | Criterion | Kind | Given | Steps | Then | Level | Tags | Priority |
|---|---|---|---|---|---|---|---|---|
| FEAT-237.TC-1 | AC-1 | positive | bond A is unknown; saved answers of 17 websites: 15 with facts, 1 unknown, 1 late | 1. Look the ISIN up. | 1 bond with the facts and their websites; 1 run `partial`; 17 snapshots; 0 history rows | integration | feature, regression · automated | critical |
| FEAT-237.TC-2 | AC-1 | positive | a website that calls the bond perpetual and sends 28-02-2099 | 1. Look the ISIN up. | the mark for no end date is 1 and the maturity date is empty; the answer says no end date | integration | feature · automated | critical |
| FEAT-237.TC-3 | AC-1 | negative | a website answers with facts of another ISIN | 1. Look the ISIN up. | its facts are not stored; its snapshot says `error` | integration | feature · automated | critical |
| FEAT-237.TC-4 | AC-2 | positive | bond A stored; NSDL now sends 9.60 percent | 1. Look the ISIN up. 2. Look it up again. | one history row 9.50, 9.60, NSDL after both | integration | feature, regression · automated | critical |
| FEAT-237.TC-5 | AC-2 | negative | bond A stored; the name comes as "Example Finance Ltd" | 1. Look the ISIN up. | no history row and the stored name stays | integration | feature · automated | scheduled |
| FEAT-237.TC-6 | AC-2 | boundary | bond A stored; the coupon comes as 9.50004 percent | 1. Look the ISIN up. | rounded to 9.5000: no history row | unit | feature · automated | scheduled |
| FEAT-237.TC-7 | AC-3 | positive | bond A stored; no website sends a maturity date | 1. Look the ISIN up. | 19 Jan 2032 in database and answer; `staleData` true | integration | feature, regression · automated | critical |
| FEAT-237.TC-8 | AC-3 | negative | bond A stored with CRISIL AA and CARE AA; all shown facts and both ratings come again, CARE with a later day; no website sends the stored series and start date | 1. Look the ISIN up. | `staleData` false; series and start date stay stored | integration | feature · automated | critical |
| FEAT-237.TC-9 | AC-3 | positive | the engine answers with `staleData` true | 1. Tap Fetch. | the line "Not all facts are from today." stands once under "Found"; without `staleData` it is absent | widget | feature, regression · automated | critical |
| FEAT-237.TC-10 | AC-4 | positive | Bond Central sends 950 percent, India Bonds 9.50 | 1. Look the ISIN up. | 9.50 stored and answered; one `data_rejected` event without the number 950 | integration | feature, regression · automated | critical |
| FEAT-237.TC-11 | AC-4 | negative | the only coupon is 950 percent; the bond is unknown | 1. Look the ISIN up. | the coupon is empty in database and answer | integration | feature · automated | critical |
| FEAT-237.TC-12 | AC-4 | boundary | coupon 0, 100 and 100.0001; credit day 1, 31, 32; start date on and after the maturity date | 1. Check each value. | only the last of each list is refused | unit | feature · automated | critical |
| FEAT-237.TC-13 | AC-5 | positive | CRISIL AA and CARE AA stored; ICRA AA+, CARE A+ and an old CRISIL rating come | 1. Look the ISIN up. | three rows as in AC-5 | integration | feature, regression · automated | critical |
| FEAT-237.TC-14 | AC-5 | negative | a website says that the rating of ICRA is withdrawn; another website still names the older one | 1. Look the ISIN up. | the row of ICRA is gone and does not come back; the others stay | integration | feature · automated | critical |
| FEAT-237.TC-15 | AC-5 | boundary | two grades of one agency on one day; two agencies without a known name from two websites | 1. Look the ISIN up. | the weaker grade stands; two rows "Other" | integration | feature · automated | critical |
| FEAT-237.TC-16 | AC-6 | positive | rows a, b, d, f and o of AC-6 | 1. Run each row. | the result of each row | integration | feature, regression · automated | critical |
| FEAT-237.TC-17 | AC-6 | negative | rows c, e and j of AC-6 | 1. Run each row. | no new step; an earlier lowering stays | integration | feature, regression · automated | critical |
| FEAT-237.TC-18 | AC-6 | boundary | row i; short-term grades A2+ and A3+ beside A-; the same list of NSE read twice | 1. Run each case. | a downgrade without an old grade; short-term grades make no step; one history row and not two | integration | feature · automated | critical |
| FEAT-237.TC-19 | AC-7 | positive | bond A stored; no website answers | 1. Look the ISIN up. | every table but `fetch_run` unchanged; one run `failed`, `fetchFailed`; the answer 502 | integration | feature, regression · automated | critical |
| FEAT-237.TC-20 | AC-7 | negative | a test makes the third write of the transaction fail | 1. Look the ISIN up. | 0 changes in all tables but `fetch_run`; the answer 500; the app shows "App error" | integration | feature, regression · automated | critical |
| FEAT-237.TC-21 | AC-7 | boundary | every website answers and none knows the bond | 1. Look the ISIN up. | one run `succeeded`, 0 bonds, 0 snapshots; the answer is 200 with the state `notFound` | integration | feature · automated | critical |
| FEAT-237.TC-22 | AC-8 | positive | the file of version 2 of AC-8 | 1. Start the engine. | version 3; equal counts; equal values; 0 broken links; the copy of version 2 | integration | feature, regression · automated | critical |
| FEAT-237.TC-23 | AC-8 | negative | the same file; a test stops the upgrade in the middle | 1. Start the engine. 2. Start it again. | after 1 the file is version 2, byte for byte the same rows; after 2 it is version 3 | integration | feature · automated | critical |
| FEAT-237.TC-24 | AC-8 | boundary | a file of version 1; an empty file of version 2 | 1. Start the engine for each. | both reach version 3 | integration | feature · automated | scheduled |
| FEAT-237.TC-25 | XC-1 | negative | a planted Flutter file that opens the database and a planted statement outside the repository | 1. Run the import-boundary check. | 2 violations, each with its file | static | regression · automated | critical |
| FEAT-237.TC-26 | XC-2 | negative | a website error that holds an address, a page text and the ISIN | 1. Look the ISIN up. 2. Read `fetch_run`, `source_snapshot` and the answer. | none of the three texts is found | integration | regression · automated | critical |
| FEAT-237.TC-27 | XC-3 | negative | own values for all 11 facts; a bought bond with payments; every website value differs | 1. Look the ISIN up. | own values and the five tables of the owner are the same byte for byte | integration | feature, regression · automated | critical |
| FEAT-237.TC-28 | XC-4 | negative | the five wrong values of XC-4 among right ones | 1. Look the ISIN up. | 4 are refused, the name is cut, the rest is stored | integration | regression · automated | critical |
| FEAT-237.TC-29 | XC-5 | negative | two companies with an active bond; the first comes with the name of the second | 1. Look the ISIN up. | the stored name stays; the other facts are stored | integration | feature · automated | critical |
| FEAT-237.TC-30 | XC-6 | positive | snapshots of yesterday 23:59 and today 00:01 Indian time | 1. Look an ISIN up. | those of yesterday are gone; all runs stay | integration | feature, regression · automated | critical |
| FEAT-237.TC-31 | XC-6 | negative | a test makes the clearing fail | 1. Look the ISIN up. | the answer 200 with the facts; one event in the log | integration | feature · automated | scheduled |
| FEAT-237.TC-32 | XC-7 | positive | a stored Fetch with 2 history rows | 1. Read the log. | one event with the counts; ISIN, name, grades and amounts of the bond are absent | integration | regression · automated | critical |
| FEAT-237.TC-33 | XC-8 | boundary | 500 bonds and 10,000 history rows on the reference phone | 1. Store 20 Fetches with saved answers. 2. Measure. | at most 300 ms at p95 | manual | regression · manual only | scheduled |
| FEAT-237.TC-34 | XC-9 | negative | a kill at a random moment while storing, 20 runs | 1. Look up and kill. 2. Start again. | each time wholly before or wholly after; no run is `running` | integration | regression · automated | scheduled |
| FEAT-237.TC-35 | XC-10 | boundary | two lookups of one new ISIN at the same moment, with the same start time | 1. Send both. | 1 bond, 2 runs, 0 errors | integration | regression · automated | critical |
| FEAT-237.TC-36 | XC-11 | positive | the line on the form at 100 and 200 percent letters, width 320 dp | 1. Read the semantics. 2. Look for cut text. | read once after "Found"; nothing is cut | widget | feature · automated | critical |
| FEAT-237.TC-37 | AC-5 | boundary | an unnamed agency without a website from the old app; then unnamed agencies from two websites, one of them with two ratings | 1. Look the ISIN up. 2. Look it up again. 3. Insert a second row without a website directly. | after 1 and after 2 two rows "Other", one for each website, the weaker grade of the website with two; the row without a website is gone; the database refuses 3 | integration | feature, regression · automated | critical |
| FEAT-237.TC-38 | AC-6 | positive | saved answers for 3 Fetches of one bond that is not stored: CARE AA-; CARE withdrawn; CARE A+ of a later day. Between Fetch 1 and 2 the bond is bought. No row is written by the test itself. | 1. Fetch 1; count the rows of `instrument_change`. 2. Fetch 2; read the new row column by column. 3. Fetch 3. 4. Ask the function for Danger. | 0 rows and one rating after 1; the row of the end as in g and no rating after 2; the downgrade from AA- to A+ after 3; Danger by CARE, which was not there after 2 | integration | feature, regression · automated | critical |
| FEAT-237.TC-39 | AC-6 | negative | rows m and n of AC-6 | 1. Run each row. | no downgrade and no upgrade; n writes nothing | integration | feature, regression · automated | critical |
| FEAT-237.TC-40 | AC-6 | boundary | rows k and l of AC-6; then the answers of l once more | 1. Run each. | the answer 200 each time; 2 rows for k, 2 rows for l, 0 more for the repeat | integration | feature, regression · automated | critical |
| FEAT-237.TC-41 | AC-8 | boundary | a file of version 3 with `bonds.before-v2.db`, `bonds.before-v3.db` and `legacy-bonds.db`; the clock 1 year after the upgrade | 1. Start the engine twice. 2. Remove a bond that the copies hold. 3. Start again. | all three files are the same byte for byte | integration | feature · automated | critical |
| FEAT-237.TC-42 | AC-8 | negative | a file of version 2; free space of 2.9 times its size, then of 3 times | 1. Start the engine for each. | first: version 2, no copy left, the fault screen with `Phone storage is full — free some space and try again.`; then: version 3 | integration | feature · automated | critical |
| FEAT-237.TC-43 | XC-12 | boundary | downgrades of 9, 10 and 11 Dec and one without a day found on 10 Dec; the purchase of 10 Dec | 1. Ask the function for each. | no, yes, yes, yes | unit | feature, regression · automated | critical |
| FEAT-237.TC-44 | XC-12 | negative | CARE lowered after the purchase; an upgrade row without an agency; the row of an end and one from AA- to AA- after it | 1. Ask the function. | CARE stays lowered | unit | feature, regression · automated | critical |
| FEAT-237.TC-45 | XC-13 | positive | the file of version 2 of XC-13 | 1. Start the engine. 2. Compare `bond_position` with the copy of version 2. 3. Count the brokers of the bond with both names. | equal in every earlier column; 2 entries, 1 broker | integration | feature, regression · automated | critical |
| FEAT-237.TC-46 | XC-13 | negative | an old entry at "Kite" | 1. Save the same ISIN at "Zerodha-Kite", " zerodha kite ", "ZERODHA" and "Zerodha- Kite". 2. Add one at "Groww" and rename it to "Zerodha". | rule B1 refuses all four and the renaming; "Kite" stays | integration | feature, regression · automated | critical |
| FEAT-237.TC-47 | XC-13 | boundary | an old entry at "Kite"; entries without a broker | 1. Save at "Kite Bonds". 2. Save without a broker, then with two spaces. 3. Rename "Kite" to "Zerodha-Kite". 4. Do the same for an ISIN that also has an old entry at "Zerodha", then remove that entry and try again. | taken; the second without a broker is refused, as today; renamed; refused by B1, then renamed | integration | feature · automated | critical |
| FEAT-237.TC-48 | XC-13 | positive | an ISIN watched at "Zerodha", "Kite" and "Grip" since version 2 | 1. Change the note of "Kite". 2. Move "Kite" to the Portfolio. | the note is stored; one entry is left, bought, with the name "Kite" | integration | feature, regression · automated | critical |
| FEAT-237.TC-49 | XC-13 | negative | a file of the old app with one ISIN at "Zerodha" and at "Kite", imported straight into version 3 | 1. Start the engine. | the first entry is imported; the second stays in `legacy-bonds.db` and an alert names it with the rule | integration | feature · automated | critical |
| FEAT-237.TC-50 | XC-13 | boundary | a table of 12 writings of broker names, among them a tab, a hard space and two spaces inside | 1. Clean each name as before a save. 2. Work out the key in the engine and in the database. | equal for each; the writings of "Zerodha-Kite" with a tab or a hard space give the key `zerodha-kite` | unit | feature, regression · automated | critical |
| FEAT-237.TC-51 | AC-6 | boundary | rows l, p and q of AC-6; for q once a website with a day and once one without a day | 1. Run each row through the engine. | l: AA- to A+; p: AA- stays, no new row; q: one downgrade each time, and only one row for CARE | integration | feature, regression · automated | critical |
| FEAT-237.TC-52 | AC-3 | positive | bond A stored with CRISIL AA and CARE AA; every fact and CRISIL come again; CARE is not named, then named with a day of 2024 | 1. Look the ISIN up for each. | both ratings stay; `staleData` true both times | integration | feature, regression · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1, TC-2 | TC-3 | not applicable — the criterion has no range |
| AC-2 | TC-4 | TC-5 | TC-6 |
| AC-3 | TC-7, TC-9, TC-52 | TC-8 | not applicable — the criterion has no range |
| AC-4 | TC-10 | TC-11 | TC-12 |
| AC-5 | TC-13 | TC-14 | TC-15, TC-37 |
| AC-6 | TC-16, TC-38 | TC-17, TC-39 | TC-18, TC-40, TC-51 |
| AC-7 | TC-19 | TC-20 | TC-21 |
| AC-8 | TC-22 | TC-23, TC-42 | TC-24, TC-41 |
| XC-1 | not applicable — the case of the other kind proves the criterion | TC-25 | not applicable — the case of the other kind proves the criterion |
| XC-2 | not applicable — the case of the other kind proves the criterion | TC-26 | not applicable — the case of the other kind proves the criterion |
| XC-3 | not applicable — the case of the other kind proves the criterion | TC-27 | not applicable — the case of the other kind proves the criterion |
| XC-4 | not applicable — the case of the other kind proves the criterion | TC-28 | not applicable — the case of the other kind proves the criterion |
| XC-5 | not applicable — the case of the other kind proves the criterion | TC-29 | not applicable — the case of the other kind proves the criterion |
| XC-6 | TC-30 | TC-31 | not applicable — the case of the other kind proves the criterion |
| XC-7 | TC-32 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-8 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-33 |
| XC-9 | not applicable — the case of the other kind proves the criterion | TC-34 | not applicable — the case of the other kind proves the criterion |
| XC-10 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-35 |
| XC-11 | TC-36 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-12 | not applicable — the case of the other kind proves the criterion | TC-44 | TC-43 |
| XC-13 | TC-45, TC-48 | TC-46, TC-49 | TC-47, TC-50 |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| TC-1 … TC-52 | unexecuted | — | — | — | — |

A run updates this table and the traceability matrix in the same change. A changed criterion marks its cases "reassess".

### Exploratory charter

Not required: risk class Normal (Test Plan §9.10).

## 9. Open questions, assumptions and decisions

### Open questions

None blocking. The five questions of the outline are answered (§13).

### Decision log

| Date | Who | Decision | Why |
|---|---|---|---|
| 2026-12-26 | the Developer | The facts are stored at Fetch. | DBC-13, DBC-32; Save needs no website |
| 2026-12-26 | main terminal t2cx, a technical point | One database version 3 for FEAT-237 and FEAT-240. | one rebuild and one change request |
| 2026-12-26 | the Developer | The rating of every agency is kept; any step down of one agency is Danger; no softer level. | nothing is hidden (issue 525) |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | Ratings get a table of their own, one row for each bond and agency. | §11, way A |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | A step is counted from the day of the rating, not from the day the app found it. | a downgrade from before the purchase is no Danger |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | An ended rating keeps an earlier Danger. | Danger ends only with a later upgrade of the same agency |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | A step dated on the day of the purchase counts for Danger. | the hour is not known, and a danger is never hidden |
| 2026-12-26 | main terminal t2cx, from the documents | The engine deletes no copy of the database. | `docs/build/features/FEAT-009/build-gate.json` 6.5 and `design/db/operations/legacy-import.md`; deleting data of the owner needs the yes of the Developer |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "Zerodha", "Kite" and "Zerodha-Kite" are one broker by a calculated column; saved names stay. | FE-D-19; no row of the owner is rewritten |

### Assumptions

1. We assume NSE sends the older ratings with their days, because in 6 of the 12 saved bonds one agency has ratings of two or more days. If that is not true, the first Fetch cannot say "lowered" and AC-6 rows f and i must be revisited.
2. We assume the word of NSE for a lowered rating holds "downgrad", because "Upgrade" and "Reaffirm" are the words in the saved answers and none is a downgrade. If that is not true, only row i of AC-6 must be revisited; the other rows compare grades.
3. We assume that a rating of the old app belongs to the agency stored with it. If the agency is empty, the rating is stored as "Other" without a website and is never compared; the first Fetch that finds a rating deletes that row without a history row, and the value stays in the old column `credit_rating`.

### Unknowns

None that changes the design. Not proven on a real answer: a lowered rating, because no saved answer holds one.

### Boundaries for the builder

1. Do not open a transaction before the last website has answered.
2. Do not write `own_values`, and do not touch the tables of the owner.
3. Do not read `credit_rating`, `rating_agency` and `dissenting_rating` of `bond_instrument` after version 3.
4. Do not change a released version of the database (v001, v002).
5. Do not call a real website from a test.
6. Do not start before the change request for the schema, the contract, DBC-29 and DBC-41 has the Developer's yes.

## 10. Review record

### Review record

| Field | Value |
|---|---|
| Spec version reviewed | none yet |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | Kimi — developer and tester; AGY — security reviewer and tester; the Developer — product owner; the Developer — designer for the one new line |
| Where | the audit before the build and the pull request into `feat` |
| In review → verdict | not started |
| Outcome | pending |
| Rationale | pending |
| Open risks | see §11 "Risks" |
| Conditions and deadlines | the change request (schema, contract, rules) has the Developer's yes before the first line of code |
| Follow-ups | the size, and the feature number in the inventory lists |

### Review items

The author's own check; the reviewers decide.

| Item | Status | Note |
|---|---|---|
| Clarity | pass | terms and the example bond stand at the top of §2 |
| Completeness | pass | every step has its error path; 27 edge kinds |
| Consistency | accepted risk | DBC-29, DBC-41, the contract and FEAT-009 say other words until the change request; owner: the Developer |
| Correctness | pass | limits from `design/db/schema.sql`; 300 ms from the approved latency budget |
| Testability | pass | 52 cases, each for one criterion |
| Scope | pass | 9 named non-goals |
| Contracts and data | accepted risk | contract words and database version 3 wait for the yes; owner: the Developer |
| Release safety | pass | forward only, with a copy of version 2 |
| Dependencies | pass | FEAT-236 is done; order with issue 525 in §4 |

## 11. Four-layer outline

- **Front end:** none — Engine (no screen); the feature has no screen of its own.
- **Contract:** none — an engine job; no operation of the contract calls it.
- **Database:** `data_source` R, `issuer_company` CU, `bond_instrument` CU, `fetch_run` CU, `source_snapshot` CRD, `instrument_change` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: yes, §12.
- **Back end:** engine job `triggerSync (SyncService.trigger_sync)` (`design/backend/async-jobs/async-catalog.json`) → service `` → repositories; no controller and no HTTP route; each write is one transaction (NFR-CAP-002); database CRUD rows SYS-FETCH-MERGE.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.csv`).
- **Security:** SEC-01, SEC-16, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-REL-001; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-013, DC-023.
- **Domain entities:** Data Source, Issuer Company, Bond Instrument, Fetch Run, Source Snapshot, Instrument Change.
- **Observability:** the job and start-up events of the engine log (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Added by the author:** SEC-09, because `fetch_run.error_detail` and `source_snapshot.error_message` hold only the kind of failure, never an address, a page text or a stack trace.
- **CRUD letters:** the first Fetch of a bond creates its rows, a later one updates them. The rows of `source_snapshot` of earlier days are deleted (FR-012); the midnight job deletes them too.
- **DC-013, no automatic deletion:** kept. No record of the owner is deleted: no bond, watch entry, amount or payment. The engine clears only raw answers after one day, as DBC-14 asks, and the row of a rating that its agency ended; the history of that rating stays.
- **Migration:** database version 3 (question 2; §12 "Data migration").
- **Size:** tier L of `sizeTiers` (`tools/sequence/work-order.json`), since the decision that all ratings are kept: a new table is a tier L trigger. Without it the feature was tier M. So all 13 sections are written in pass 2, and the locks of the schema and the contract are opened by a change request.
- **New table:** `instrument_rating` is missing in the generated lines above and in the header, because the locked schema does not have it yet.

### What is written, when and in which transaction

The websites are asked first, with no transaction open (S5-L2-3.1), and their values are checked. Then one `BEGIN IMMEDIATE … COMMIT` writes, in this order:

| Step | Table | What is written |
|---|---|---|
| 1 | `issuer_company` | created on the first Fetch of a company (code = ISIN characters 4 to 7); the name is changed only when it differs after `company_key`, so "Ltd" and "Limited" cause no change |
| 2 | `bond_instrument` | created or changed: the facts, `field_sources` (website of each fact), `is_unrated`, `has_no_end_date`, `last_fetched_at` |
| 2b | `instrument_rating` (new) | one row for each agency: created, replaced by a later rating of the same agency, or removed when a website says that it ended |
| 3 | `fetch_run` | one finished row: start, end, trigger, outcome, number of websites that answered and that failed |
| 4 | `source_snapshot` | one row for each asked website, also for one that failed, did not know the bond or came too late; the same columns each time (DBC-13) |
| 5 | `instrument_change` | one row for each fact whose stored value changed, with old value, new value and website; none on the first Fetch and none when nothing changed |

`data_source` is only read. The pauses of a website stay in memory, as built. The design note S6-L3-6.9 clears two columns of `data_source` in this transaction, but the CRUD matrix gives this feature only R; this plan follows the matrix.

### The form and the database hold the same

1. **Check before the choice.** Each value of each website is checked against the limits of the tables: allowed words, length, range, and start date not after maturity date. Texts longer than their column (company and bond name 120 characters) are cut and the coupon is rounded to 4 decimals here, once, for both.
2. **A refused value counts as not sent by that website.** The next website that has a valid value wins. The log says `data_rejected` with website, fact and rule, without the value.
3. **One result for both.** Inside the transaction the stored facts are read and joined with the valid facts of today. That one result is stored, and after COMMIT the same result is the answer to the form. The form no longer gets the facts by a second way.
4. **What the owner sees for a refused value:** the value of the next website; without one, the value stored earlier; without that, "—", and "Not known" for the rating and its agency, the words the form uses today.
5. **A fact or a rating from an earlier Fetch is marked.** When a stored fact that the form shows was not sent, or a stored rating of any agency was not confirmed (§2), the answer sets `staleData`, a field that exists, and the form shows one line: "Not all facts are from today." Without it, an old rating would look confirmed today. The line is new on the form; the Developer sees it at Stop 1.
6. **The company name (rule B1)** is checked in the same transaction, before it is written. A name that belongs to another company with an active bond is not stored; the form shows the stored name, or "—".
7. If the database still refuses a write, that is a fault in the check: nothing is stored and the form shows "App error". This replaces, for one ISIN, the design rule S5-L2-4.1 that skips a refused record and goes on.

### The ratings of all agencies

The Developer, 2026-12-26 (issue 525): nothing is hidden. The two boxes show the weakest rating, with equal grades the newest, and the line under them names the rating of every agency. This feature stores them.

| Way | Good | Weak |
|---|---|---|
| **A. A table `instrument_rating`**, one row for each bond and agency | the database checks agency, grade and date and links the website; each agency is compared with its own earlier rating | a new table: tier L |
| B. A JSON list on `bond_instrument` | no new table | a list in one column breaks the rule "no lists" of the logical design (`L3_normalisation.md`); nothing in it is checked |
| C. As planned until now: one rating, `dissenting_rating` and `dissenting_agency` | the smallest change | a third agency is lost |

**Recommendation: A.**

- **Columns:** the bond, the agency, the grade, the date of the rating (can be empty), the website (empty = from the old app), the time it was last seen. Two agencies without a known name ("Other") are told apart by their website. When one website names two of them, its row holds the newest, on one day the weaker one, and that Fetch records no step for them, because they can be two agencies.
- **Which one stays**, for a stored and a new rating of the same agency; the first line that fits decides:
  1. The stored one is from the old app (no website): the new one replaces it, from any website, also without a day. This goes before the rule of the same website in `replaces`, which would never let go of a rating without a day.
  2. Both have a day: the later one stays; an older answer never replaces it. **On the same day the weaker grade stays**, whichever was stored first, as inside one answer.
  3. Only one has a day: the one with the day stays, unless the new one without a day comes from the website that gave the stored one.
  4. Neither has a day: the new one replaces the stored one of the same website; from another website the weaker grade stays.

  Rules 1 and 2 for the same day are new code beside `replaces`, which compares only answers of one Fetch.
- **A silent website** changes nothing, so the shown rating no longer depends on who answered.
- **Which one shows** is worked out when it is read, because the two-year limit depends on today. It is not stored a second time. The rules for the boxes and the line are those of issue 525.
- **`is_unrated`** is true only when a website says so and no agency has a row.
- **The columns of today:** version 3 copies `credit_rating` and `rating_agency` into the new table and then nothing reads them; they are dropped in a later version, as the migration plan asks. The import of the old app writes the new table from then on. A rating from the old app has no date; the first Fetch that finds a rating replaces it (rule 1 above), with a history row. `dissenting_rating` was never written and is not used.
- **Raw answers:** one website can name two agencies, but `source_snapshot` has one place. It gets the column `all_ratings` (JSON), which is right for a raw copy that lives one day.
- **History:** `instrument_change` gets the columns `rating_agency` and `rated_on` (the day of the new rating). Its unique key of today (bond, fact, time) refuses the second of two agencies that change in the same Fetch, so ratings get a key of their own, as described next.
- **The rating audit** (DBC-41, `ratingAudit`) reads "mismatch" from the rows instead of from `dissenting_rating`.

**Keys that let two true ratings pass.** Tried on `design/db/schema.sql` in memory: all cases of AC-6 rows k and l are stored, and the same step a second time is refused.

```sql
CREATE UNIQUE INDEX uq_instrument_rating_1 ON instrument_rating (
  bond_instrument_id, rating_agency,
  CASE WHEN rating_agency = 'other' THEN coalesce(data_source_id, '') ELSE '' END);

DROP INDEX uq_instrument_change_1;
CREATE UNIQUE INDEX uq_instrument_change_1 ON instrument_change (
  bond_instrument_id, changed_field, changed_at) WHERE changed_field <> 'credit_rating';
CREATE UNIQUE INDEX uq_instrument_change_2 ON instrument_change (
  bond_instrument_id, coalesce(rating_agency, ''),
  CASE WHEN rating_agency = 'other' THEN data_source_id ELSE '' END,
  coalesce(rated_on, changed_at), coalesce(new_value, '')) WHERE changed_field = 'credit_rating';
```

- SQLite treats two empty values as different; `coalesce` closes that gap for a rating without a website.
- On one day only a weaker grade replaces a grade, so the new grade tells two steps of one day apart.
- The engine writes at most one rating row for each agency in one Fetch. A row that the key knows already is the same step: it is passed over (`ON CONFLICT DO NOTHING` for this key only) and never fails the Fetch.
- **Rows written before version 3** have neither agency nor day. The upgrade leaves them as they are, because history is never edited. No code of version 2 writes this table, so none is expected. A reader puts them in a group of their own and takes the Indian day of `changed_at` (XC-12).

### A lowered rating

Decided by the Developer, 2026-12-26: the same rating is no issue, a higher one is good, and a lower one is Danger, in red, in the label itself, even by the smallest step (AA to AA-). There is no softer level.

1. **Each agency is compared only with its own earlier rating**, in the order of the rating dates. One step down is a `downgrade`, one step up an `upgrade`, at any grade. AA, AA(CE), AA(SO) and PP-MLD AA are the same step, as today: the reader drops "PP-MLD", and the endings stay in the shown grade and are not compared. A new outlook is no change. On one day the weaker grade counts.
2. **An agency seen for the first time is no change.** If it is weaker than the others, the amber line names it; BB+ or lower keeps its red risk sign.
3. **A silent website changes nothing.** A rating that another website tells for the same agency is compared in the same way.
4. **A rating that ended is no upgrade.** Its row in `instrument_rating` goes, its history stays, and a Danger stays too. When the agency rates the bond again, the new rating is compared with the last one before the end:
   - **The row of the end** in `instrument_change`: `changed_field` = `credit_rating`; `old_value` = the grade that stood in `instrument_rating`; `new_value` empty; `data_source_id` = the website that said it; `rating_agency` = the agency; `rated_on` = the day of the end, or empty; `rating_direction` empty; `changed_at` = the time of the Fetch.
   - **The grade to compare with** is the last grade of §2: first the row in `instrument_rating`, else the newest history row of that agency, and there the new value, or the old value when the new one is empty. So the grade is known also when the first Fetch wrote no history row.
   - **After an end** the same grade of a later day brings the row back, with a history row without a direction. A rating that is not later than the day of the end does not come back; the rule is `ends` of the engine, which also reads the row of the end. When one of the two days is missing, only the website that said the end is held back, and only in that same answer.
   - One Fetch that brings an end and a later rating of the same agency writes one row, from the last grade to the new one.
5. **When Danger ends:** only with a later upgrade by the same agency. A confirmed rating (Reaffirm) does not end it. Any step up ends it, also when the rating is then still below the one at the purchase; DBC-29 says "a later upgrade" and nothing more.
6. **Since the purchase** is counted from `rated_on`; without a day, from the day the change was found. So a downgrade from before the purchase that is found later is no Danger, and one from after the purchase counts also when the app finds it late. **The day of the purchase itself counts**, because the hour is not known. The newest row with a direction decides for each agency; rows without one are passed over.

**DBC-29 (3) today:** "the newest rating change since the purchase is a downgrade; it ends with a later upgrade". With two agencies this is wrong: an upgrade by CRISIL would end the Danger that CARE caused. **New words, for the change request:** "Danger, reason Rating lowered: for at least one agency, its newest rating change since the purchase is a downgrade; it ends with a later upgrade by the same agency". The same words go to `dangerReason` in the contract and to `definitions.py` of the database design. The states, their order and the reasons stay.

**"Lowered from AA" at the first Fetch, before anything is stored**

- NSE sends older ratings of each agency with their days. In the saved answers one bond has 7 ratings by CRISIL and another goes back to June 2024 by ICRA. `gateways/nse/read.py` keeps only the newest one of each agency and drops the rest.
- **Plan:** the reader also hands on the earlier ratings (new field `earlier_ratings` of `SourceFacts`). One function of `rules.py` puts the ratings of one agency from all websites in the order of their days and finds the newest step. The answer of the lookup gives each agency its `loweredFrom` and the day. This needs no database, so it can be built with issue 525.
- **On the form** (locked board `watchlist_final_add_form.html`, FE-D-18, built with issue 525): a red line "Danger: CARE lowered it from AA to AA-", and red Rating boxes when the lowered rating is the shown one. It stays until that agency gives an upgrade. A raised rating gets a green line "ICRA raised it from AA to AA+".
- **The newest step** comes from one list for each agency: its last grade and every rating the websites sent, in the order of the days. So a step between two Fetches is not missed when the grade is back at the stored one (AC-6 row o).
- **At the first store** the newest step of each agency is written to `instrument_change` with its `rated_on` and the website NSE. So a bond that was bought before its first Fetch gets the right status at once. A step that is stored already is not written again.
- **Limits:** the list of NSE can begin after the earlier grade: one saved bond has the action "Upgrade" by Acuité, and no earlier grade stands in the list. For a downgrade the form then says "Danger: CARE lowered it" without the grades, and the history row has no old value. No saved answer holds a lowered rating, so the word NSE uses for it is not proven; the comparison of the grades does not need the word. NSE did not answer or does not know the bond: the app compares from its own first stored rating on.
- **Tests first:** AA to AA- by one agency; the same with an upgrade by another; a Reaffirm after it; an upgrade after it; an end and a new rating after it, also when the first Fetch wrote no history row; two steps on one day; two unnamed agencies on one day; a silent website; a downgrade before the purchase; a list without the earlier grade; short-term grades such as A2+, which are not compared.

### Own values of the owner (FEAT-240)

1. Own values stand in `bond_position.own_values`, on the owner's entry (FEAT-240 §11). The merge never writes that table, so it cannot overwrite one. A test stores own values for all 11 facts, runs a merge with other values and compares the column byte by byte.
2. The merge still updates the website's value beside an own value, so the line "Website: …" is right after each Fetch.
3. `instrument_change` holds only changes of the websites' values. An own value never makes a row there, and `rating_direction` never compares with one.
4. The rule "the form and the database hold the same" is about the websites' values. For a bond that is watched, the answer of the lookup carries the stored own values in a field of their own.
5. The first Fetch of a bond that was saved without one fills the websites' columns and leaves the own values as they are.

### One broker, three names

The suggested broker is now "Zerodha-Kite" (FE-D-19). Bonds of the old app can hold "Zerodha" or "Kite". Two triggers compare names without capitals and outer spaces only, so one broker counts as three.

| Way | Good | Weak |
|---|---|---|
| **A. A calculated column `broker_key`** on `bond_position` (`GENERATED … VIRTUAL`) | the rule stands once in the database; it is added without rebuilding the table; no saved row is written; the same way as `issuer_company.normalised_name` | a further broker with two names needs a new database version |
| B. The three names inside each trigger | no column | the same list in four places; the engine needs a fifth |
| C. A table of broker names | a new name is one row | a new table with its own rules, for one broker |
| D. Rewriting the old names | nothing to compare | changes what the owner saved; ruled out |

**Recommendation: A.** Tried on `design/db/schema.sql` in memory with rows of version 2: rows unchanged, the cases of XC-13 (1) to (5) as written.

```sql
ALTER TABLE bond_position ADD COLUMN broker_key TEXT GENERATED ALWAYS AS (
  CASE WHEN replace(replace(lower(trim(coalesce(broker_name, ''))), ' ', ''), '-', '')
            IN ('zerodha', 'kite', 'zerodhakite') THEN 'zerodha-kite'
       ELSE lower(trim(coalesce(broker_name, ''))) END) VIRTUAL;
```

- **Who uses it:** the triggers `tr_bond_position_bi_b1_one_active` and `tr_bond_position_bu_b1_same_broker` compare `broker_key`, and `v_bond_position` gets the column. Every other name is compared as today.
- **Old twins stay:** a trigger looks only at new and changed rows, so an ISIN saved at "Zerodha" and at "Kite" keeps both entries. The owner can edit each and remove one; the engine removes none. Renaming "Kite" to "Zerodha-Kite" is refused by B1 while the entry at "Zerodha" exists. This is intended: it would write a new duplicate. After one twin is removed the other can be renamed.
- **Cleaning before saving:** `broker_key` folds only ordinary spaces and the hyphen. The engine therefore cleans a broker name before it saves it: a tab, a hard space and a line break become one ordinary space, and outer spaces go. A row that was saved before with such a sign keeps its name and its own key.
- **At the Move** nothing compares broker names: rule B18 drops all other entries of the ISIN. `holding.broker_ref` is the reference of the order and no broker name, so it stays as it is.
- **The banner of FEAT-011** has to look for the entry with the same `broker_key` and to show its name as saved. Today `saved_entry` returns only the newest entry of the ISIN.
- **A first import of the old app into version 3** refuses the second of two such entries, as today for "Zerodha" and "ZERODHA": it stays in `legacy-bonds.db` with an alert.

### A bond without an end date

An empty `maturity_on` means "not known". The merge also has to store the word of a website that the bond has no end date ("perpetual", or the year 9999, issue 523), in the new column `has_no_end_date`, also in `source_snapshot`. The first website in the fixed order that names a date or says "no end date" wins. Date and sign never stand together. A change from one to the other is one history row of `maturity_on`.

### A bond that was never fetched

FEAT-021 stores a bond with only its ISIN when the Fetch failed (AF-02), but `last_fetched_at` cannot be empty.

| Way | Existing data | Going back | Weak point |
|---|---|---|---|
| **A. The column can be empty;** empty = never fetched | all rows are copied unchanged; version 3 rebuilds `bond_instrument`, as version 2 did, with row counts and links checked | as for every version: forward only. The engine keeps a copy of the file from before the upgrade, and an older app refuses the newer file | SQLite needs the table rebuild: all triggers and views are dropped and made again |
| B. A rule on `field_sources`: empty = never fetched, and `last_fetched_at` holds the time of saving | no change | nothing to undo | the time is untrue; a reader that forgets the rule shows "fetched today" for a bond without facts |
| C. A new column "never fetched" beside the time | rows get the value 0; no rebuild | as A | the untrue time stays, and two columns can disagree |

**Recommendation: A, in the same version 3 as question 2**, so there is one database change and not two. The same version adds `is_unrated` and `has_no_end_date`, the table `instrument_rating`, and for FEAT-240 the column `bond_position.own_values` and the view `v_bond_fact`. An empty time cannot be misread. The contract stays as it is: `getBondFacts` needs a time, so it answers 404 for a bond that was never fetched. Bonds of the old app keep their import time and stay recognisable by their source `oldApp`.

### What happens on a failure

| Failure | Stored | The owner sees |
|---|---|---|
| One website fails or is late | everything of the others; its snapshot says `error` or `timeout`; the run is `partial` | the facts, as today |
| No website sends a fact that is stored, or confirms a rating that is stored | the stored value stays; a missing answer never erases a fact | the stored value, with the line "Not all facts are from today." |
| A website says that a rating ended | the row of that agency is removed, with the history row of an end; the ratings of the other agencies stay | the ratings that are left; "Not known" when none is left, as today |
| No website answers | the facts stay; a `failed` run with `fetchFailed` or `rateLimited`; snapshots only when the bond is already stored, because the table needs the bond | the failure message with Try again, as today |
| The bond is not found | a run without error, because the websites answered; no bond and no snapshot | "Not Found", as today |
| A value breaks a limit of the database | it is refused before the choice, as described above; the log says `data_rejected` | the same as is stored: the next website's value, the stored value, "—" or "Not known" |
| The transaction fails (disk full, file busy for 5 s) | nothing of it: all or nothing, so the bonds of the owner stay as they were; a second short transaction tries to write a `failed` run, and the log says it in every case | the "App error" message (500), never "Found" |
| The app is closed during a Fetch | nothing; no run stays `running`, because the row is written only when it is finished | the form, empty of facts |

No step deletes or changes `bond_position`, `watchlist_entry`, `holding`, `monthly_payment` or `goal`.

### What the next features need from it

| Feature | Needs | From this feature |
|---|---|---|
| FEAT-021 Source Note + Save + chips | the stored bond of the ISIN, to link the Bond Position to it in its own transaction | the `bond_instrument` row, the shared transaction helper and a function that creates a bond with only its ISIN and an empty `last_fetched_at` when the Fetch failed (AF-02) |
| FEAT-011 Duplicate-ISIN error banner | the issuer code and the company name, for both ways of DBC-03, and the broker for comparing | the `issuer_company` row; a company that was only looked up blocks nothing, because no Bond Position exists; `bond_position.broker_key` |
| FEAT-022 Company-first merged card | company, rating, agency, coupon, maturity, secured, "Unrated" | the `bond_instrument` row and its rows of `instrument_rating` |

**Shared with the Add Bond form work (#521):** no table and no contract field. The engine part can be built beside it. The line "Not all facts are from today." touches two of its files (`add_bond_form.dart`, `app_en.arb`), so it is built after the last child of #521 has landed. Shared are also the records that every feature updates (`docs/build/feature-order.json`, the traceability matrix, `CHANGELOG.md`): the later branch brings itself up to date before it lands.

### Risks

1. **A false or a hidden "Rating lowered".** DBC-29 reads the newest rating change of the bond. With several agencies, an upgrade by one would end the Danger that another one caused. Repaired by comparing each agency with itself; DBC-29 needs its new words before the build.
2. **Bonds of the old app.** Their facts carry the source `oldApp`. The first Fetch writes the differences as history; a rating that is weaker today than in the old app counts under the same rule as any other.
3. **Two rules disagree today:** DBC-13 and DBC-32 store every Fetch; the contract text and FEAT-009 say that a lookup saves nothing. Decided for DBC-13 and DBC-32 (question 1); the other two get new words (§4).
4. **The table rebuild** touches the table every bond hangs on. It is tested with a file full of data, as version 2 was: equal row counts, no broken link, and a failure in the middle leaves the old file.
5. **The sync sign (FEAT-219, FEAT-220)** reads the last Fetch Run. A Fetch in the form would also turn it green or red; `trigger_code` lets those features tell the two apart.

## 12. Impact and launch

### Breaking-change test

| Condition | This feature |
|---|---|
| Removes or renames a field, endpoint or parameter | no |
| Adds a required input | no |
| Tightens validation | no |
| Changes a field's type or meaning | yes, in words: `lookupIsin` stores facts, and `staleData` gets a second case |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking for the one client. The app ships in the same APK as the engine, and it ignores no field it reads today. The contract gets a new MINOR version with a changelog line.

### Parallel window

Not applicable — no field goes away, and engine and app are always the same version.

### Data migration

| Point | Answer |
|---|---|
| What it does | version 3: rebuilds `bond_instrument`; makes `instrument_rating` and fills it from the old columns; adds columns to `instrument_change` and `source_snapshot`; adds `own_values` to `bond_position` and changes its trigger B7 (FEAT-240); makes the view `v_bond_fact`; adds `bond_position.broker_key` and changes the two triggers of rule B1 and the view `v_bond_position`; the unique key of `instrument_change` becomes two (§11) |
| Reversible | no, forward only (ADR-0005); the copy `bonds.before-v3.db` is the way back |
| How long the copy stays | for good, like `bonds.before-v2.db` and `legacy-bonds.db`; the engine deletes none of them, and uninstalling the app removes them with all its data |
| What the copy means for privacy | it can hold bonds that the owner removes later, although DBC-22 says that no trace is kept. It lies in the private folder of the app, beside `bonds.db`. Android copies nothing of the app to a cloud or a new phone (`allowBackup` is false and `data_extraction_rules.xml` excludes every folder). The Drive backup holds one snapshot of `bonds.db` only (`design/db/operations/backup-and-restore.md`); it is not built yet, so its own feature has to test this. |
| Free space needed | 3 times the size of the file: the copy, the write-ahead log of the rebuild and the growth. The file is at most 12.2 MB after 10 years, so at most 37 MB. The engine checks it before the copy; with less, nothing starts and nothing is changed. The fault screen then shows `Phone storage is full — free some space and try again.` This sentence is new in the app; today the screen has only "The app could not start. Tap Try again." |
| Existing rows | every row and value stays; new marks start with 0; a bond with a rating gets one row in the new table |
| Run on production-size data | 500 bonds and 10,000 payments, and a copy of a 12-month database (`design/db/migration-plan.md`) |
| Backup checked | the copy is opened and its version read, as in `test_database_upgrade.py` |
| Rollback script exercised | a stop in the middle leaves version 2 (TC-23) |
| Lock time | one user and one process; the upgrade runs before the port opens, inside the 10 s of the start |
| Batches | not needed below 100,000 rows |
| Expand and contract | the old rating columns stay and are dropped in a later version |
| One change per file | yes, the files of `db/on-device/v003/` |
| Backfill checked | the number of bonds with a rating equals the number of new rows |
| Monitoring | the start event of the engine log; one failure stops the start and keeps the file |
| Risk tier | High (table rebuild): the pull request says so and holds the results of the rehearsal |

### Downstream impact

| Area | Impact | Decision |
|---|---|---|
| Tests to change | tests of FEAT-009 that count 0 writes after a lookup; the numbers of `test_database_upgrade.py` | do — in the feature branch |
| Criteria to rewrite | the FEAT-009 sentences of §4 | do — with the change request |
| Stored-data volume | about 1 kB for each bond, 3 rating rows, 17 raw rows for one day; 500 bonds stay below 2 MB (estimate) | accept |
| Security | one new repository; no new entry point | accept |
| Privacy | no personal data; which ISINs were looked up stays on the phone | accept |
| Store and legal | none | accept |
| Cost | 0 money per month | accept |
| Support and docs | the README of `features/sync` and the runbook line for a failed upgrade | do — in the feature branch |
| Old app versions | cannot open version 3 | accept — no older version is installed over a newer one |

Every decision: Claude for the Developer, 2026-12-26, PROVISIONAL.

### Additive changes

1. No existing field removed or renamed — yes, confirmed.
2. No existing parameter made required — yes, confirmed.
3. No existing behaviour altered — no: a lookup now stores facts. The Developer said yes on 2026-12-26 (question 1).

### Launch records

| Record | This feature |
|---|---|
| Analytics events | none — the app sends no analytics (ADR-OBS-0001) |
| Success metric | for 10 real bonds on the Developer's phone, 10 of 10 have the same facts in database and form; read at Stop 2 |
| Rollout | no flag; with version 1 |
| Post-launch review date | 7 days after the version 1 release |
| Guardrail metrics | 0 rows of the owner changed by a Fetch; Fetch time inside 30 s |
| Experiment | not applicable — one user |
| Health signals and alerts | `data_rejected`, `source_drift` and `source_blocked` events, and `failed` runs |
| Rollback path | roll forward with a new APK; the copy of version 2 keeps the data |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — installed by hand from GitHub Releases |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store |
| User communication | one release-note line: "The app now keeps what the websites say about a bond and warns when a rating is lowered." |
| Support briefed | the Developer is the only support |
| Localised before launch | English only |
| Sunset plan | not applicable — stays |

## 13. Approval and version history

- **Outline approval:** PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2.
- **Approval of the whole spec:** pending; an audit comes first.
- **Readiness:** not ready — waits for the end of audit E35 and for the change request (schema, contract, DBC-29, DBC-41).
- **Version history:**
  1. 0.5.1 · 2026-12-26 · audit E37 (AGY): renaming beside an old twin, and cleaning a broker name before it is saved. Also from the first reading by the builder: "Not Found" is a 200, `staleData` counts only shown facts, the sentence of the fault screen for full storage, and the table letters.
  2. 0.5.0 · 2026-12-26 · audit E35 (AGY and Kimi): two steps or two unnamed agencies on one day; the row of an end and the comparison after it; 26 grades; keys without a gap for empty values; the day of the purchase; old history rows; the copy of the old version stays; the free space an upgrade needs. Which of two ratings stays, line by line; `staleData` also for a rating that nobody confirmed. Also three names of one broker (FE-D-19). 18 requirements, 13 cross-cutting criteria, 52 test cases.
  3. 0.4.0 · 2026-12-26 · pass 2: 13 requirements, 8 criteria, 11 cross-cutting criteria, 27 edge cases, 36 test cases; questions 1 and 2 answered; own values stand on the entry and not on the bond; the words of the locked board FE-D-18.
  4. 0.3.0 · 2026-12-26 · FEAT-240 approved by the Developer: the merge never touches an own value; "no end date" is stored; the ratings of all agencies get a table (issue 525), so the size is tier L; question 3 is answered: any step down is Danger, each agency compared with itself; all in one database version 3. Questions 1 and 2 are still open.
  5. 0.2.0 · 2026-12-26 · review 1 (t2cx): values are checked before the choice and the form shows what is stored; a bond never fetched is marked in version 3; a weaker rating of another agency is always seen; questions 4 and 5 accepted; questions 1 to 3 wait for the Developer.
  6. 0.1.0 · 2026-12-26 · first plan: header, §1 and §11 with the tables, the failures, the size and five questions. Pass 2 waits for the outline approval.

### Questions for the outline approval

| No. | Question | Answer |
|---|---|---|
| 1 | When are the facts stored: at Fetch, or only when the owner taps Save? | **Answered by the Developer, 2026-12-26: at Fetch**, as DBC-13 and DBC-32 say. Save then needs no website and works after a restart. It needs the yes to change one sentence of the locked contract (`lookupIsin`: "nothing is saved by this call") and the same words in FEAT-009, where a fact nobody sent shows "—" also for a stored bond; no field is added or removed, and the description of `staleData` gets the case "a fact from an earlier Fetch". A bond that was only looked up stays in the database for good, as DBC-32 says. Not recommended: storing through `applyLookup`, which asks all websites a second time. |
| 2 | The database has no place for "Unrated", for the ratings of all agencies, or for "never fetched". One new database version for all three, together with the needs of FEAT-240? | **Answered, 2026-12-26: yes** (t2cx, as a technical point), version 3: the column `is_unrated`, the table `instrument_rating` in place of one differing rating, and `last_fetched_at` can be empty (way A in §11). The same version holds what FEAT-240 needs: `bond_position.own_values` and `has_no_end_date`. Without `is_unrated`, a saved unrated bond reads "Not known" and its red sign is lost. Existing rows keep every value. The schema is locked, so this needs a change request. |
| 3 | When does a lowered rating mean Danger? | **Answered by the Developer, 2026-12-26:** any step down is Danger, in red, in the label itself; the same rating is no issue; a higher one is good; there is no softer level. Planned in §11, "A lowered rating". |
| 4 | Raw answers are kept for one day (DBC-14), but the midnight job (FEAT-231) comes much later. Who clears them until then? | **Accepted in review 1, this feature:** after each stored Fetch it deletes the snapshots of earlier days, in a transaction of its own. FEAT-231 later calls the same function. A failure here is logged and does not fail the Fetch. |
| 5 | A better website is silent today and a lower one gives another value. Which one is stored? | **Accepted in review 1, the value of today:** what the owner sees is what is stored, and a new danger is never held back. A fact that nobody sent today keeps its stored value, and the form shows that value. |
