# FEAT-237 Fetch merge

| | |
|---|---|
| Feature | FEAT-237 Fetch merge |
| Spec version | 0.8.1 |
| Status | In review |
| Template | 1.0.0 |
| User story | As the engine, started by an answered Fetch (trigger `isinEntry`) and later by a Sync (trigger `refreshIcon`), I want to store what the websites said and the winning value of each fact, so that the owner's saved bonds keep their facts, their history and the rating of every agency. |
| Page and design | Engine (no screen) · `locked back-end design design/backend/service-layer-plan.json (SyncService.trigger_sync)` |
| Contract | none — an engine job; no operation of the contract calls it |
| Tables | `data_source` R, `issuer_company` CRUD, `bond_instrument` CRUD, `instrument_rating` CRUD, `bond_position` R, `alert` D, `fetch_run` CU, `source_snapshot` CRD, `instrument_change` CRD — `design/db/schema.sql` |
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
| Content hash | 1f67d363966fa0a945072bc1d1a4ef358d36c66fbbb803e502e2448161b4381b |

## 1. Goal and non-goals

- **Problem:** A Fetch joins the answers of the websites for the screen and then forgets them, so the owner's bond cannot be saved with its facts, a rating leaves no trace, and nothing records which website said what.
- **Goal:** After every Fetch that finds the bond, one database transaction holds the Fetch Run, one Source Snapshot per asked website, the winning value and website of each fact, a history row for each changed fact and every rating sentence of every website; after a failed Fetch the stored facts are unchanged and the failure is recorded.
- **Non-goals:**
  1. Asking the websites and choosing the winner — built in FEAT-009 ISIN lookup + Fetch.
  2. Saving the owner's own entries (broker, amounts, note) and the Watchlist Entry — FEAT-021 Source Note + Save + chips.
  3. The company rule and its message — FEAT-011 Duplicate-ISIN error banner.
  4. The Sync buttons and their routes (`triggerSync`, `refreshWatchlist`, `refreshBondFacts`) — FEAT-047 and FEAT-087 Manual Sync, FEAT-103 Instrument facts + Sync this bond. They call the function built here.
  5. Raising Alerts (`ratingChange`, `fetchFailed`) — FEAT-232 Alert rules, which adds its rows inside the transaction built here.
  6. The midnight job — FEAT-231 Midnight job; it calls the clearing function built here (question 4 in §13).
  7. News of RBI and SEBI, and the next interest date: neither is stored, the tables have no column for them.
  8. Typing own values and storing them at Save — FEAT-242 Edit a fetched value and FEAT-021. This feature only keeps its hands off them.
  9. Any new screen, or showing stored facts when no website answers.
  10. Finding a lowered rating and showing it as Danger — FEAT-240 and issue 525. This feature stores every sentence that they need.

### What exists and what this feature adds

| Part | State today | FEAT-237 |
|---|---|---|
| 17 website engines, waiting times, pauses | built (`features/sync/gateways/`, `Round` in `features/sync/service.py`) | no change |
| Winner per fact, with its website | built for nine facts and the rating (`rules.merge`) | adds bond name, series, exchange and start date, which the engines read and the merge drops |
| Ratings of all agencies, ratings that ended | the engine reads all of them and names them when they differ; issue 525 shows them always and is built by the main terminal | stores every rating sentence of every website and works out which rating shows |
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
- **Stored facts:** the columns of `bond_instrument` that hold values of websites, the company name in `issuer_company`, and the ratings that show (AC-6).
- **Version 3:** the database version that §11 describes; version 2 is the one of today.
- **Grade:** the 26 grades in order AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, BB, BB-, B+, B, B-, CCC+, CCC, CCC-, CC+, CC, CC-, C+, C, C-, D. The endings "(CE)" and "(SO)" do not count when two grades are compared. The word "PP-MLD" names the kind of the bond and is left out of the grade. A text that is none of the 26 grades, such as "A1+", "nAAA" or "AAA-", has no grade; its text is kept. A text with two readings has the lowest one when all are BB+ or lower, else none: "CrisilBB-Stable" is BB-, "CrisilAA-Stable" has none. A blank before the sign is no doubt when nothing else can be meant: "AA +" is AA+, "AA -/Stable" is AA-; "AA - Stable" has none. With two ratings in one text the first counts, or a later, lower one of BB+ or lower. §11 "The reader of a grade" has every step.
- **Unnamed agency:** the agency "Other". All its names are one agency on every website: general words ("Ratings", "India", "Private Limited") do not count, and "BWR" is Brickwork, "IVR" Infomerics. The database keeps the name as it was sent; the answers hold the short one; without a name each website stands for an agency of its own.
- **Rating sentence:** what one website says about one rating: how it names the rating (valid, earlier or ended), agency, name, grade as read, grade as sent, outlook, its own word, watch and day. The same sentence without a break is one row, with the first and the last time.
- **Present rating:** a valid sentence with a grade in the last answer of its website.
- **Bond A, the example:** ISIN INE000X01234, synthetic. At the first Fetch: Example Finance Limited, coupon 9.50 percent, face value 1,00,000 rupees, payout cycle monthly, maturity date 19 Jan 2032, CRISIL AA of 1 Dec 2026, CARE AA of 10 Nov 2026.
- **Low rating:** BB+ or weaker.
- **Shown rating:** the one rating of each agency that AC-6 chooses. The one in the box "Rating" is the headline.
- **Shown facts:** the facts that the form shows: Company Name, Coupon, Face Value, Payout Cycle, Issuer Type, Listing Status, Maturity Date, Interest Credit Day, Secured bond, and the ratings with their agencies. The bond name, the series, the exchange and the start date are stored but not shown.
- **Confirmed rating:** in this Fetch a website named the shown grade for the same agency, not with an earlier day.

### Functional requirements

Each requirement is one behaviour, numbered inside this spec.

| FR | Requirement | Priority | Source | Derived | Rationale | Status | Verification | Criteria |
|---|---|---|---|---|---|---|---|---|
| FEAT-237.FR-001 | When the websites have answered a Fetch that found the bond, the engine shall store the Fetch Run, the Source Snapshots, the merged facts and the ratings in one transaction and only then answer. | Must | DBC-13, DBC-15, DBC-32; NFR-CAP-002 | no | a bond can be saved with its facts and the form never shows more than is stored | Draft | test | AC-1, AC-7 |
| FEAT-237.FR-002 | When the stored value of a fact changes, the engine shall write one Instrument Change row with old value, new value and website. | Must | DBC-28, B11 | no | the owner can see later what changed | Draft | test | AC-2 |
| FEAT-237.FR-003 | If no website sends a fact that is stored or confirms a rating that shows, then the engine shall keep the stored value and, when the form shows it, mark the answer as holding older facts. | Must | DBC-28; the Developer, 2026-12-26 (question 1) | no | a silent website never erases a fact and an old fact never looks new | Draft | test | AC-3 |
| FEAT-237.FR-004 | If a value of a website breaks a limit of the tables, then the engine shall treat it as not sent and use the next website. | Must | SEC-18 | no | one wrong value never blocks the Fetch and never reaches the form | Draft | test | AC-4 |
| FEAT-237.FR-005 | The engine shall store every rating sentence of every website for each bond, with its text, its day and the first and the last time it was said, never change one, and delete it only with its bond (FR-019). | Must | DBC-41; the Developer, 2026-12-26 (issue 525) | no | nothing is hidden, whichever website answers, and a later feature can judge what was said | Draft | test | AC-5 |
| FEAT-237.FR-008 | If no website answers or the bond is not found, then the engine shall record the Fetch Run and leave every stored fact as it is. | Must | DBC-14, AF-02 | no | a failed Fetch costs no data and leaves a trace | Draft | test | AC-7 |
| FEAT-237.FR-009 | If the transaction fails, then the engine shall store nothing of it and answer with the error internalError. | Must | NFR-REL-001 | yes — from NFR-REL-001 | a half-written bond is never possible | Draft | test | AC-7 |
| FEAT-237.FR-010 | When the engine opens a database of version 2, the engine shall bring it to version 3 with every row and value kept. | Must | NFR-FLX-001; the Developer, 2026-12-26 (question 2) | no | the places for Unrated, all ratings and never fetched are missing today | Draft | test | AC-8 |
| FEAT-237.FR-011 | When a website says that a bond has no end date, the engine shall store that word and no date. | Must | DS-09; issue 523 | no | no end date and not known are two different things | Draft | test | AC-1 |
| FEAT-237.FR-012 | After each Fetch and at each start the engine shall delete the Source Snapshots of earlier days. | Should | DBC-14 | no | raw answers live one day although the midnight job comes later | Draft | test | XC-6 and AC-1 |
| FEAT-237.FR-013 | The merge shall never write an own value of the owner. | Must | DS-10; FEAT-242; the Developer, 2026-12-26 | no | only the owner changes what the owner typed | Draft | test | XC-3 and AC-2 |
| FEAT-237.FR-015 | The engine shall work out the shown rating of each agency and the headline from the stored sentences, leave out what an end covers, and never let one more, worse rating improve the headline. | Must | FE-D-18; FEAT-009 XC-31 (7), XC-42; the Developer and t2cx, 2026-12-26 | no | a danger is never hidden and a rating that ended does not come back | Draft | test | AC-6 |
| FEAT-237.FR-016 | If the phone has less free space than 3 times the size of the file with its write-ahead log, then the engine shall not start the upgrade and shall leave the file as it is. | Must | NFR-REL-001; audit E35, AGY MINOR 5 | no | a full disk never stops an upgrade in the middle | Draft | test | AC-8 |
| FEAT-237.FR-018 | The engine shall treat the broker names "Zerodha", "Kite" and "Zerodha-Kite" as one broker and keep each name as the owner saved it. | Must | DBC-01, FE-D-19; the Developer, 2026-12-26 | no | one bond at one broker is never on the Watchlist twice under two names | Draft | test | XC-13 and AC-8 |
| FEAT-237.FR-019 | When a Fetch ends or the engine starts, the engine shall delete each bond that nobody holds or watches and whose last Fetch is more than 24 hours ago, with its ratings, history, raw answers and alerts, and its company with its last bond; the database shall refuse to delete a bond that is on the Watchlist or in the Portfolio. | Must | DBC-32, DBC-15, DBC-43; the Developer, 2026-12-26 (core rule "Only What the Owner Keeps") | no | the app keeps only what the owner keeps, and never loses that | Draft | test | XC-14 and AC-5 |
| FEAT-237.FR-020 | When the engine starts 30 full days or more after an update of the database and the present database is healthy, the engine shall delete the safety copy of that update and nothing else. | Must | DBC-49; the Developer, 2026-12-26 | no | the way back is open for 30 days, and a bond that the owner removed does not stay in an old copy | Draft | test | XC-15 and AC-8 |

### Acceptance criteria

1. **FEAT-237.AC-1 First Fetch** (FR-001, FR-011, FR-012) — Given bond A is not in the database, when a Fetch by 17 websites finds it and 15 of them answer with facts, 1 does not know the bond and 1 comes too late, then (1) exactly one Bond Instrument holds the facts of the example with the website of each fact, (2) one Fetch Run with the trigger `isinEntry` is finished with the outcome `partial`, (3) 17 Source Snapshots exist, 15 `ok`, 1 `notFound` and 1 `timeout`, all with the same columns, (4) no Instrument Change row exists for a fact, and (5) a second bond that a website calls perpetual holds the mark for no end date and an empty maturity date. Data: C E-bond_instrument.isin, C E-bond_instrument.coupon_percent, C E-bond_instrument.field_sources, C E-fetch_run.run_outcome, C E-source_snapshot.fetch_outcome, C bond_instrument.has_no_end_date (new); DBC-13, DBC-32.
2. **FEAT-237.AC-2 Second Fetch** (FR-002, FR-013) — Given bond A is stored, when a Fetch brings the coupon 9.60 percent from NSDL and every other fact as before, then (1) the stored coupon is 9.60 percent with the website NSDL, (2) exactly one Instrument Change row holds 9.50, 9.60 and NSDL, and (3) a third Fetch with the same answers adds no Instrument Change row. Data: U E-bond_instrument.coupon_percent, C E-instrument_change.old_value, C E-instrument_change.new_value; B10, B11.
3. **FEAT-237.AC-3 Silent website** (FR-003) — Given bond A is stored with its maturity date and the ratings CRISIL AA and CARE AA, when a Fetch finds the bond and no website sends a maturity date, or no website confirms the rating of CARE, then (1) the stored maturity date stays 19 Jan 2032 and CARE AA goes on showing, (2) the answer holds them and `staleData` true, also when only one of the ratings is not confirmed, (3) the answer names the older facts in `olderFacts` in the order of the form, the rating once, also with the ratings of two or more agencies, and the form shows them in one line, "Bond website down. This is old data: Rating, Maturity Date.", with the labels of the boxes, and (4) `staleData` is false and the list empty only when every stored fact that the form shows was sent and every shown rating was confirmed; a missing series, bond name, exchange or start date does not count, nor a value whose box is empty ("no end date" until FEAT-240, a listing status "unknown"). Data: R E-bond_instrument.maturity_on, R instrument_rating.grade (new); DBC-28.
4. **FEAT-237.AC-4 Value outside the limits** (FR-004) — Given Bond Central sends a coupon of 950 percent and India Bonds sends 9.50 percent, when the Fetch ends, then (1) the stored coupon and the coupon in the answer are both 9.50 percent, (2) the log holds one `data_rejected` event with the website, the fact and the rule and without the value, and (3) a coupon that no website sends inside the limits shows as "—" for a bond that has none stored. Data: C E-bond_instrument.coupon_percent; SEC-18, R-PERCENT.
5. **FEAT-237.AC-5 Ratings of all agencies** (FR-005, FR-019) — Given bond A is stored with CRISIL AA and CARE AA, when a Fetch brings ICRA AA+ of 5 Dec 2026, CARE A+ of 12 Dec 2026, a CRISIL rating of 2024 and no other rating, then (1) five rows exist and none of the first two is changed or gone, (2) CRISIL AA of 1 Dec 2026, CARE A+ and ICRA AA+ show, (3) the same Fetch once more adds no row and only moves the last time of the three new ones, (4) a sentence that a website stops saying and says again later is a new row, (5) after a website says that the rating of ICRA is withdrawn, one more row holds the end and ICRA shows no longer, (6) a rating without a readable grade, an earlier rating, the raw name of an agency, the watch and the own word of the website are stored as sent, with at most 100 characters each, and (7) the database refuses to change more of a row than its last time, and to delete it while the bond is on the Watchlist or in the Portfolio. Data: C instrument_rating.sent_grade (new), U instrument_rating.last_seen_at (new); DBC-41, B11.
6. **FEAT-237.AC-6 Which rating shows** (FR-015) — Given the stored sentences of a bond, when the form is answered, then (1) each agency shows one present rating: of those of the last two years if there is one, the newest day first, a rating with a day before one without, on one day the weakest grade, with equal grades the one with "(CE)" or "(SO)", (2) a rating that an end covers does not show: an end of the same day or later from any website; without one of the two days, an end that began after the rating was last said, or one of the same website, (3) a low rating without a day is not beaten by a better one with a day of another website, and of two or more unnamed ratings in one answer the weakest low one shows, whether it has a day or not, (4) a later rating of the same website ends a low one, (5) the headline is the lowest of the shown ratings of the last two years, with equal grades the newest, whichever website answered; a rating without a day counts as new; only when no agency has one of the last two years, the lowest of the older ones, (6) one more present rating that is worse than the headline never gives a better headline, for every grade, (7) the rating of the old app shows only while no website speaks of its agency, (8) a day that has not come yet and the day of GoldenPi do not count, and (9) the bond shows as unrated only when a website says so, no rating shows and no website says in its last answer that a rating ended. Data: R instrument_rating.grade (new), R instrument_rating.rated_on (new), R instrument_rating.statement_kind (new); DBC-41.
7. **FEAT-237.AC-7 Failed Fetch** (FR-001, FR-008, FR-009) — Given bond A is stored, when a Fetch ends without an answer of any website, with "not found", or with a full disk, then (1) every stored fact, rating and own entry is unchanged, value for value, (2) the run is recorded as `failed` with `fetchFailed`, as `succeeded` with 0 websites that had the bond (`partial` when another website failed), or, for the full disk, only in the log, and (3) the owner sees the message of FEAT-009 for that case and never "Found". Data: C E-fetch_run.run_outcome, C E-fetch_run.error_code; NFR-REL-001.
8. **FEAT-237.AC-8 Upgrade of the database** (FR-010, FR-016, FR-018, FR-020) — Given a database of version 2 with 40 bonds of which 10 come from the old app, 5 bought bonds, 30 payments and one row in every other table, when the engine starts, then (1) the version is 3, (2) every table has its earlier number of rows and every value of an earlier column is unchanged, (3) each bond with a rating has one valid row in `instrument_rating` without a website and a day, with its text as stored; the column of the grade is filled only when the text is exactly one of the 26 grades, with or without one (CE) or (SO), and every other text is read when the engine loads it, by the same reader as the texts of the websites, (4) no link is broken, (5) a copy of the file of version 2 lies beside it, (6) for 30 days no later start and no Remove deletes or changes that copy or an older one (after that XC-15), and none ever `legacy-bonds.db`; only a second upgrade replaces the copy of the same name, by a new and checked one, and (7) with free space below 3 times the size of the file with its write-ahead log nothing is changed and the fault screen shows `Phone storage is full — free some space and try again.` (words of `design/db/operations/runbooks.json`). Data: R E-bond_instrument.credit_rating, C instrument_rating.grade (new), U E-bond_instrument.last_fetched_at; NFR-FLX-001, ADR-0005.

### Cross-cutting criteria (security, accessibility, privacy, audit, performance)

| ID | Covers | Criterion |
|---|---|---|
| FEAT-237.XC-1 | SEC-01 | Given the project source tree, when the import-boundary check runs, then (1) only `features/sync/repository.py` holds the read and write statements of this feature, and (2) no Flutter file opens the database. |
| FEAT-237.XC-2 | SEC-09 | Given a website whose answer holds an address, a page text and an ISIN in its error, when the Fetch stores the failure, then (1) `error_detail` and `error_message` hold only the kind of failure and the website code, and (2) the answer to the app holds only the error code and the message of FEAT-009. |
| FEAT-237.XC-3 | SEC-16 | Given a watched bond with own values for all 11 facts and a bought bond with payments, when a Fetch brings other values for every fact, then (1) the own values are the same byte for byte, (2) the rows of `bond_position`, `watchlist_entry`, `holding`, `monthly_payment` and `goal` are unchanged, and (3) the ISIN and the company link of the bond are unchanged. |
| FEAT-237.XC-4 | SEC-18 | Given answers with a grade that does not exist, a face value below 0, a credit day of 32, a start date after the maturity date and a company name of 400 characters, when the Fetch ends, then (1) the grade is stored as text only and not shown, and the next three are not stored and not shown, (2) the name is stored and shown with its first 120 characters, and (3) every other fact of the same websites is stored. |
| FEAT-237.XC-5 | company rule (DBC-03, B1) | Given two companies with an active bond each, when a Fetch names the first with the name of the second, then (1) the name is not stored, (2) every other fact is stored, and (3) the form shows the stored name. |
| FEAT-237.XC-6 | privacy and retention (DBC-14) | Given Source Snapshots of yesterday and of today, when a Fetch is stored, then (1) no Source Snapshot of a day before today is left, counted in Indian time, (2) every Fetch Run stays, and (3) a failure of this step is in the log and the Fetch still answers "Found". |
| FEAT-237.XC-7 | audit (NFR-OBS-003) | Given any stored Fetch, when it ends, then (1) the log holds one event with the outcome, the number of websites and the number of history rows, and (2) no ISIN, company name, grade or amount stands in a log line. |
| FEAT-237.XC-8 | performance (DS-12; writes on loopback, `design/backend/inputs/inputs.json`) | Given 500 bonds in the database on the reference phone, when 20 Fetches are stored, then (1) the time from the last answer to the end of the transaction is at most 300 ms at p95, and (2) the whole Fetch stays inside the 30 s of FEAT-009. |
| FEAT-237.XC-9 | reliability (NFR-REL-001) | Given a Fetch is storing, when the process is killed at a random moment, 20 times, then (1) after each next start the bond is either wholly as before or wholly as after the Fetch, and (2) no Fetch Run has the outcome `running`. |
| FEAT-237.XC-10 | concurrency (NFR-CAP-002) | Given two Fetches of the same ISIN end at the same moment, when both store, then (1) one Bond Instrument exists, (2) two Fetch Runs exist with different start times, and (3) a changed fact has one history row. |
| FEAT-237.XC-11 | accessibility (NFR-UX-003) of the one new line — (1) retired 2026-12-28 by the Developer: the owner is the only user and does not use it (TalkBack) | Given the form shows the line of the older facts with one, two, five or all ten names, when TalkBack reads the form at 200 percent letter size, then (1) the line is read once after the state "Found", and (2) it wraps and nothing is cut at 320 dp. |
| FEAT-237.XC-13 | one broker, three names (DBC-01, B1) | Given a file of version 2 whose bonds of the old app are watched at "Zerodha", at "Kite" and at both, when it is upgraded and used, then (1) every saved name, time and row version is unchanged, also of two entries that are now the same broker, (2) a new entry of the same ISIN at any writing of the three names is refused, with capitals, spaces or without the hyphen, (3) an entry at another broker, also "Kite Bonds", is taken, (4) the one entry at "Kite" can get the name "Zerodha-Kite" while it is watched, but not while an entry at "Zerodha" of the same ISIN exists, (5) a Move keeps the bought entry with its saved name and drops the others, and (6) the ledger shows each name as saved and counts the three as one broker. |
| FEAT-237.XC-14 | Only What the Owner Keeps (DBC-32, DBC-15, DBC-43; FR-019) | Given the bond INE000X01234 that was only looked up, with ratings, history, raw answers and an alert, a bond on the Watchlist at two brokers and a bond in the Portfolio, when a Fetch ends or the engine starts, then (1) at exactly 24 hours after its last Fetch the looked-up bond is still there and 1 millisecond later nothing of it is left, also not its company when no other bond names it, and its ISIN is not in the bytes of the file, (2) a failed Fetch is no last Fetch and does not renew the 24 hours, (3) the bond of the Fetch that just ended stays, also when that Fetch failed, (4) the bonds on the Watchlist and in the Portfolio are the same after 10 years, (5) the bond at two brokers stays when the first entry goes, and goes with the last one, (6) a direct delete of a bond in use, its company, ratings or history is refused by the database, (7) a fault leaves that bond whole, the next one goes, and neither the Fetch nor the start fails, while a fault inside Remove undoes the whole Remove, and (8) the alert "Please complete this bond" goes with its bond and the alert "Not brought over from the old app" stays. |
| FEAT-237.XC-15 | the safety copy lives 30 days (DBC-49; FR-020) | Given `bonds.before-v3.db` of an update of 26 Dec 2026, when the engine starts, then (1) 1 millisecond before 30 full days the copy is the same byte for byte, and at 30 days it is gone, with its files `-wal`, `-shm`, `-journal` and `.since`, (2) each copy has its own 30 days, and a second update begins them again, (3) without a readable time the 30 days begin at this start, and when the clock went back the copy stays, (4) with a damaged or not healthy database, or a locked file, the copy stays, the start goes on where it can, and the next start tries again, and (5) `legacy-bonds.db` and every file with another name are the same byte for byte. |

### Criteria that do not apply

- **Copy and localisation:** English only. New on the form is one line: "Bond website down. This is old data: {names}.", for example "Bond website down. This is old data: Rating, Maturity Date." The Developer chose the words (FE-D-23) and knows that the line also shows when a website works but does not send the value; they stand in one place (`app_en.arb`). The lines for a lowered or raised rating belong to FEAT-240 and issue 525 and stand on the locked board `watchlist_final_add_form.html`.
- **Defaults:** a new bond starts with `is_unrated` 0 and `has_no_end_date` 0.
- **Lists:** none — the feature shows no list.
- **Notifications:** none here; FEAT-232 raises the Alerts from the rows of this feature.
- **Destructive actions:** none for the owner; the engine deletes only raw answers of earlier days, a bond that nobody holds or watches (XC-14) and a safety copy after 30 days (XC-15).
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
| 7 | Malformed data | A date "31-02-2027", a grade "AAAA", a face value "abc". | The date and the face value count as not sent; the next website decides. The grade is kept as text and does not show. | Blocker |
| 8 | Timing and interruption | Android stops the app after the answers and before the end of the transaction. | Nothing is stored; the next Fetch starts anew (XC-9). | Blocker |
| 9 | Special characters | A company name with "&", an apostrophe and a Hindi word. | Stored and shown the same; "Ltd" against "Limited" is no change. | Blocker |
| 10 | Three kinds of empty | A website sends null, an empty text and "N.A." for the rating. | All three count as not sent; only the clear word for unrated sets `is_unrated`. | Blocker |
| 11 | Time | Fetches at 23:59:59 and 00:00:01 Indian time; two Fetches in the same millisecond. | The snapshots of the first are deleted by the second; the second run of one millisecond gets the next one, because `started_at` is unique. | Blocker |
| 12 | Must-not rules | — | The engine must not store before the websites have ended, must not hold a transaction open while it waits for a website, must not erase a fact because of silence, must not write own values, must not change a rating sentence, must not delete anything of a bond on the Watchlist or in the Portfolio, must not delete a file but the safety copies of its own updates, must not show a better headline because of a worse rating. Each one has a case in §8. | Blocker |
| 13 | Blockers versus accepted risks | Two websites disagree about one agency and give no day; the better grade is a true raise. | The weaker grade shows until the other website says the new one too. | Accepted risk — owner: the Developer; the careful side |
| 14 | State check | Each of: bond not stored, stored without facts, stored from the old app, stored by a Fetch, watched, bought. | The same merge for all; a stored bond without facts gets them without history rows. | Blocker |
| 15 | Network loss mid-action | The line is cut after 6 websites have answered. | The 6 answers are stored as `partial`. | Blocker |
| 16 | Scale limits | 500 bonds, 10,000 history rows and 90,000 rating rows; a bond with 10 earlier ratings of one agency. | XC-8 holds; ten rows in `instrument_rating`, none of them shows. | Blocker |
| 17 | Role change mid-session | — | One owner, one role. | Not applicable — one role |
| 18 | Partial success | The rating of one agency breaks a limit and the other facts are fine. | The other facts and ratings are stored; the refused rating is in the log. | Blocker |
| 19 | Combined conditions | A bond from the old app has AA of CARE without a day; the first Fetch brings CARE AA- with a day and a new coupon. | One history row for the coupon and one new rating row, in one transaction; CARE AA- shows. | Blocker |
| 20 | Error copy | — | The messages of FEAT-009 stay; the only new text is "Bond website down. This is old data: {names}." | Blocker |
| 21 | Offline and sync conflict | The phone is offline and the bond is stored. | "Offline", as today; the stored facts stay; the run is `failed`. The form does not show stored facts (non-goal 9). | Blocker |
| 22 | App lifecycle | The app goes to the background during a Fetch and comes back. | The Fetch ends and stores; the form shows the answer, as in FEAT-009. | Blocker |
| 23 | Rate limit reached | The register NSDL asks to wait and no website knows the bond. | A `failed` run with `rateLimited`; the waiting time shows as today. | Blocker |
| 24 | Edit conflict | The owner changes an own value while a Fetch of the same bond stores. | Both stay: they are different columns of different tables; the row versions rise once each. | Blocker |
| 25 | Other user's data | — | One owner on one phone. | Not applicable — one owner |
| 26 | Deep link into the feature | — | An engine job has no link. | Not applicable — no screen |
| 27 | Old app version | An app with database version 2 opens a file of version 3. | It refuses the file and shows the fault screen; nothing is changed. Android does not install an older version over a newer one. | Accepted risk — owner: the Developer; the copy of version 2 lies beside the file for 30 days |

## 4. Business rules and dependencies

### Business rules

The rules live once in `design/db/coverage/business-rules.json` and `docs/planning/db_claude_core_rules_psrs_20261209.json`; the owner of all is the Developer.

| Rule | Statement | Where this feature meets it |
|---|---|---|
| DBC-13 | Each Fetch stores the raw answer of each website with the same columns. | AC-1 |
| DBC-14 | Raw answers live one day; the Fetch Run stays. | XC-6 |
| DBC-15, DBC-32 (core) | Only What the Owner Keeps: Portfolio for good, Watchlist until the last entry goes, only looked up 24 hours; the data websites for good. | XC-14 |
| DBC-43 | What is deleted is overwritten, and the write-ahead log is emptied. | XC-14 (1) |
| DBC-49 | The safety copy of an update lives 30 days. | XC-15 |
| DBC-28 (B10) | The websites' facts are written only by the fetch merge. | AC-2, XC-3 |
| DBC-41 | A rating that differs stays known after the raw answers are gone. | AC-5: every rating sentence stays; new words below |
| DBC-29 | Danger, reason Rating lowered. | FEAT-240 and issue 525; this feature stores what they need |
| DBC-03 (B1) | A company is known by its issuer code or its name. | XC-5 |
| DBC-12 | A Fetch runs only when the owner asks for it. | no job starts this merge |
| DBC-01 (B1) | The same ISIN stands once per broker on the Watchlist. | XC-13: three names of one broker |
| B11, B12 | History, rating sentences and raw answers are never edited. | AC-2, AC-5; deleting is allowed for raw answers by day, and for a bond that nobody holds or watches |

**Words that change with this feature**, in one change request with FEAT-240:

| Place | Today | New |
|---|---|---|
| DBC-41 and rule X-MERGE | "the disagreeing rating SHALL be stored with the bond" | "every rating sentence of every website SHALL be stored with the bond" |
| DBC-29 (3), its acceptance row 2, `dangerReason` in four contract files, `definitions.py` | "the newest rating change since the purchase is a downgrade" | "for at least one agency, its newest rating change since the purchase is a downgrade; it ends with a later upgrade by the same agency" (built with FEAT-240) |
| `lookupIsin` in the contract | "nothing is saved by this call" | "the facts of the websites are stored; no Watchlist Entry is made" |
| FEAT-009: the sentence that a lookup saves nothing, edge case 8, and XC-3 where it says it | the lookup saves nothing | "the lookup stores the websites' facts and no Watchlist Entry" |
| `staleData` in `contracts/schemas/lookup.json` | "True when offline with last-known facts retained" | add: "or when a fact of this answer comes from an earlier Fetch, or a rating that no website confirmed in this one" |
| `olderFacts` in `contracts/schemas/lookup.json` | does not exist | new, optional: the names of the facts that make `staleData` true, in the order of the form; empty or left out when `staleData` is false |
| `agencyRatings` in `contracts/schemas/lookup.json` | at most 6 entries with agency and rating | at most 20, the shown one first; new, optional: `agencyName`, the name of an agency without a code |
| migration plan M1 (`design/db/migration-plan.json`) and `design/db/governance/retention-and-erasure.json` | a copy `bonds.before-vN.db` exists before the upgrade; nothing says how long it stays | "the copy lives 30 days and goes at the next start of a healthy database (DBC-49); it can hold bonds that were removed later; an upgrade needs free space of 3 times the file with its write-ahead log" |
| DBC-15 and DBC-32 (CR-041) | "permanent", also when a bond was only looked up | "Only What the Owner Keeps" |
| B1 in `business-rules.json`, `L4_integrity_rules.json`, `P2_constraints_triggers.json` | "the same ISIN once per broker"; names are compared without capitals and outer spaces | add: ""Zerodha", "Kite" and "Zerodha-Kite" are one broker (`broker_key`)" |
| `rating` in the design (`bond_instrument.credit_rating`, `rating_agency`, `dissenting_rating`) | columns that are read | "no longer read since version 3; the ratings stand in `instrument_rating`" |

### Dependencies

| Operation | Features that use it |
|---|---|
| none | — |

| Table (this feature's CRUD) | Other operations that read or write it |
|---|---|
| `data_source` R | `createBond`, `lookupIsin`, `searchEntities` |
| `issuer_company` CRUD | `applyLookup`, `createBond`, `deleteWatchBond`, `getBondDetail`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getWatchDetail`, `lookupIsin`, `searchEntities` |
| `bond_instrument` CRUD | `applyLookup`, `createBond`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBonds`, `getCashflowMatrix`, `getDashboard`, `getPayments`, `getSyncState`, `getWatchDetail`, `getWatchMonths`, `lookupIsin`, `markChangesSeen`, `moveBond`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `setWatchSort`, `triggerSync`, `updateBond` |
| `instrument_rating` CRUD | `createBond`, `deleteWatchBond`, `getWatchDetail`, `lookupIsin`, `searchEntities` |
| `bond_position` R | `createBond`, `deleteWatchBond`, `getBondFacts`, `getBondHistory`, `getBonds`, `getDashboard`, `getGoalDetail`, `getGoals`, `getWatchDetail`, `getWatchMonths`, `lookupIsin`, `moveBond`, `searchEntities`, `setWatchSort`, `updateBond` |
| `alert` D | `clearAlerts`, `dismissAlert`, `getAbout`, `getAlert`, `getAlerts`, `getBond`, `getBonds`, `getDashboard`, `getGoals`, `getPrefs`, `markAllAlertsRead`, `triggerSync`, `updatePrefs` |
| `fetch_run` CU | `createBond`, `getAbout`, `getAlerts`, `getBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `getGoals`, `getSyncState`, `lookupIsin`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `source_snapshot` CRD | `createBond`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getDashboard`, `getSyncState`, `getWatchDetail`, `lookupIsin`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync` |
| `instrument_change` CRD | `createBond`, `deleteWatchBond`, `getBondDetail`, `getBondFacts`, `getBondHistory`, `getSyncState`, `getWatchDetail`, `lookupIsin`, `markChangesSeen`, `refreshBondFacts`, `refreshWatchlist`, `searchEntities`, `setListingStatus`, `triggerSync`, `updateBond` |

| depends on → | FEAT-009 | FEAT-020 | FEAT-237 | FEAT-240 | FEAT-242 | FEAT-243 | FEAT-246 | FEAT-247 | FEAT-249 |
|---|---|---|---|---|---|---|---|---|---|
| FEAT-009 | — |  |  |  |  |  |  |  |  |
| FEAT-020 |  | — |  |  |  |  |  |  |  |
| FEAT-237 |  |  | — |  |  |  |  |  |  |
| FEAT-240 | ● |  | ● | — |  |  |  |  |  |
| FEAT-242 | ● | ● | ● | ● | — |  |  |  |  |
| FEAT-243 |  |  |  | ● | ● | — |  |  |  |
| FEAT-246 |  |  |  |  | ● |  | — |  |  |
| FEAT-247 |  |  |  |  | ● |  |  | — |  |
| FEAT-249 | ● |  |  | ● |  |  |  |  | — |

What crosses each link, and whether this feature's change crosses it:

- **`lookupIsin` (FEAT-009, FEAT-010, FEAT-012, FEAT-022, FEAT-199):** the answer keeps its fields and gains `olderFacts` and `agencyName`. Its facts and ratings can now be older than today, which `staleData` says. Crossed.
- **`createBond` (FEAT-021):** finds the bond already stored and links to it. Crossed, planned in §11.
- **Every reader of a rating:** reads the shown rating from one engine function instead of `credit_rating`. No such reader is built yet except the lookup. Crossed on paper only.
- **`refreshBondFacts`, `refreshWatchlist`, `triggerSync`:** not built; they call the same function later.
- **FEAT-240 and issue 525:** they read the sentences, find a lowered rating and show it; this feature shows only which rating counts today.

## 5. Paths

### Happy path

The owner fetches an ISIN, the engine stores what the websites said, and the form shows exactly that.

- **Starting state:** the app is open and online, the database has version 3, bond A is not stored.
- **Steps:**
  1. The app calls `lookupIsin`; the engine asks the websites with no transaction open.
  2. The engine checks every value against the limits.
  3. The engine chooses the winner of each fact and collects every rating sentence.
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
| A3 Fact missing today | a stored fact that the form shows was not sent, or a shown rating was not confirmed | as above; the stored value stays | `staleData` true, the fact in `olderFacts`, and the line on the form |
| A4 Bond not found | the websites answered and none knows it | 1, then the run is written | "Not Found"; no bond is stored |
| A5 Bond saved before without a Fetch | the bond exists with an empty time of the last Fetch | as above | facts filled, no history rows |

### Error path for every step

| Step | Failure | What decides it | What the owner sees | What the owner can do |
|---|---|---|---|---|
| 1 | no website answers in time | 30 s or no line | "Offline" or "No answer", the words of FEAT-009 | Try again |
| 2 | a value breaks a limit | the check | the next website's value, the stored value, "—" or "Not known" | nothing is needed |
| 3 | no fact is left | every value was refused | "Found" with empty boxes | fill them with own values (FEAT-242) |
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
| Partial | the facts with the line "Bond website down. This is old data: {names}." |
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
| Reversal | None: a stored Fetch is not taken back. A wrong fact is repaired by the next Fetch or by an own value (FEAT-242). |
| Cross-device continuation | Not supported: one phone. The stored facts are part of the backup. |
| End states | Stored (`succeeded` or `partial`, "Found") · Not found (`succeeded`, or `partial` when another website failed, with 0 websites that had the bond, "Not Found") · Failed (`failed`, "Offline", "No answer" or the waiting time) · Not stored (only the log, or a `failed` run, "App error"). |

## 7. Roles and data

### Roles

- **Permission-based view:** one role, the owner; the engine acts after the owner's Fetch.
- **New versus returning owner:** a new owner starts with no bond; an owner of the old app has bonds with the source `oldApp`, which the first Fetch updates with history rows.

### Data collected and where it lives

| Input | Field | Rules | Where it lives |
|---|---|---|---|
| answers of the websites | facts and ratings | the limits of the tables, checked before the choice | `bond_instrument`, `issuer_company`, `instrument_rating` as long as the owner keeps the bond; `source_snapshot` for one day |
| the course of the Fetch | start, end, outcome, counts, error code | the word lists of the table | `fetch_run`, for good |
| rating sentences | agency, name, kind, grade, texts, day, first and last time | the limits of the table; never changed but for the last time | `instrument_rating`, with its bond |
| changes | old value, new value, website | written once | `instrument_change`, with its bond |

### Data per criterion

| Criterion | Data (element, action, rule) |
|---|---|
| AC-1 | C E-bond_instrument.isin, C E-bond_instrument.coupon_percent, C E-bond_instrument.field_sources, C E-fetch_run.run_outcome, C E-source_snapshot.fetch_outcome, C bond_instrument.has_no_end_date (new); DBC-13, DBC-32. |
| AC-2 | U E-bond_instrument.coupon_percent, C E-instrument_change.old_value, C E-instrument_change.new_value; B10, B11. |
| AC-3 | R E-bond_instrument.maturity_on, R instrument_rating.grade (new); DBC-28. |
| AC-4 | C E-bond_instrument.coupon_percent; SEC-18, R-PERCENT. |
| AC-5 | C instrument_rating.sent_grade (new), U instrument_rating.last_seen_at (new); DBC-41, B11. |
| AC-6 | R instrument_rating.grade (new), R instrument_rating.rated_on (new), R instrument_rating.statement_kind (new); DBC-41. |
| AC-7 | C E-fetch_run.run_outcome, C E-fetch_run.error_code; NFR-REL-001. |
| AC-8 | R E-bond_instrument.credit_rating, C instrument_rating.grade (new), U E-bond_instrument.last_fetched_at; NFR-FLX-001, ADR-0005. |

### New data elements

All of version 3; the owner is the Developer, the class is public (facts of the market), except where said. The rows for `design/db/coverage/data-requirements-inventory.json` come with the change request.

| Element | Meaning | Type and limits | Required |
|---|---|---|---|
| `bond_instrument.is_unrated` | a website says that the bond has no rating, and no rating shows | 0 or 1 | yes, 0 |
| `bond_instrument.has_no_end_date` | a website says that the bond never ends | 0 or 1; never 1 beside a maturity date | yes, 0 |
| `bond_instrument.last_fetched_at` | changed: can be empty = never fetched | milliseconds above 0 | no |
| `instrument_rating.id` | the row | 26 characters | yes |
| `instrument_rating.bond_instrument_id` | the bond | link | yes |
| `instrument_rating.rating_agency` | the agency | the six words of today | yes |
| `instrument_rating.data_source_id` | the website that said it; empty = from the old app | link | no |
| `instrument_rating.agency_name` | the raw name of an agency without a code | 1 to 100 characters, small letters; only beside "other" | no |
| `instrument_rating.statement_kind` | how the website names the rating | valid, earlier, ended | yes |
| `instrument_rating.grade` | the grade as read, such as "AA(CE)"; empty = none of the 26 grades, or a text of the old app that is read at each load | 1 to 10 characters | no |
| `instrument_rating.sent_grade` | the grade as sent | 1 to 100 characters; can be empty only for an end | no |
| `instrument_rating.outlook`, `.rating_action`, `.rating_watch` | outlook, own word and watch as sent | 1 to 100 characters each | no |
| `instrument_rating.rated_on` | the day of the rating or of the end, as sent | date | no |
| `instrument_rating.first_seen_at` | when the website began to say it | milliseconds above 0 | yes |
| `instrument_rating.last_seen_at` | when the website said it last without a break | milliseconds, not before `first_seen_at` | yes |
| `source_snapshot.all_ratings` | the ratings as this website sent them | JSON list, one day | no |
| `source_snapshot.has_no_end_date` | as above, for one website | 0, 1 or empty | no |
| `bond_position.broker_key` | the broker for comparing, worked out from `broker_name` by the database; class internal, as the name | text; never written by the engine | — |

One row for each sentence of one website in one unbroken run; the unique key stands in §11, "The ratings of all agencies".

### History and deletion

Facts, ratings and history stay as long as the owner keeps the bond: in the Portfolio for good, on the Watchlist until its last entry is removed, only looked up 24 hours (DBC-32, §11). The Fetch Runs stay; they name no bond. Raw answers are deleted after one day. A rating sentence is never changed; an end is a row of its own. The rating has no row in `instrument_change`: its sentences are its history. The copy `bonds.before-v3.db` lives 30 days and can hold bonds that the owner removes in that time (§12). Remove of the last Watchlist Entry (FEAT-036) calls the function of this feature in its own transaction.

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
| FEAT-237.TC-9 | AC-3 | positive | the engine answers with `staleData` true and one name; then with an empty list, without the list, and with a name the app does not know | 1. Tap Fetch. | the line stands once, grey, under "Found" and the risk signs; in the other three cases it is absent | widget | feature, regression · automated | critical |
| FEAT-237.TC-10 | AC-4 | positive | Bond Central sends 950 percent, India Bonds 9.50 | 1. Look the ISIN up. | 9.50 stored and answered; one `data_rejected` event without the number 950 | integration | feature, regression · automated | critical |
| FEAT-237.TC-11 | AC-4 | negative | the only coupon is 950 percent; the bond is unknown | 1. Look the ISIN up. | the coupon is empty in database and answer | integration | feature · automated | critical |
| FEAT-237.TC-12 | AC-4 | boundary | coupon 0, 100 and 100.0001; credit day 1, 31, 32; start date on and after the maturity date | 1. Check each value. | only the last of each list is refused | unit | feature · automated | critical |
| FEAT-237.TC-13 | AC-5 | positive | CRISIL AA and CARE AA stored; ICRA AA+, CARE A+ and an old CRISIL rating come; also a rating of the old app | 1. Look the ISIN up. | five rows, three ratings show; a website takes the place of the old app | integration | feature, regression · automated | critical |
| FEAT-237.TC-14 | AC-5 | negative | a website says that the rating of ICRA is withdrawn; another website still names the older one | 1. Look the ISIN up. 2. Look it up again without the end. | ICRA shows no longer and does not come back; no row is gone | integration | feature, regression · automated | critical |
| FEAT-237.TC-15 | AC-5 | boundary | two grades of one agency on one day; two agencies without a name from two websites; ten earlier ratings | 1. Look the ISIN up. | the weaker grade shows; two ratings "Other"; no earlier one shows | integration | feature, regression · automated | critical |
| FEAT-237.TC-19 | AC-7 | positive | bond A stored; no website answers | 1. Look the ISIN up. | every table but `fetch_run` unchanged; one run `failed`, `fetchFailed`; the answer 502 | integration | feature, regression · automated | critical |
| FEAT-237.TC-20 | AC-7 | negative | a test makes the third write of the transaction fail | 1. Look the ISIN up. | 0 changes in all tables but `fetch_run`; the answer 500; the app shows "App error" | integration | feature, regression · automated | critical |
| FEAT-237.TC-21 | AC-7 | boundary | every website answers and none knows the bond | 1. Look the ISIN up. | one run `succeeded`, 0 bonds, 0 snapshots; the answer is 200 with the state `notFound` | integration | feature · automated | critical |
| FEAT-237.TC-22 | AC-8 | positive | the file of version 2 of AC-8 | 1. Start the engine. | version 3; equal counts; equal values; 0 broken links; the copy of version 2 | integration | feature, regression · automated | critical |
| FEAT-237.TC-23 | AC-8 | negative | the same file; a test stops the upgrade in the middle | 1. Start the engine. 2. Start it again. | after 1 the file is version 2, byte for byte the same rows; after 2 it is version 3 | integration | feature · automated | critical |
| FEAT-237.TC-24 | AC-8 | boundary | a file of version 1; an empty file of version 2 | 1. Start the engine for each. | both reach version 3 | integration | feature · automated | scheduled |
| FEAT-237.TC-25 | XC-1 | negative | a planted Flutter file that opens the database and a planted statement outside the repository | 1. Run the import-boundary check. | 2 violations, each with its file | static | regression · automated | critical |
| FEAT-237.TC-26 | XC-2 | negative | a website error that holds an address, a page text and the ISIN | 1. Look the ISIN up. 2. Read `fetch_run`, `source_snapshot` and the answer. | none of the three texts is found | integration | regression · automated | critical |
| FEAT-237.TC-27 | XC-3 | negative | own values for all 11 facts; a bought bond with payments; every website value differs | 1. Look the ISIN up. | own values and the five tables of the owner are the same byte for byte | integration | feature, regression · automated | critical |
| FEAT-237.TC-28 | XC-4 | negative | the five wrong values of XC-4 among right ones; a rating without a text; an agency that is no known word | 1. Look the ISIN up. | 3 are refused, the grade is kept as text, the name is cut, the rest is stored; the rating without a text and the unknown agency are refused | integration | regression · automated | critical |
| FEAT-237.TC-29 | XC-5 | negative | two companies with an active bond; the first comes with the name of the second | 1. Look the ISIN up. | the stored name stays; the other facts are stored | integration | feature · automated | critical |
| FEAT-237.TC-30 | XC-6 | positive | snapshots of yesterday 23:59 and today 00:01 Indian time | 1. Look an ISIN up. | those of yesterday are gone; all runs stay | integration | feature, regression · automated | critical |
| FEAT-237.TC-31 | XC-6 | negative | a test makes the clearing fail | 1. Look the ISIN up. | the answer 200 with the facts; one event in the log | integration | feature · automated | scheduled |
| FEAT-237.TC-32 | XC-7 | positive | a stored Fetch with 2 history rows | 1. Read the log. | one event with the counts; ISIN, name, grades and amounts of the bond are absent | integration | regression · automated | critical |
| FEAT-237.TC-33 | XC-8 | boundary | 500 bonds and 10,000 history rows on the reference phone | 1. Store 20 Fetches with saved answers. 2. Measure. | at most 300 ms at p95 | manual | regression · manual only | scheduled |
| FEAT-237.TC-34 | XC-9 | negative | a kill at a random moment while storing, 20 runs | 1. Look up and kill. 2. Start again. | each time wholly before or wholly after; no run is `running` | integration | regression · automated | scheduled |
| FEAT-237.TC-35 | XC-10 | boundary | two lookups of one new ISIN at the same moment, with the same start time | 1. Send both. | 1 bond, 2 runs, 0 errors | integration | regression · automated | critical |
| FEAT-237.TC-36 | XC-11 | positive | the line on the form with 1, 2, 5 and 10 names at 100 and 200 percent letters, width 320 dp | 1. Read the semantics. 2. Look for cut text. | read once after "Found"; nothing is cut | widget | feature · automated | critical |
| FEAT-237.TC-37 | AC-5 | boundary | an unnamed agency of the old app; then unnamed agencies from two websites, one of them with two ratings | 1. Look the ISIN up. 2. Look it up again. 3. Insert the row of the old app a second time. | the one of the old app shows no longer; the weaker of two shows; the database refuses the second row | integration | feature, regression · automated | critical |
| FEAT-237.TC-41 | AC-8 | boundary | a file of version 3 with `bonds.before-v2.db`, `bonds.before-v3.db` and `legacy-bonds.db`, inside the 30 days | 1. Start the engine twice. 2. Remove a bond that the copies hold. 3. Start again. | all three files are the same byte for byte | integration | feature · automated | critical |
| FEAT-237.TC-42 | AC-8 | negative | a file of version 2; free space of 2.9 times its size, then of 3 times | 1. Start the engine for each. | first: version 2, no copy left, the fault screen with `Phone storage is full — free some space and try again.`; then: version 3 | integration | feature · automated | critical |
| FEAT-237.TC-45 | XC-13 | positive | the file of version 2 of XC-13 | 1. Start the engine. 2. Compare `bond_position` with the copy of version 2. 3. Count the brokers of the bond with both names. | equal in every earlier column; 2 entries, 1 broker | integration | feature, regression · automated | critical |
| FEAT-237.TC-46 | XC-13 | negative | an old entry at "Kite" | 1. Save the same ISIN at "Zerodha-Kite", " zerodha kite ", "ZERODHA" and "Zerodha- Kite". 2. Add one at "Groww" and rename it to "Zerodha". | rule B1 refuses all four and the renaming; "Kite" stays | integration | feature, regression · automated | critical |
| FEAT-237.TC-47 | XC-13 | boundary | an old entry at "Kite"; entries without a broker | 1. Save at "Kite Bonds". 2. Save without a broker, then with two spaces. 3. Rename "Kite" to "Zerodha-Kite". 4. Do the same for an ISIN that also has an old entry at "Zerodha", then remove that entry and try again. | taken; the second without a broker is refused, as today; renamed; refused by B1, then renamed | integration | feature · automated | critical |
| FEAT-237.TC-48 | XC-13 | positive | an ISIN watched at "Zerodha", "Kite" and "Grip" since version 2 | 1. Change the note of "Kite". 2. Move "Kite" to the Portfolio. | the note is stored; one entry is left, bought, with the name "Kite" | integration | feature, regression · automated | critical |
| FEAT-237.TC-49 | XC-13 | negative | a file of the old app with one ISIN at "Zerodha" and at "Kite", imported straight into version 3 | 1. Start the engine. | the first entry is imported; the second stays in `legacy-bonds.db` and an alert names it with the rule | integration | feature · automated | critical |
| FEAT-237.TC-50 | XC-13 | boundary | a table of 12 writings of broker names, among them a tab, a hard space and two spaces inside | 1. Clean each name as before a save. 2. Work out the key in the engine and in the database. | equal for each; the writings of "Zerodha-Kite" with a tab or a hard space give the key `zerodha-kite` | unit | feature, regression · automated | critical |
| FEAT-237.TC-52 | AC-3 | positive | bond A stored with CRISIL AA and CARE AA; every fact and CRISIL come again; CARE is not named, then named with a day of 2024 | 1. Look the ISIN up for each. | both ratings stay; `staleData` true both times | integration | feature, regression · automated | critical |
| FEAT-237.TC-53 | AC-3 | boundary | bond A stored with every shown fact and two ratings; then no maturity date; then also CARE not named; then only the company sent; also a bond nobody knows, and a kept "no end date" | 1. Look the ISIN up for each. 2. Read `olderFacts`. | empty; `maturityDate`; `rating`, `maturityDate`; all but the company in the order of the form with `rating` once; empty for the last two | integration | feature, regression · automated | critical |
| FEAT-237.TC-54 | AC-3 | positive | `olderFacts` with 1, 2, 5 and 10 names | 1. Tap Fetch. | one line with the labels of the boxes, in the order of the list | widget | feature, regression · automated | critical |
| FEAT-237.TC-55 | AC-2 | boundary | every fact stored with the source old app, owner, empty or unknown; also "At maturity" with a credit day | 1. A website sends no fact. 2. It sends one other value, once for each fact. | "Found" each time; a stored fact changes only by the word of a website; the kept facts keep their source; the answer names only websites | integration | feature, regression · automated | critical |
| FEAT-237.TC-57 | AC-4 | negative | company, bond name, series or exchange as an empty text, blanks, a tab or a hard space | 1. Look the ISIN up. | the stored value stays, no history row; a cut name has no blank at its end | integration | feature, regression · automated | critical |
| FEAT-237.TC-58 | AC-5 | boundary | three ratings of one Fetch whose row numbers fall | 1. Store them. 2. Read them. | they come back in the order in which they were written | integration | feature, regression · automated | critical |
| FEAT-237.TC-60 | AC-4 | boundary | a coupon of 1e30, -1e30, NaN and Infinity | 1. Check the answer. | the coupon is refused, the other facts stay, nothing stops | integration | feature, regression · automated | critical |
| FEAT-237.TC-61 | XC-5 | positive | two websites send the name of another active company, a third the right name | 1. Look the ISIN up. | the right name is stored and shown; the log names the two websites | integration | feature, regression · automated | critical |
| FEAT-237.TC-62 | AC-8 | boundary | a file of 1000 bytes with a write-ahead log of 500; free 4499 and 4500 bytes | 1. Start the upgrade. | refused; started | integration | feature, regression · automated | critical |
| FEAT-237.TC-63 | AC-7 | boundary | the register does not know the bond; two other websites fail | 1. Look the ISIN up. | "Not Found"; the run is `partial` with the kind of both failures and no error code | integration | feature, regression · automated | critical |
| FEAT-237.TC-76 | AC-8 | boundary | the copy put back as `bonds.db` and changed, beside the older `bonds.before-v3.db`; a write error halfway, a killed app halfway, and a damaged file | 1. Start the upgrade. 2. Start again. | the older copy is the same byte for byte until a new, checked one takes its place; the file stays version 2; the next start upgrades it | integration | feature, regression · automated | critical |
| FEAT-237.TC-77 | AC-5 | positive | every rule of the table `instrument_rating` | 1. Write right and wrong rows. | the right ones are taken, every wrong one is refused | integration | feature, regression · automated | critical |
| FEAT-237.TC-78 | AC-5 | negative | a stored sentence | 1. Change each column. 2. Delete the row. | only a later last time is taken; rule B11 refuses the rest, the delete while the bond is in use | integration | feature, regression · automated | critical |
| FEAT-237.TC-79 | AC-8 | boundary | files of version 1 and 2 with old rating texts: a grade, a text without a grade, blanks; 80,047 texts of at most 10 characters with each agency word of the reader, spaces of six kinds, outlooks and endings; a Fetch in which no website names a rating | 1. Start the engine for each. 2. Load the ratings. 3. Look the ISIN up. | one valid row for each text, none for blanks; every loaded grade is the one of the reader of the websites; a low rating shows without an answer about it; no row is written back | integration | feature, regression · automated | critical |
| FEAT-237.TC-80 | AC-5 | positive | answers of three websites: the same again, another order, a pause, a changed word | 1. Store them. 2. Read the table. | a sentence goes on, a new or returning one is a new row | integration | feature, regression · automated | critical |
| FEAT-237.TC-81 | AC-5 | boundary | random answers over 8 Fetches; a clock that goes back | 1. Store them. 2. Compare the table with what was said. | every sentence stands with its runs; the times never go back | integration | feature, regression · automated | critical |
| FEAT-237.TC-82 | AC-6 | positive | the rows of day, grade, spelling, "(CE)" and end | 1. Look the ISIN up. | the rating of the rule shows | integration | feature, regression · automated | critical |
| FEAT-237.TC-83 | AC-6 | boundary | an end without a day; the rating said again after it; the same website saying both | 1. Look the ISIN up after each. | it heals and does not go to and fro | integration | feature, regression · automated | critical |
| FEAT-237.TC-84 | AC-6 | boundary | unnamed agencies with and without a name on three websites, also with ends | 1. Look the ISIN up. | one name, long or short, is one agency, its worse grade is not lost; without a name each website stands for itself | integration | feature, regression · automated | critical |
| FEAT-237.TC-85 | AC-6 | boundary | the old app; a day that has not come; the day of GoldenPi; a short-term grade alone, beside and after a long-term one | 1. Look the ISIN up. | none of them chooses the shown rating | integration | feature, regression · automated | critical |
| FEAT-237.TC-86 | AC-3 | boundary | silent websites; the shown grade said again with, without and with an earlier day | 1. Look the ISIN up. | the silent ones stand last; an earlier day confirms nothing | integration | feature, regression · automated | critical |
| FEAT-237.TC-87 | AC-3 | negative | a bond stored as unrated; no website says it today | 1. Look the ISIN up. | unrated goes on showing and `olderFacts` names the rating | integration | feature, regression · automated | critical |
| FEAT-237.TC-88 | AC-6 | negative | a low rating without a day beside a better one with a day; two unnamed ratings, in both orders, with two days, one or none, for an ISIN with INE and with IN0; a raise by the same website; an end beside unrated | 1. Look the ISIN up. | the low one shows, of two low unnamed ones the weaker, in the headline, the list of agencies and the wait; the raise ends it; the end stops unrated | integration | feature, regression · automated | critical |
| FEAT-237.TC-89 | AC-5 | boundary | every grade with a blank before both signs and each ending; 26 right grades and spellings such as "CARE A-PP MLD", "AA A", "A 1+", "AAA-", "BB - Stable", "BBB - Stable" | 1. Read each. | the grade that is meant, or none; nothing is guessed; of all readings of BB+ or lower the lowest one; a low rating later in the text counts; a random text of up to four ratings never gets a better grade than it says | unit | feature, regression · automated | critical |
| FEAT-237.TC-90 | AC-5 | positive | the saved list of NSE with older ratings | 1. Look the ISIN up. | the newest is valid, the others are earlier ones with their own word | integration | feature, regression · automated | critical |
| FEAT-237.TC-91 | AC-5 | positive | the saved answers of every website that names ratings | 1. Read each. | every sentence is handed on; the shown rating before and after is named | integration | feature, regression · automated | critical |
| FEAT-237.TC-92 | AC-6 | negative | 12,000 random answers of one to three Fetches with silent websites, ends and another order, and one more rating that is worse than the headline; the three examples of audit E48 | 1. Look the ISIN up with and without it. | the headline is never better with it, for every grade | integration | feature, regression · automated | critical |
| FEAT-237.TC-93 | AC-6 | boundary | unnamed agencies with and without a name; 21 ratings | 1. Look the ISIN up. | `agencyName` holds the name or null; 20 entries, the shown one first, the strongest left out | integration | feature, regression · automated | critical |
| FEAT-237.TC-94 | AC-6 | positive | agencies with other grades, equal grades, days inside and outside two years, no day, only older ones; every case also in another order and with silent websites | 1. Look the ISIN up. | the lowest of the last two years shows, whoever answered; with equal grades the newest | integration | feature, regression · automated | critical |
| FEAT-237.TC-95 | XC-14 | boundary | a bond only looked up, 23 hours, 24 hours, 24 hours and 1 ms ago; the clock 1 hour back; a bond never fetched; a failed Fetch between; another time zone | 1. Fetch another ISIN; also fetch the same ISIN after 30 hours, found and failed. | gone only after more than 24 hours; the bond just fetched stays | integration | feature, regression · automated | critical |
| FEAT-237.TC-96 | XC-14 | positive | a bond at two brokers; two bonds of one company | 1. Remove one entry. 2. Remove the other. | the bond stays, then goes; the company goes with its last bond | integration | feature, regression · automated | critical |
| FEAT-237.TC-97 | XC-14 | negative | a bond on the Watchlist, one in the Portfolio | 1. Clean up 10 years later. 2. Delete each table directly. | every row is the same; the database refuses with rule CRUD or B11 | integration | feature, regression · automated | critical |
| FEAT-237.TC-98 | XC-14 | negative | a fault at each of the six deletes, one that ends the transaction with a second bond behind it, inside Remove, and in each step of the clean-up; a fault while the Fetch is checked or stored; a bond fetched again after the list was read; a Fetch or a Save that waits while the clean-up deletes its bond | 1. Clean up; remove; write. | that bond stays whole and the next one goes; one line in the log for each fault, and nothing of the second bond in the bytes; without a fault one transaction for all; a locked database is asked once; the bond fetched again stays; the waiting one makes the bond again; the Remove is undone; the Fetch answers; a Fetch that cannot be stored writes one failed run, cleans up and gives its first fault on; no ISIN in the log | integration | feature, regression · automated | critical |
| FEAT-237.TC-99 | XC-14 | positive | the links of the schema; a deleted bond | 1. Compare the list of tables. 2. Fetch the ISIN again. | no table is forgotten; after the delete it is a first Fetch | integration | feature, regression · automated | critical |
| FEAT-237.TC-100 | XC-14 | boundary | a deleted bond while another connection is open; a reader at the same moment | 1. Search the bytes of the file. | the ISIN is not in it and the write-ahead log is empty; with a reader no fault and no waiting | integration | feature, regression · automated | critical |
| FEAT-237.TC-101 | XC-14 | negative | a file of the old app with bought, watched, matured, incomplete and refused bonds; a file of version 2 with 40 bonds, 12 in use | 1. Import or upgrade. 2. Clean up 10 years later. | no row of a bond in use is changed or gone | integration | feature, regression · automated | critical |
| FEAT-237.TC-102 | XC-14 | negative | an old looked-up bond and a fault | 1. Start the engine twice. | the first start goes on; the second one cleans | integration | feature, regression · automated | critical |
| FEAT-237.TC-103 | XC-15 | boundary | a copy of 29 days, 30 days less 1 ms, 30 days and 400 days; a copy with a new file date | 1. Start the engine. | it stays, stays, goes, goes; the file date changes nothing | integration | feature, regression · automated | critical |
| FEAT-237.TC-104 | XC-15 | boundary | no time, twelve unreadable times (empty, 0, negative, cut off, underscore, letters), a stop while the time is written, the clock back, two copies of two updates, a second update, a stop between the copy and its time | 1. Start the engine. | the 30 days begin again where the time is unknown; each copy has its own | integration | feature, regression · automated | critical |
| FEAT-237.TC-105 | XC-15 | negative | a damaged database, another version, a file that takes no write; the copy is due | 1. Start the engine. | the copy stays | integration | feature, regression · automated | critical |
| FEAT-237.TC-106 | XC-15 | negative | a locked copy; its side files; `legacy-bonds.db` and eight files with similar names; a folder with the name of a copy; no copy | 1. Start the engine. | the locked copy stays with all its files and goes at the next start; only the exact names go; no path in the log | integration | feature, regression · automated | critical |
| FEAT-237.TC-107 | XC-14 | positive | a real import with two incomplete bonds and a refused one | 1. Remove one incomplete bond. 2. Look the refused one up. | the alert of the removed bond is gone and its ISIN is out of the file; the other alerts stay | integration | feature, regression · automated | critical |
| FEAT-237.TC-108 | AC-5 | positive | each agency word directly before each of the 26 grades, with every text that can follow; wrong ones such as "CrisilA1+", "XCRISILBB"; all agency names of the saved answers; a row that an older reader stored without a grade | 1. Read each. 2. Store the better reading. | the grade behind the word, only at the start of the text; no name is a grade; the older row stays, counts for nothing and never comes again | unit, integration | feature, regression · automated | critical |

### Coverage per criterion

| Criterion | Positive | Negative | Boundary |
|---|---|---|---|
| AC-1 | TC-1, TC-2 | TC-3 | not applicable — the criterion has no range |
| AC-2 | TC-4 | TC-5 | TC-6, TC-55 |
| AC-3 | TC-7, TC-9, TC-52, TC-54 | TC-8, TC-87 | TC-53, TC-86 |
| AC-4 | TC-10 | TC-11, TC-57 | TC-12, TC-60 |
| AC-5 | TC-13, TC-77, TC-80, TC-90, TC-91, TC-108 | TC-14, TC-78 | TC-15, TC-37, TC-58, TC-81, TC-89 |
| AC-6 | TC-82, TC-94 | TC-88, TC-92 | TC-83, TC-84, TC-85, TC-93 |
| AC-7 | TC-19 | TC-20 | TC-21, TC-63 |
| AC-8 | TC-22 | TC-23, TC-42 | TC-24, TC-41, TC-62, TC-76, TC-79 |
| XC-1 | not applicable — the case of the other kind proves the criterion | TC-25 | not applicable — the case of the other kind proves the criterion |
| XC-2 | not applicable — the case of the other kind proves the criterion | TC-26 | not applicable — the case of the other kind proves the criterion |
| XC-3 | not applicable — the case of the other kind proves the criterion | TC-27 | not applicable — the case of the other kind proves the criterion |
| XC-4 | not applicable — the case of the other kind proves the criterion | TC-28 | not applicable — the case of the other kind proves the criterion |
| XC-5 | TC-61 | TC-29 | not applicable — the case of the other kind proves the criterion |
| XC-6 | TC-30 | TC-31 | not applicable — the case of the other kind proves the criterion |
| XC-7 | TC-32 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-8 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-33 |
| XC-9 | not applicable — the case of the other kind proves the criterion | TC-34 | not applicable — the case of the other kind proves the criterion |
| XC-10 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion | TC-35 |
| XC-11 | TC-36 | not applicable — the case of the other kind proves the criterion | not applicable — the case of the other kind proves the criterion |
| XC-13 | TC-45, TC-48 | TC-46, TC-49 | TC-47, TC-50 |
| XC-14 | TC-96, TC-99, TC-107 | TC-97, TC-98, TC-101, TC-102 | TC-95, TC-100 |
| XC-15 | not applicable — the boundary cases hold the good case (30 days) | TC-105, TC-106 | TC-103, TC-104 |

Known coverage gaps: none — every criterion has at least one case.

### Results

| TC | Status | Environment | Date | Tester | Defect |
|---|---|---|---|---|---|
| every case but TC-33 | pass | GitHub, code-checks run 52367645784 on 6899e98d (3,663 engine tests, 894 app tests) | 2026-12-28 | Claude (automated run) | all red cases of run 52365755450 repaired in 6899e98d |
| TC-33 | pass — p95 252.6 ms (limit 300), longest 282.3 ms, 60 Fetches with 500 watched bonds and 26,700 rating rows. The TEST app asks 15 websites; 17 cost about 5 % more on the computer, so about 266 ms. 200 old look-ups cleaned at once: start 2.9 s, Fetch 3.1 s, about 15 ms for each bond; accepted (§11) | the reference phone, TEST build 5183 | 2026-12-27 | the phone tester; Claude | — |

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
| 2026-12-26 | Claude for the Developer, PROVISIONAL | Ratings get a table of their own. | §11, way A |
| 2026-12-26 | main terminal t2cx, after audits E44 to E47 | The table holds every sentence of every website; the shown rating is worked out when it is read. The steps and the Danger go to FEAT-240 and issue 525. | one stored grade for each agency lost what was said, and every repair of the steps opened a new case |
| 2026-12-26 | main terminal t2cx | A low rating is never hidden by a better one of another website, and a worse grade never makes the bond look safer. | FEAT-009 XC-31 (7) |
| 2026-12-26 | the Developer (FE-D-18, FE-D-30), brought forward by t2cx after audit E48 | The Rating box shows the lowest rating of the last two years, whichever website answered. | the choice by official websites hid a danger three times, whenever another website was silent |
| 2026-12-26 | main terminal t2cx, from the documents | The engine deletes no copy of the database. | `docs/build/features/FEAT-009/build-gate.json` 6.5 and `design/db/operations/legacy-import.json`; deleting data of the owner needs the yes of the Developer. Replaced the same day by the two rows below |
| 2026-12-26 | the Developer | The core rule "Only What the Owner Keeps": the app keeps only what is in the Portfolio or on the Watchlist. | DBC-32; what nobody keeps is not needed |
| 2026-12-26 | the Developer | The safety copy of a database update goes after 30 days: "A ... that is a good idea. Update all the docs." `legacy-bonds.db` stays; the Developer is asked about it when the Portfolio is ready. | DBC-49 |
| 2026-12-26 | main terminal t2cx | The clean-up runs after each Fetch and at each start. A looked-up bond that is fetched again, with no other Fetch and no start of the engine between, keeps its old rows. | without the start a looked-up bond waits for the next Fetch |
| 2026-12-26 | Claude for the Developer, PROVISIONAL | "Zerodha", "Kite" and "Zerodha-Kite" are one broker by a calculated column; saved names stay. | FE-D-19; no row of the owner is rewritten |

### Assumptions

1. We assume that a website that says a rating again without a break means the same rating. If that is not true, two runs stand as one row; no grade is lost.
2. We assume the day beside the rating document of GoldenPi is perhaps not the day of the rating. It is stored and not used for choosing.
3. We assume that a rating of the old app belongs to the agency stored with it. If the agency is empty, the rating is stored as "Other" without a website; it shows only until a website names a rating.

### Unknowns

None that changes the design. Not proven on a real answer: an end that ICRA or Grip names, because no saved answer holds one.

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
| Spec version reviewed | parts of 0.4.0 to 0.7.0 (audits E35 to E56, §13); 0.8.1 not audited |
| Review checklist | `docs/specs/README.md` §12, template 1.0.0 |
| Reviewers by role | Kimi — developer and tester; AGY — security reviewer and tester; the Developer — product owner; the Developer — designer for the one new line |
| Where | the audit before the build and the pull request into `feat` |
| In review → verdict | in review since 2026-12-29, PROVISIONAL; no verdict yet: the audit of the final commit is open |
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
| Testability | pass | 71 cases, each for one criterion |
| Scope | pass | 10 named non-goals |
| Contracts and data | accepted risk | contract words and database version 3 wait for the yes; owner: the Developer |
| Release safety | pass | forward only, with a copy of version 2 |
| Dependencies | pass | FEAT-236 is done; order with issue 525 in §4 |

## 11. Four-layer outline

- **Front end:** none — Engine (no screen); the feature has no screen of its own.
- **Contract:** none — an engine job; no operation of the contract calls it.
- **Database:** `data_source` R, `issuer_company` CRUD, `bond_instrument` CRUD, `instrument_rating` CRUD, `bond_position` R, `alert` D, `fetch_run` CU, `source_snapshot` CRD, `instrument_change` CRD; all existing tables of the locked schema (`design/db/schema.sql`); migration: yes, §12.
- **Back end:** engine job `triggerSync (SyncService.trigger_sync)` (`design/backend/async-jobs/async-catalog.json`) → service `` → repositories; no controller and no HTTP route; each write is one transaction (NFR-CAP-002); database CRUD rows SYS-FETCH-MERGE.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.json`).
- **Security:** SEC-01, SEC-16, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-REL-001; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-013, DC-023.
- **Domain entities:** Data Source, Issuer Company, Bond Instrument, Instrument Rating, Bond Position, Alert, Fetch Run, Source Snapshot, Instrument Change.
- **Observability:** the job and start-up events of the engine log (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Front end and contract, added by the author:** the first two lines above and the field "Contract" of the header come from the feature list and name only screens and operations of the feature itself. This feature also changes the answer of `lookupIsin` (contract 0.7.0, CR-API-24; §4): the facts are stored at Fetch, `staleData` has a second case, `olderFacts` and `agencyName` are new and optional, `agencyRatings` holds up to 20 entries. The Add Bond form of FEAT-009 has one new line: which facts come from an earlier Fetch (AC-3).
- **Added by the author:** SEC-09, because `fetch_run.error_detail` and `source_snapshot.error_message` hold only the kind of failure, never an address, a page text or a stack trace.
- **CRUD letters:** the first Fetch of a bond creates its rows, a later one updates them. The rows of `source_snapshot` of earlier days are deleted (FR-012); the midnight job deletes them too. A bond that nobody holds or watches is deleted with its rows and alerts (FR-019).
- **DC-013, no automatic deletion:** kept for every record of the owner: no watch entry, amount, payment or bond in use is deleted. The engine clears raw answers after one day (DBC-14), what was only looked up (DBC-32) and the safety copy of an update after 30 days (DBC-49).
- **Migration:** database version 3 (question 2; §12 "Data migration").
- **Size:** tier L of `sizeTiers` (`tools/sequence/work-order.json`), since the decision that all ratings are kept: a new table is a tier L trigger. Without it the feature was tier M. So all 13 sections are written in pass 2, and the locks of the schema and the contract are opened by a change request.
- **New table:** `instrument_rating` is missing in the generated lines above and in the header, because the locked schema does not have it yet.

### What is written, when and in which transaction

The websites are asked first, with no transaction open (S5-L2-3.1), and their values are checked. Then one `BEGIN IMMEDIATE … COMMIT` writes, in this order:

| Step | Table | What is written |
|---|---|---|
| 1 | `issuer_company` | created on the first Fetch of a company (code = ISIN characters 4 to 7); the name is changed only when it differs after `company_key`, so "Ltd" and "Limited" cause no change |
| 2 | `bond_instrument` | created or changed: the facts, `field_sources` (website of each fact), `is_unrated`, `has_no_end_date`, `last_fetched_at` |
| 2b | `instrument_rating` (new) | a new row for each new sentence; the last time of each sentence that goes on; nothing is deleted here |
| 3 | `fetch_run` | one finished row: start, end, trigger, outcome, number of websites that answered and that failed |
| 4 | `source_snapshot` | one row for each asked website, also for one that failed, did not know the bond or came too late; the same columns each time (DBC-13) |
| 5 | `instrument_change` | one row for each fact, but not the rating, whose stored value changed, with old value, new value and website; none on the first Fetch and none when nothing changed |

`data_source` is only read. The pauses of a website stay in memory, as built. The design note S6-L3-6.9 clears two columns of `data_source` in this transaction, but the CRUD matrix gives this feature only R; this plan follows the matrix.

### The form and the database hold the same

1. **Check before the choice.** Each value of each website is checked against the limits of the tables: allowed words, length, range, and start date not after maturity date. Texts longer than their column (company and bond name 120 characters) are cut and the coupon is rounded to 4 decimals here, once, for both.
2. **A refused value counts as not sent by that website.** The next website that has a valid value wins. The log says `data_rejected` with website, fact and rule, without the value. A text of blanks only counts as not sent, for the names, the series and the exchange. A number that cannot be rounded is refused like any other.
3. **One result for both.** Inside the transaction the stored facts are read and joined with the valid facts of today. That one result is stored, and after COMMIT the same result is the answer to the form. The form no longer gets the facts by a second way.
4. **What the owner sees for a refused value:** the value of the next website; without one, the value stored earlier; without that, "—", and "Not known" for the rating and its agency, the words the form uses today.
5. **A fact or a rating from an earlier Fetch is marked.** When a stored fact that the form shows was not sent, or a shown rating of any agency was not confirmed (§2), the answer sets `staleData`, a field that exists, names the facts in `olderFacts`, an optional field, and the form shows one line, "Bond website down. This is old data: Rating, Maturity Date." (FE-D-23). Without it, an old rating would look confirmed today. The line is new on the form; the Developer sees it at Stop 1.
6. **The company name (rule B1)** is checked in the same transaction, before it is written. A name that belongs to another company with an active bond counts as not sent by the websites that sent it; the name of the next website is taken. Without one, the form shows the stored name, or "—".
7. If the database still refuses a write, that is a fault in the check: nothing is stored and the form shows "App error". This replaces, for one ISIN, the design rule S5-L2-4.1 that skips a refused record and goes on.

### The ratings of all agencies

The Developer, 2026-12-26 (issue 525): nothing is hidden. So the database keeps what each website said, and the shown rating is worked out from it.

| Way | Good | Weak |
|---|---|---|
| **A. A table `instrument_rating`**, one row for each sentence of each website | nothing that was said is lost; a wrong rule of reading or showing can be repaired later from the rows; the database checks agency, kind, grade and date | about 180 rows for each bond after 10 years |
| B. One row for each bond and agency (versions 0.4.0 to 0.5.5) | few rows | the choice is made while storing: what was not chosen is lost, and each repair of the steps opened a new case (audits E42 to E44) |
| C. A JSON list on `bond_instrument` | no new table | a list in one column breaks the rule "no lists" of the logical design (`L3_normalisation.json`) |

**Recommendation: A**, decided by t2cx.

**Storing (one rule for every kind).** A sentence is kind, agency, name, grade, sent grade, outlook, own word, watch and day of one website. When the last answer of that website held the same sentence, its row goes on: only `last_seen_at` moves. Otherwise a new row begins. The time is the time of the Fetch, but always later than every stored one, so a clock that goes back changes no order. Rule B11 lets the database refuse every other change and every delete.

```sql
CREATE UNIQUE INDEX uq_instrument_rating_1 ON instrument_rating (
  bond_instrument_id, coalesce(data_source_id, ''), rating_agency, coalesce(agency_name, ''), statement_kind,
  coalesce(grade, ''), coalesce(sent_grade, ''), coalesce(outlook, ''), coalesce(rating_action, ''),
  coalesce(rating_watch, ''), coalesce(rated_on, ''), first_seen_at);
```

**Reading.** No website engine leaves a sentence out: a row with a grade text or an end is handed on, also without a readable grade or a named agency. The kind is `valid`, `earlier` (a list of old ratings: India Bond Info, NSE, CDSL) or `ended`. A field that a page does not have is empty, never a failure.

**Showing**, for each agency (AC-6):

1. Take the present ratings of each website.
2. Leave out what an end covers. Both have a day: an end of the same day or later, from any website. One has none: an end of another website that began after the rating was last said, or one of the same website said in the same Fetch or later.
3. The rating of the old app counts only while no website has a rating or an end for this agency; for "Other" only while no website has any rating.
4. When a rating of the last two years is left, the older ones do not count; a rating without a day counts as new. Then the newest day wins, a rating with a day before one without; then the weakest grade; then "(CE)" and "(SO)" before the plain spelling, because a website leaves the ending out more easily than it invents one; then the code of the website.
5. **A danger is never hidden.** A low rating without a day is not beaten by a better or equal one with a day of another website; a rating with a day of the same website beats it only when it is not low itself. Two unnamed ratings in one answer can be two agencies: when one is low, the weakest one shows, whether it has a day or not (audit E60).

**The headline** (the Developer, FE-D-18 and FE-D-30) is the lowest of the shown ratings of the last two years; with equal grades the newest, a day before none; then "(CE)" and "(SO)", the name of the agency and the code of the website, so that it never depends on who answered. A rating without a day counts as new, from every website, also when the old app gave it and for GoldenPi, whose day is not sure. Only when no agency has a rating of the last two years, it is the lowest of the older ones. The other ratings follow in the same order. **One more, worse rating never improves it.** 

**The upgrade from version 2 loses no low grade.** The rating of version 2 is a text of at most 10 characters, and only the import of the old app writes it (the released app stores no Fetch). The old app took off the name of the agency and kept the outlook, so "CARE BB/STABLE" is stored there as "BB/STABLE". The upgrade does not read such a text: it copies it, and fills the grade only when the text is exactly one of the 26 grades, with or without one (CE) or (SO); blanks before the ending are allowed, so "BB+ (CE)" gets the grade "BB+(CE)" (audit E59). `repository.read_ratings`, the only place that takes the column `grade` from the database, reads every other text of the old app with `rules.grade`, the one reader of the app, at each load; nothing is written back (B11). So the upgrade and the websites can never read differently, also for "IVR BB-" and "AA/STABLE" (audit E50). A sentence of a website is not read again: it was read when it came, and another grade would make it a new row at each Fetch. A withdrawn rating ("BB WD") gets no grade. The backup is a copy of the whole file and nothing is exported, so no other place reads the column.

**An old low rating does not vanish** (t2cx, 2026-12-26, until FE-D-30 gives it its own row). A present rating of BB+ or lower that is older than two years stands in `agencyRatings` after the current ones, also when only this one differs; one of BBB- or better stays out. Only a later rating of its own agency with a day replaces it. Beside a new rating of its agency without a day the order is not known, so both are named. Two ratings of one website without an agency name can be two agencies, so both are named too.

**Known, and accepted by t2cx on 2026-12-26.** Two things are changes and no additions, so the general test (TC-92) leaves them out:

1. A website says another rating of an agency in place of its old one. Example: another website says CARE AA with a day; this website said CARE A with a day and now says BBB- without one. Its A is gone and AA shows, because a day goes before none. With BB instead of BBB- the BB shows, because a low rating without a day is not beaten.
2. A website names an agency for the first time, and that ends the rating of the old app (point 3), also when the day of the website is old. Example: the old app holds CARE BBB, a website says CRISIL AAA, and then one says CARE BB of 2020. AAA shows, and the BB stands in the line.

- **A silent website** changes nothing, so the shown rating does not depend on who answered.
- **It is not stored a second time**, because the two-year limit of the line "Agencies differ" depends on today.
- **`is_unrated`** is true only when a website says so, no rating shows and no website says in its last answer that a rating ended.
- **The columns of today:** version 3 copies `credit_rating` and `rating_agency` into the new table and then nothing reads them; they are dropped in a later version, as the migration plan asks. The import of the old app writes the new table from then on.
- **Raw answers:** one website can name two agencies, but `source_snapshot` has one place. It gets the column `all_ratings` (JSON), which is right for a raw copy that lives one day.
- **The rating audit** (DBC-41, `ratingAudit`) reads "mismatch" from the rows instead of from `dissenting_rating`.

### The reader of a grade

One reader, `letters` in `sync/grades.py`, for every website and for the texts of the old app (TC-89, TC-108; audits E53 to E56).

**a. Make the text plain.**
- A small "r" directly behind a grade letter A to D or a sign goes away when one of the ends of the first table row follows: it marks an old PP-MLD rating and says nothing about the grade ("BBr/Stable").
- Then capitals. Each dash (U+00AD, U+2010 to U+2015, U+2212, U+FE63, U+FF0D) becomes "-". "PP-MLD", "PP MLD" and "PPMLD" become one space, never nothing.

**b. Find the place of the first grade.**
- *Agency words:* CRISIL, ICRA, [ICRA], CARE, ACUITE, ACUITÉ, INDIA RATINGS, IND-RA, IND, BWR, IVR, SMERA, FITCH. "[ICRA]" always stands free, also with letters directly behind it.
- *Words before a grade:* provisional, long-term (with a space, a dash or nothing), rating, ratings, rated, each with ":" or spaces around it. They are skipped before and behind an agency word, and also where no agency word stands.
- The place is the start of the text, behind these words and an agency word, glued or not. When no letters of c stand there, it is behind the first free-standing agency word that has them. No other place counts: "The CrisilBB" and "nAAA" have no grade.

**c. Read the letters:** AAA, AA, A, BBB, BB, B, CCC, CC, C, D, the longest first. A letter or a digit glued behind them: no grade ("CREDIT", "A1+", "BBx"). What follows decides:

| What follows the letters | Readings | "BB…" | "AA…" |
|---|---|---|---|
| an end: the end of the text, a space and other text, `/ ( ) , ; : . ] \| &` or a quotation mark | the letters | BB | AA |
| a sign, then an end | letters and sign | BB- | AA- |
| a sign, then a letter, a digit or anything else ("-Stable", "-1+", "-INC") | **doubt:** without and with the sign | BB- | none |
| space and a plus, then the end of the text, `(`, `)`, `]`, `/`, `,` or an outlook word (stable, positive, negative, developing, watch): "BB + Stable", "AA +/Stable" | letters and sign: a plus has no second meaning there | BB+ | AA+ |
| space and a minus, then the end of the text, `/` or `,`: "AA -", "AA -/Stable" | letters and sign | BB- | AA- |
| space and a sign, then anything else: "BB - Stable" and "AA - (Stable)", where the minus can be a dash, "AA + x", "AA +;", "CC + [ICRA] CCC" | **doubt:** without and with the sign | BB- | none |
| a sign that this grade cannot have ("AAA-", "D+") | **doubt:** the letters | - | AAA-: none; D+: D |
| space and the same letter again, one or more ("AA A", "BB B", "CC C-") | **doubt:** the first; the second; both joined. The sign of the second is read as in the rows above and stands in the joined form too. A form that is no grade is left out | none (could be BBB) | none |
| space and one digit 1 to 4 alone, with or without "+", also behind a sign ("A 1+", "A- 1+"); not "AA 10 years" | **doubt:** the letters and their sign | BB, BB- | none |
| any other character ("_", "*") | **doubt:** the letters | BB | none |

"(CE)" or "(SO)" belongs to the grade when it stands directly behind the letters or the sign; a space between is allowed. It is put at the end of the grade. The sign always stands before it, so nothing behind it is a sign: "AA(CE)-Stable" is AA(CE), "BB - (CE)" is BB-(CE). Only a letter or a digit glued behind it is a **doubt** ("BB(CE)Stable" is BB(CE), "AA(CE)Stable" is none).

**d. One rule for every doubt:** when all readings are BB+ or lower, the lowest one counts; else there is no grade. The text is always kept. A rating of a website that was stored without a grade gets one at the next Fetch, when its website says it again and this reader understands it: it is kept as a new row, the old row stays. When the old row came before the Save, a lowering that it holds raises no alert: it is an old fact. The bond is still Danger.

**e. Later ratings in the same text.** Every one is read by step c and d. A space is allowed behind a separator and before what follows. It stands:
- behind a free-standing agency word, anywhere ("AA (upgraded from CARE BB)");
- behind an agency word glued to it, only behind a separator `/ , ; | &` ("AA, CrisilD"; "(cared for)" is nothing);
- behind a separator and one of the words before a grade ("AAA / Provisional D");
- behind a separator alone, only when the end of the text, a sign, one of `/ ( ) , ; | &` or an outlook word (stable, positive, negative, developing) follows ("AA/D"; "AA; B Series" is AA).

The first rating counts. But of all later ones that are BB+ or lower, the lowest counts instead, when it is lower than the first one, or when the first one is a doubt without a grade. A later one without a grade counts for nothing.

**Known, not read:** the D in "A1+/D" (the first rating is a short-term one) · a second grade behind " - " or "to" ("AA+ - D", "Downgraded to BB-") · "IND-D" · "CRISIL Ratings Limited: BB-" · a capital "R" ("BBR"), so that "DR" is no D. **Known, a false D:** "Cared for" at the start of a text; "Dr" behind an agency word. A false D is seen and can be checked, a hidden D is not.

### Only What the Owner Keeps

**One function,** `repository.drop_bond`, removes all of one bond inside the transaction of its caller. It stops when a Bond Position names the bond. Else it deletes the alerts, the raw answers, the history and the ratings of the bond, the bond, and its company when no other bond names it. The tables stand in one list that a test compares with the links of the schema. It catches nothing; the caller decides.

**An alert without a link.** The import of the old app writes two kinds that name an ISIN only in their text. "Please complete this bond" is about a bond in the app and goes with it: the function finds it by its title and its first words, which stand in one place for the import and the delete. "Please add it by hand" is about a bond that never came in and stays, also after a look-up: it is an open task of the owner.

**Who calls it.** `storing.clean_up` runs after each Fetch, stored or failed, and once at each start. It takes each bond whose last Fetch (when it was never fetched: its first day) is before now less 24 hours, and never the bond of the Fetch that just ended, because its old facts are in the answer on the screen. The list is read and all its bonds are deleted in one write transaction, which is about four times faster than one for each bond. When one of them has a fault, the whole transaction goes back, and the bonds are deleted one by one, each in its own transaction: the bad bond stays whole, also when a full storage ends the transaction, one line goes to the log without the name of the bond, and the others go. In between a Fetch can come, so each bond is looked up again inside its transaction, and one that was fetched meanwhile stays. **Time on the phone:** about 15 ms for each bond (2026-12-27). The wish is under 1 second for 50 bonds. 20 look-ups a day cost 0.3 s; 200 in one day (3 s) are no real use, so nothing more is built (decision of t2cx). When the database cannot be written at all, the step ends with one line; the next clean-up tries again. The write-ahead log is emptied when at least one bond or raw answer went, whatever happened to the others. Remove (FEAT-036) calls the function in its own transaction; there a fault undoes the whole Remove.

**At the same moment.** Every write is one transaction, so one waits. A Fetch and a Save read the bond by its ISIN inside their transaction. When the clean-up was first, they make the bond again; when they were first, the bond is no longer old, or in use.

**What protects a bond in use.** The function stops first. Behind it the database refuses the delete of the bond, its company, its ratings and its history (triggers `tr_bond_instrument_bd_in_use`, `tr_issuer_company_bd_in_use`, `tr_instrument_change_bd_b11`, `tr_instrument_rating_bd_b11`). Alerts have no such trigger, because the owner and the retention may delete them.

**The bytes.** `secure_delete` overwrites what is deleted. After the COMMIT the write-ahead log is emptied (DBC-43); with a reader at that moment the next clean-up does it.

**Known.** When the clock was back during a Fetch and is corrected, that looked-up bond goes early: accepted, nobody keeps it. While the app is never opened, nothing runs.

### The safety copy of an update

"Before an update of its database the app keeps a safety copy of your bonds for 30 days." This is the sentence for the help page; there is none yet, and no screen of this feature shows it.

- **Which files:** `bonds.before-v<N>.db` for each version N this engine knows. The names are built, not searched. `legacy-bonds.db` is never touched.
- **The time** stands beside the copy in `bonds.before-v<N>.since`. It counts only as 13 plain digits and as a moment not before 26 Dec 2026, the day this feature was made; anything else is no time. It is written under another name first and then put in place, so half a time never stands there. The first start that finds a copy without a readable time writes it, so the 30 days are never too short; for `bonds.before-v2.db` of the released app that is the first start of this version. A new copy deletes the old time first. The date of the file is not used, because a restore changes it, and the database does not hold it, because a restored one would bring the time of another phone.
- **When:** at each start, after the upgrade. The start has then already checked the live file (`quick_check` and the links; a damaged file stops it). The copy goes when the version is the present one, the file takes a write and 30 full days have passed.
- **Order:** the copy goes first, then its files `-wal`, `-shm` and `-journal`, then the time; so a copy that cannot be deleted stays complete.
- **A fault** keeps the copy, writes one line to the log without a path, and the start goes on.
- **Known:** when the clock was far back at the moment the time was written, the copy goes too early. Deleting a file does not overwrite its bytes; the encryption of the phone protects them (DBC-42).

### A lowered rating

Not in this feature. The Developer decided on 2026-12-26 that any step down of one agency is Danger. FEAT-240 and issue 525 find the step from the stored sentences, with the words of DBC-29 in §4; the earlier ratings of India Bond Info, NSE and CDSL are stored for it.

### Own values of the owner (FEAT-242)

1. Own values stand in `bond_position.own_values`, on the owner's entry (FEAT-242 §11). The merge never writes that table, so it cannot overwrite one. A test stores own values for all 11 facts, runs a merge with other values and compares the column byte by byte.
2. The merge still updates the website's value beside an own value, so the line "Website: …" is right after each Fetch.
3. `instrument_change` holds only changes of the websites' values. An own value never makes a row there. The column `rating_direction` stays empty in this feature.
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

**Recommendation: A, in the same version 3 as question 2**, so there is one database change and not two. The same version adds `is_unrated` and `has_no_end_date`, the table `instrument_rating`, and for FEAT-242 the column `bond_position.own_values` and the view `v_bond_fact`. An empty time cannot be misread. The contract stays as it is: `getBondFacts` needs a time, so it answers 404 for a bond that was never fetched. Bonds of the old app keep their import time and stay recognisable by their source `oldApp`.

### What happens on a failure

| Failure | Stored | The owner sees |
|---|---|---|
| One website fails or is late | everything of the others; its snapshot says `error` or `timeout`; the run is `partial` | the facts, as today |
| No website sends a fact that is stored, or confirms a rating that shows | the stored value stays; a missing answer never erases a fact | the stored value, with the line "Bond website down. This is old data: {names}." |
| Nobody sends the payout cycle, and the stored one is "At maturity" with a credit day beside it (old app) | the credit day stays; only the word of a website changes a stored fact, so each history row names a website | the stored values, marked as old |
| A website says that a rating ended | one more row, the end; the ratings that it covers show no longer; no row is removed | the ratings that are left; "Not known" when none is left, as today |
| No website answers | the facts stay; a `failed` run with `fetchFailed` or `rateLimited`; snapshots only when the bond is already stored, because the table needs the bond | the failure message with Try again, as today |
| The bond is not found | a run without error code, because the register answered; it is `partial` and names the kind of each failure when another website failed; no bond and no snapshot | "Not Found", as today |
| A value breaks a limit of the database | it is refused before the choice, as described above; the log says `data_rejected` | the same as is stored: the next website's value, the stored value, "—" or "Not known" |
| The transaction fails (disk full, file busy for 5 s) | nothing of it: all or nothing, so the bonds of the owner stay as they were; a second short transaction tries to write a `failed` run, and the log says it in every case | the "App error" message (500), never "Found" |
| The app is closed during a Fetch | nothing; no run stays `running`, because the row is written only when it is finished | the form, empty of facts |

No step deletes or changes `bond_position`, `watchlist_entry`, `holding`, `monthly_payment` or `goal`.

### What the next features need from it

| Feature | Needs | From this feature |
|---|---|---|
| FEAT-021 Source Note + Save + chips | the stored bond of the ISIN, to link the Bond Position to it in its own transaction | the `bond_instrument` row, the shared transaction helper and a function that creates a bond with only its ISIN and an empty `last_fetched_at` when the Fetch failed (AF-02) |
| FEAT-021, a Save long after the look-up | the bond can be gone, after 24 hours or because the clean-up had the lock first | the Save finds or makes the bond by its ISIN inside its own write transaction, never with an id read before. When the bond is gone it fetches again first; when that fails, AF-02 and DBC-39 count: the Save is never blocked and stores what the owner entered |
| FEAT-036 Remove, FEAT-239 Watchlist auto-expiry | the bond goes with its last entry | `drop_bond` in their own transaction, after the entry, its log and its position; `empty_log` after the COMMIT; a fault undoes the whole Remove |
| FEAT-231 Midnight job | the raw answers and the looked-up bonds | `storing.clean_up`; the safety copy is not its work, the start does it |
| FEAT-240 Rating messages and Security box | the steps of a rating | after a delete the first known rating is no rise and no fall |
| FEAT-011 Duplicate-ISIN error banner | the issuer code and the company name, for both ways of DBC-03, and the broker for comparing | the `issuer_company` row; a company that was only looked up blocks nothing, because no Bond Position exists; `bond_position.broker_key` |
| FEAT-022 Company-first merged card | company, rating, agency, coupon, maturity, secured, "Unrated" | the `bond_instrument` row and its rows of `instrument_rating` |

**Shared with the Add Bond form work (#521):** no table and one optional contract field (`olderFacts`). The engine part can be built beside it. The line of the older facts touches two of its files (`add_bond_form.dart`, `app_en.arb`), so it is built after the last child of #521 has landed. Shared are also the records that every feature updates (`docs/build/feature-order.json`, the traceability matrix, `CHANGELOG.md`): the later branch brings itself up to date before it lands.

### Risks

1. **A danger that does not show.** A wrong choice between websites could hide a low grade. Repaired by one simple choice, the lowest grade (AC-6 (5)), two rules for one agency (AC-6 (3)) and a general test on random answers over up to three Fetches (TC-92).
2. **Bonds of the old app.** Their facts carry the source `oldApp`. The first Fetch writes the differences of the facts as history; the rating of the old app stays as a sentence and shows until a website speaks of its agency.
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
| Adds an optional field to an answer | yes: `olderFacts` beside `staleData`, and `agencyName` in `agencyRatings`, whose limit rises from 6 to 20 |
| Changes a field's type or meaning | yes, in words: `lookupIsin` stores facts, and `staleData` gets a second case |
| Alters status codes, error shapes or event behaviour | no |

Result: not breaking for the one client. The app ships in the same APK as the engine, and it ignores no field it reads today. The contract gets a new MINOR version with a changelog line.

### Parallel window

Not applicable — no field goes away, and engine and app are always the same version.

### Data migration

| Point | Answer |
|---|---|
| What it does | version 3: rebuilds `bond_instrument`; makes `instrument_rating` and fills it from the old columns; adds columns to `source_snapshot`; adds `own_values` to `bond_position` and changes its trigger B7 (FEAT-242); makes the view `v_bond_fact`; adds `bond_position.broker_key` and changes the two triggers of rule B1 and the view `v_bond_position` |
| Reversible | no, forward only (ADR-0005); the copy `bonds.before-v3.db` is the way back for 30 days |
| How long the copy stays | 30 days, like every copy of an update; then the next start of a healthy database deletes it (XC-15, DBC-49). `legacy-bonds.db` stays, and uninstalling the app removes all of them. Before that only a second upgrade from an older version, for example after the copy was put back as `bonds.db`, replaces the copy of the same name: the new copy is written under another name, checked, and only then takes the place of the old one, so a full disk or a closed app always leaves a good copy. |
| What the copy means for privacy | for 30 days it can hold bonds that the owner removes, although DBC-22 says that no trace is kept. It lies in the private folder of the app, beside `bonds.db`. Android copies nothing of the app to a cloud or a new phone (`allowBackup` is false and `data_extraction_rules.xml` excludes every folder). The Drive backup holds one snapshot of `bonds.db` only (`design/db/operations/backup-and-restore.json`); it is not built yet, so its own feature has to test this. |
| Free space needed | 3 times the size of the file with its write-ahead log: the copy, the write-ahead log of the rebuild and the growth. The file is at most 48.6 MB after 10 years (12.2 MB without the rating sentences), so at most 146 MB. The engine checks it before the copy; with less, nothing starts and nothing is changed. The fault screen then shows `Phone storage is full — free some space and try again.` This sentence is new in the app; today the screen has only "The app could not start. Tap Try again." |
| Existing rows | every row and value stays; new marks start with 0; a bond with a rating gets one row in the new table |
| Run on production-size data | 500 bonds and 10,000 payments, and a copy of a 12-month database (`design/db/migration-plan.json`) |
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
| Stored-data volume | about 36 rating rows for each bond at the start and 180 after 10 years, 404 bytes each; 500 bonds: 90,000 rows or 36.4 MB (estimate) | accept |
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
| Rollback path | roll forward with a new APK; the copy of version 2 keeps the data for 30 days |
| Flag removal date | not applicable — no flag |
| Rollout stages | not applicable — installed by hand from GitHub Releases |
| Kill switch tested | not applicable — no flag |
| Store review lead time | not applicable — no store |
| User communication | one release-note line: "The app now keeps what the websites say about a bond and marks old data." |
| Support briefed | the Developer is the only support |
| Localised before launch | English only |
| Sunset plan | not applicable — stays |

## 13. Approval and version history

- **Outline approval:** PROVISIONAL — the answers of the Developer and the review of t2cx, 2026-12-26; final signature at step 6.2.
- **Approval of the whole spec:** PROVISIONAL by Claude for the Developer on the word of t2cx, 2026-12-26, with the conditions of the lock record; version 0.5.2 was audited by AGY (E42) and version 0.5.3 too (E43); version 0.5.4 is with AGY (E44); version 0.5.5 adds only the sentence on a second upgrade and TC-76; version 0.6.0 was audited by AGY (E48); version 0.7.0 was audited by AGY (E50; repairs E51 and E52, pass); audit E53 found one REAL in the reader of a grade (AGY), audit E54 none in the rest (three Kimi); the page of the new reader was audited in E55 (AGY: 7 REAL, all decided and brought in) and E56 (two Kimi: 0 REAL); its code is not audited yet.
- **Readiness:** ready — the change requests CR-031 (schema, DBC-29, DBC-41), CR-041 (DBC-15, DBC-32, DBC-49) and CR-API-24 (contract) stand in the same commit.
- **Version history:**
  19. 0.8.1 · 2026-12-29 · status In review and the results of the run on GitHub; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-237-v0.8.1.json`.
  18. 0.8.0 · 2026-12-28 · TalkBack is retired by the Developer (the owner is the only user and does not use it): XC-11 (1); touch size, contrast and large letters stay; no number is deleted; lock record `docs/planning/locks/FEAT-237-v0.8.0.json`.
  17. 0.7.6 · 2026-12-28 · the lines of §4 name markChangesSeen (FE-D-51, FEAT-047); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-237-v0.7.6.json`.
  1. 0.7.5 · 2026-12-27 · the list of operations in §4: getLiquidity leaves the line of bond_position, a duplicate key of the contract had put it under Load More (FEAT-044); no criterion and no test case changes; lock record `docs/planning/locks/FEAT-237-v0.7.5.json`.
  1. 0.7.4 · 2026-12-27 · phone walk 15: all names of an agency without a code are one agency (Brickwork, Infomerics); a blank before the sign of a grade is no doubt where nothing else can be meant ("AA +" is AA+); a rating stored without a grade gets it at the next Fetch, without a late alert; TC-84, TC-89; lock record `docs/planning/locks/FEAT-237-v0.7.4.json`.
  2. 0.7.2 · 2026-12-27 · the dependency lines of §4 follow the Watchlist page (FEAT-243 is new); an old text with a blank before its ending gets its grade (audit E59); of two or more unnamed ratings in one answer the weakest low one shows, AC-6 (3) and TC-88 (audit E60); nothing else changed; lock record `docs/planning/locks/FEAT-237-v0.7.2.json`.
  3. 0.7.1 · 2026-12-27 · FEAT-240 names its own operations, and own values have the number FEAT-242: only this number and the dependency table of §4 change; no criterion and no test case changes; lock record `docs/planning/locks/FEAT-237-v0.7.1.json`.
  4. 0.7.0 · 2026-12-26 · audit E48 (AGY: 1 REAL, 6 MINOR): the headline is the lowest rating of the last two years (FE-D-18, FE-D-30), so the choice by official websites and the known limit go; inside one agency "(CE)" and "(SO)" go before the plain spelling; a text with two readings has no grade, except that of readings of BB+ or lower the lowest one counts ("BB - Stable" is BB-); a rating of BB+ or lower older than two years stays in `agencyRatings`; the upgrade takes tabs and hard spaces off and copies the text; the engine reads it at each load with the one reader of the app (audit E50); two sentences that differ only in their words have one order. Two rules of the Developer: Only What the Owner Keeps (FR-019, XC-14) and the safety copy lives 30 days (FR-020, XC-15), after audit E49 (AGY; Kimi on remains, keeping, time and crash) and audit E50 (AGY: 3 REAL, 9 MINOR); E51 passed; then all unused bonds in one transaction, one by one only after a fault (order of t2cx; E52 passed). Walk 10: a grade glued to the word of its agency ("CrisilAAA") is read, TC-108; TC-33 passed. Audit E53 (AGY: 1 REAL): the reader of a grade is written new from one table (§11; page audited in E55 and E56): no sign is dropped, a low rating later in the text counts, "D+" is D. Audit E54 (three Kimi: 0 REAL): a Fetch that cannot be stored cleans up too (TC-98); §11 names the changes of the contract and of the form. TC-94 to TC-108 added, 85 test cases. Lock record `docs/planning/locks/FEAT-237-v0.7.0.json`.
  5. 0.6.0 · 2026-12-26 · the table holds every rating sentence of every website and nothing is deleted; the shown rating is worked out from it (audits E44 to E47, decisions of t2cx). FR-006, FR-007, FR-014, FR-017, XC-12 and the rules S1 to S12 go to FEAT-240 and issue 525, with the cases that tested them; their numbers are not used again. AC-6 has a new meaning, "Which rating shows", because the criteria are numbered without a gap. FR-003, FR-005, FR-015, AC-3, AC-5, AC-8 and XC-4 have new words; TC-77 to TC-93 added, 70 test cases. Lock record `docs/planning/locks/FEAT-237-v0.6.0.json`.
  6. 0.5.5 · 2026-12-26 · a second upgrade replaces the copy of the same name only by a new, checked one (answer of t2cx); TC-76 added, 76 test cases; no code change. Lock record `docs/planning/locks/FEAT-237-v0.5.5.json`.
  7. 0.5.4 · 2026-12-26 · audit E43 (AGY: 3 REAL, 3 MINOR): the rules of a step stand in one table, S1 to S12, with one sentence for doubt, and the engine is written from it; decisions of t2cx on the three unclear cases; one known limit; TC-65 to TC-75 added, 75 test cases. Lock record `docs/planning/locks/FEAT-237-v0.5.4.json`.
  8. 0.5.3 · 2026-12-26 · audit E42 (AGY: 3 REAL, 6 MINOR) and a random search over the rating steps: the direction stands in the unique key of the rating history; a step and the end after it are two rows; the day of an end is never the day of a step; only the word of a website changes a stored fact; blanks count as not sent; only the websites with a taken company name lose it; TC-55 to TC-64 added, 64 test cases. Lock record `docs/planning/locks/FEAT-237-v0.5.3.json`.
  9. 0.5.2 · 2026-12-26 · the requirement numbers DS-08 to DS-12 and NFR-UX-003; the answer names the older facts (`olderFacts`) and the form shows their labels (order of t2cx); TC-53 and TC-54 added, 54 test cases. The words of the line are the final ones of the Developer (FE-D-23). Lock record `docs/planning/locks/FEAT-237-v0.5.2.json`.
  10. 0.5.1 · 2026-12-26 · audit E37 (AGY): renaming beside an old twin, and cleaning a broker name before it is saved. Also from the first reading by the builder: "Not Found" is a 200, `staleData` counts only shown facts, the sentence of the fault screen for full storage, and the table letters.
  11. 0.5.0 · 2026-12-26 · audit E35 (AGY and Kimi): two steps or two unnamed agencies on one day; the row of an end and the comparison after it; 26 grades; keys without a gap for empty values; the day of the purchase; old history rows; the copy of the old version stays; the free space an upgrade needs. Which of two ratings stays, line by line; `staleData` also for a rating that nobody confirmed. Also three names of one broker (FE-D-19). 18 requirements, 13 cross-cutting criteria, 52 test cases.
  12. 0.4.0 · 2026-12-26 · pass 2: 13 requirements, 8 criteria, 11 cross-cutting criteria, 27 edge cases, 36 test cases; questions 1 and 2 answered; own values stand on the entry and not on the bond; the words of the locked board FE-D-18.
  13. 0.3.0 · 2026-12-26 · FEAT-240 approved by the Developer: the merge never touches an own value; "no end date" is stored; the ratings of all agencies get a table (issue 525), so the size is tier L; question 3 is answered: any step down is Danger, each agency compared with itself; all in one database version 3. Questions 1 and 2 are still open.
  14. 0.2.0 · 2026-12-26 · review 1 (t2cx): values are checked before the choice and the form shows what is stored; a bond never fetched is marked in version 3; a weaker rating of another agency is always seen; questions 4 and 5 accepted; questions 1 to 3 wait for the Developer.
  15. 0.1.0 · 2026-12-26 · first plan: header, §1 and §11 with the tables, the failures, the size and five questions. Pass 2 waits for the outline approval.
  16. 0.7.3 · 2026-12-27 · the dependency lines and the table of §4 follow the final Watchlist page (FEAT-244 to FEAT-250 are new); no criterion and no test case changes.

### Questions for the outline approval

| No. | Question | Answer |
|---|---|---|
| 1 | When are the facts stored: at Fetch, or only when the owner taps Save? | **Answered by the Developer, 2026-12-26: at Fetch**, as DBC-13 and DBC-32 say. Save then needs no website and works after a restart. It needs the yes to change one sentence of the locked contract (`lookupIsin`: "nothing is saved by this call") and the same words in FEAT-009, where a fact nobody sent shows "—" also for a stored bond; no field is added or removed, and the description of `staleData` gets the case "a fact from an earlier Fetch". A bond that was only looked up stays in the database for good, as DBC-32 said then (replaced on 2026-12-26: it goes 24 hours after its last Fetch, FR-019, XC-14, CR-041). Not recommended: storing through `applyLookup`, which asks all websites a second time. |
| 2 | The database has no place for "Unrated", for the ratings of all agencies, or for "never fetched". One new database version for all three, together with the needs of FEAT-240? | **Answered, 2026-12-26: yes** (t2cx, as a technical point), version 3: the column `is_unrated`, the table `instrument_rating` in place of one differing rating, and `last_fetched_at` can be empty (way A in §11). The same version holds what FEAT-240 needs: `bond_position.own_values` and `has_no_end_date`. Without `is_unrated`, a saved unrated bond reads "Not known" and its red sign is lost. Existing rows keep every value. The schema is locked, so this needs a change request. |
| 3 | When does a lowered rating mean Danger? | **Answered by the Developer, 2026-12-26:** any step down is Danger, in red, in the label itself; the same rating is no issue; a higher one is good; there is no softer level. Planned in §11, "A lowered rating". |
| 4 | Raw answers are kept for one day (DBC-14), but the midnight job (FEAT-231) comes much later. Who clears them until then? | **Accepted in review 1, this feature:** after each stored Fetch it deletes the snapshots of earlier days, in a transaction of its own; since 2026-12-26 also at each start. FEAT-231 later calls the same function. A failure here is logged and does not fail the Fetch. |
| 5 | A better website is silent today and a lower one gives another value. Which one is stored? | **Accepted in review 1, the value of today:** what the owner sees is what is stored, and a new danger is never held back. A fact that nobody sent today keeps its stored value, and the form shows that value. |
