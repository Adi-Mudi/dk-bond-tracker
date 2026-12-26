# FEAT-237 Fetch merge

| | |
|---|---|
| Feature | FEAT-237 Fetch merge |
| Spec version | 0.3.0 |
| Status | Draft-outline |
| Template | 1.0.0 |
| User story | As the engine, started by an answered Fetch (trigger `isinEntry`) and later by a Sync (trigger `refreshIcon`), I want to store what the websites said and the winning value of each fact, so that the owner's saved bonds keep their facts, their history and the rating of every agency. |
| Page and design | Engine (no screen) · `locked back-end design design/backend/service-layer-plan.json (SyncService.trigger_sync)` |
| Contract | none — an engine job; no operation of the contract calls it |
| Tables | `data_source` R, `issuer_company` U, `bond_instrument` U, `fetch_run` U, `source_snapshot` R, `instrument_change` C — `design/db/schema.sql` |
| Glossary terms | Fetch, Fetch Run, Source Snapshot, Data Source, Bond Instrument, Issuer Company, Instrument Change, Mismatch, ISIN |
| NFR | NFR-CAP-002, NFR-REL-001 |
| Security | SEC-01, SEC-09, SEC-16, SEC-18 |
| Interface | none |
| Constraints | DC-001, DC-005, DC-011, DC-023 |
| Priority · Size · Risk class · Release slice | — · — · Normal · v1 |
| Feature flag | no |
| Owner | the Developer |
| Drafted by | AI (Claude, helper Builder 2); the PM checks every section before review |
| Outline approval | pending |
| Reviewer | pending |
| Content hash | 2c3f2d721ccd7534f1f0775dc00c7f5c4cbe665d66120ec64d169b0a172a9af9 |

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

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 3. Edge cases

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 4. Business rules and dependencies

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 5. Paths

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 6. Flow edges

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 7. Roles and data

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 8. Test cases

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 9. Open questions, assumptions and decisions

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 10. Review record

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 11. Four-layer outline

- **Front end:** none — Engine (no screen); the feature has no screen of its own.
- **Contract:** none — an engine job; no operation of the contract calls it.
- **Database:** `data_source` R, `issuer_company` U, `bond_instrument` U, `fetch_run` U, `source_snapshot` R, `instrument_change` C; all existing tables of the locked schema (`design/db/schema.sql`); migration: no.
- **Back end:** engine job `triggerSync (SyncService.trigger_sync)` (`design/backend/async-jobs/async-catalog.json`) → service `` → repositories; no controller and no HTTP route; each write is one transaction (NFR-CAP-002); database CRUD rows SYS-FETCH-MERGE.
- **Privacy:** no PII — none of the feature's tables holds a personal-data column (`design/db/governance/classification.csv`).
- **Security:** SEC-01, SEC-16, SEC-18.
- **Non-functional:** NFR-CAP-002, NFR-REL-001; no stricter per-feature target.
- **Constraints:** DC-001, DC-005, DC-011, DC-023.
- **Domain entities:** Data Source, Issuer Company, Bond Instrument, Fetch Run, Source Snapshot, Instrument Change.
- **Observability:** the job and start-up events of the engine log (`design/backend/errors-logs/errors-detail.json` event catalog); no metrics leave the phone (ADR-OBS-0001).
- **Feature flag:** no.
- **Added by the author:** SEC-09, because `fetch_run.error_detail` and `source_snapshot.error_message` hold only the kind of failure, never an address, a page text or a stack trace.
- **CRUD letters:** the row SYS-FETCH-MERGE describes the update of a bond that is already stored. The first Fetch of a bond also creates rows; those C letters stand in the FEAT-009 row of `design/db/coverage/crud-matrix.csv`. No letter is new.
- **Migration:** the generated line above says "no" because the locked sources know no change yet. With the yes to question 2 it is database version 3.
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
5. **A fact from an earlier Fetch is marked.** The answer sets `staleData`, a field that exists, and the form shows one line: "Not all facts are from today." Without it, an old rating would look confirmed today. The line is new on the form; the Developer sees it at Stop 1.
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

- **Columns:** the bond, the agency, the grade, the date of the rating (can be empty), the website (empty = from the old app), the time it was last seen. Two agencies without a known name ("Other") are told apart by their website, as the engine does today.
- **Which one stays:** a stored rating is replaced only by a later one of the same agency, with the rules the engine has (`replaces`, the weaker of two on one day). An older answer never replaces it. A website that is silent changes nothing, so the shown rating no longer depends on who answered.
- **Which one shows** is worked out when it is read, because the two-year limit depends on today. It is not stored a second time. The rules for the boxes and the line are those of issue 525.
- **`is_unrated`** is true only when a website says so and no agency has a row.
- **The columns of today:** version 3 copies `credit_rating` and `rating_agency` into the new table and then nothing reads them; they are dropped in a later version, as the migration plan asks. The import of the old app writes the new table from then on. A rating from the old app has no date; the first Fetch that finds a rating replaces it, with a history row. `dissenting_rating` was never written and is not used.
- **Raw answers:** one website can name two agencies, but `source_snapshot` has one place. It gets the column `all_ratings` (JSON), which is right for a raw copy that lives one day.
- **History:** `instrument_change` gets the columns `rating_agency` and `rated_on` (the day of the new rating). Its unique key of today (bond, fact, time) refuses the second of two agencies that change in the same Fetch, so ratings get a key of their own: bond, agency and `rated_on`, and the time when the day is not known.
- **The rating audit** (DBC-41, `ratingAudit`) reads "mismatch" from the rows instead of from `dissenting_rating`.

### A lowered rating

Decided by the Developer, 2026-12-26: the same rating is no issue, a higher one is good, and a lower one is Danger, in red, in the label itself, even by the smallest step (AA to AA-). There is no softer level.

1. **Each agency is compared only with its own earlier rating**, in the order of the rating dates. One step down is a `downgrade`, one step up an `upgrade`, at any grade. AA and AA(CE) are the same step, as today; a new outlook is no change. On one day the weaker grade counts.
2. **An agency seen for the first time is no change.** If it is weaker than the others, the amber line names it; BB+ or lower keeps its red risk sign.
3. **A silent website changes nothing.** A rating that another website tells for the same agency is compared in the same way.
4. **A rating that ended is no upgrade.** Its row in `instrument_rating` goes, its history stays, and a Danger stays too. When the agency rates the bond again, the new rating is compared with the last one before the end.
5. **When Danger ends:** only with a later upgrade by the same agency. A confirmed rating (Reaffirm) does not end it. Any step up ends it, also when the rating is then still below the one at the purchase; DBC-29 says "a later upgrade" and nothing more.
6. **Since the purchase** is counted from `rated_on`; without a day, from the day the change was found. So a downgrade from before the purchase that is found later is no Danger, and one from after the purchase counts also when the app finds it late.

**DBC-29 (3) today:** "the newest rating change since the purchase is a downgrade; it ends with a later upgrade". With two agencies this is wrong: an upgrade by CRISIL would end the Danger that CARE caused. **New words, for the change request:** "Danger, reason Rating lowered: for at least one agency, its newest rating change since the purchase is a downgrade; it ends with a later upgrade by the same agency". The same words go to `dangerReason` in the contract and to `definitions.py` of the database design. The states, their order and the reasons stay.

**"Lowered from AA" at the first Fetch, before anything is stored**

- NSE sends older ratings of each agency with their days. In the saved answers one bond has 7 ratings by CRISIL and another goes back to June 2024 by ICRA. `gateways/nse/read.py` keeps only the newest one of each agency and drops the rest.
- **Plan:** the reader also hands on the earlier ratings (new field `earlier_ratings` of `SourceFacts`). One function of `rules.py` puts the ratings of one agency from all websites in the order of their days and finds the newest step. The answer of the lookup gives each agency its `loweredFrom` and the day. This needs no database, so it can be built with issue 525.
- **On the form:** when the shown rating was lowered, the Rating box is red and reads "AA-, lowered from AA". When another agency lowered its rating, the line under the boxes says so in red: "CARE AA- (lowered from AA)". It stays until that agency gives an upgrade.
- **At the first store** the newest step of each agency is written to `instrument_change` with its `rated_on` and the website NSE. So a bond that was bought before its first Fetch gets the right status at once. A step that is stored already is not written again.
- **Limits:** the list of NSE can begin after the earlier grade: one saved bond has the action "Upgrade" by Acuité, and no earlier grade stands in the list. For a downgrade the form then says "lowered" without "from", and the history row has no old value. No saved answer holds a lowered rating, so the word NSE uses for it is not proven; the comparison of the grades does not need the word. NSE did not answer or does not know the bond: the app compares from its own first stored rating on.
- **Tests first:** AA to AA- by one agency; the same with an upgrade by another; a Reaffirm after it; an upgrade after it; an end and a new rating after it; a silent website; a downgrade before the purchase; a list without the earlier grade; short-term grades such as A2+, which are not compared.

### Own values of the owner (FEAT-240)

1. The merge never writes, empties or reads as a website's value the column `own_values` of `bond_instrument`. Its UPDATE names the columns it changes, and `own_values` is not one of them; a test stores own values for all 11 facts, runs a merge with other values and compares the column byte by byte.
2. The merge still updates the website's value beside an own value, so the line "Website: …" is right after each Fetch.
3. `instrument_change` holds only changes of the websites' values. An own value never makes a row there, and `rating_direction` never compares with one.
4. The rule "the form and the database hold the same" is about the websites' values. The answer of the lookup carries the stored own values in a field of their own.
5. The first Fetch of a bond that was saved without one fills the websites' columns and leaves the own values as they are.

### A bond without an end date

An empty `maturity_on` means "not known". The merge also has to store the word of a website that the bond has no end date ("perpetual", or the year 9999, issue 523), in the new column `has_no_end_date`, also in `source_snapshot`. The first website in the fixed order that names a date or says "no end date" wins. Date and sign never stand together. A change from one to the other is one history row of `maturity_on`.

### A bond that was never fetched

FEAT-021 stores a bond with only its ISIN when the Fetch failed (AF-02), but `last_fetched_at` cannot be empty.

| Way | Existing data | Going back | Weak point |
|---|---|---|---|
| **A. The column can be empty;** empty = never fetched | all rows are copied unchanged; version 3 rebuilds `bond_instrument`, as version 2 did, with row counts and links checked | as for every version: forward only. The engine keeps a copy of the file from before the upgrade, and an older app refuses the newer file | SQLite needs the table rebuild: all triggers and views are dropped and made again |
| B. A rule on `field_sources`: empty = never fetched, and `last_fetched_at` holds the time of saving | no change | nothing to undo | the time is untrue; a reader that forgets the rule shows "fetched today" for a bond without facts |
| C. A new column "never fetched" beside the time | rows get the value 0; no rebuild | as A | the untrue time stays, and two columns can disagree |

**Recommendation: A, in the same version 3 as question 2**, so there is one database change and not two. The same version adds the columns `is_unrated`, `has_no_end_date` and `own_values` (FEAT-240), the table `instrument_rating` and the view `v_bond_fact`. An empty time cannot be misread. The contract stays as it is: `getBondFacts` needs a time, so it answers 404 for a bond that was never fetched. Bonds of the old app keep their import time and stay recognisable by their source `oldApp`.

### What happens on a failure

| Failure | Stored | The owner sees |
|---|---|---|
| One website fails or is late | everything of the others; its snapshot says `error` or `timeout`; the run is `partial` | the facts, as today |
| No website sends a fact that is stored | the stored value stays; a missing answer never erases a fact | the stored value, with the line "Not all facts are from today." |
| A website says that a rating ended | the row of that agency is removed, with a history row; the ratings of the other agencies stay | the ratings that are left; "Not known" when none is left, as today |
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
| FEAT-011 Duplicate-ISIN error banner | the issuer code and the company name, for both ways of DBC-03 | the `issuer_company` row; a company that was only looked up blocks nothing, because no Bond Position exists |
| FEAT-022 Company-first merged card | company, rating, agency, coupon, maturity, secured, "Unrated" | the `bond_instrument` row and its rows of `instrument_rating`; "Unrated" needs question 2 |

**Shared with the Add Bond form work (#521):** no table and no contract field. The engine part can be built beside it. The line "Not all facts are from today." touches two of its files (`add_bond_form.dart`, `app_en.arb`), so it is built after the last child of #521 has landed. Shared are also the records that every feature updates (`docs/build/feature-order.json`, the traceability matrix, `CHANGELOG.md`): the later branch brings itself up to date before it lands.

### Risks

1. **A false or a hidden "Rating lowered".** DBC-29 reads the newest rating change of the bond. With several agencies, an upgrade by one would end the Danger that another one caused. Repaired by comparing each agency with itself; DBC-29 needs its new words before the build.
2. **Bonds of the old app.** Their facts carry the source `oldApp`. The first Fetch writes the differences as history; a rating that is weaker today than in the old app counts under the same rule as any other.
3. **Two rules disagree today:** DBC-13 and DBC-32 store every Fetch; the contract text and FEAT-009 say that a lookup saves nothing (question 1).
4. **The table rebuild** touches the table every bond hangs on. It is tested with a file full of data, as version 2 was: equal row counts, no broken link, and a failure in the middle leaves the old file.
5. **The sync sign (FEAT-219, FEAT-220)** reads the last Fetch Run. A Fetch in the form would also turn it green or red; `trigger_code` lets those features tell the two apart.

## 12. Impact and launch

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 13. Approval and version history

- **Outline approval:** pending.
- **Version history:**
  1. 0.3.0 · 2026-12-26 · FEAT-240 approved by the Developer: the merge never touches an own value; "no end date" is stored; the ratings of all agencies get a table (issue 525), so the size is tier L; question 3 is answered: any step down is Danger, each agency compared with itself; all in one database version 3. Questions 1 and 2 are still open.
  2. 0.2.0 · 2026-12-26 · review 1 (t2cx): values are checked before the choice and the form shows what is stored; a bond never fetched is marked in version 3; a weaker rating of another agency is always seen; questions 4 and 5 accepted; questions 1 to 3 wait for the Developer.
  3. 0.1.0 · 2026-12-26 · first plan: header, §1 and §11 with the tables, the failures, the size and five questions. Pass 2 waits for the outline approval.

### Questions for the outline approval

| No. | Question | Recommendation |
|---|---|---|
| 1 | When are the facts stored: at Fetch, or only when the owner taps Save? | **At Fetch**, as DBC-13 and DBC-32 say. Save then needs no website and works after a restart. It needs the yes to change one sentence of the locked contract (`lookupIsin`: "nothing is saved by this call") and the same words in FEAT-009, where a fact nobody sent shows "—" also for a stored bond; no field is added or removed, and the description of `staleData` gets the case "a fact from an earlier Fetch". A bond that was only looked up stays in the database for good, as DBC-32 says. Not recommended: storing through `applyLookup`, which asks all websites a second time. |
| 2 | The database has no place for "Unrated", for the ratings of all agencies, or for "never fetched". One new database version for all three, together with the needs of FEAT-240? | **Yes**, version 3: the column `is_unrated`, the table `instrument_rating` in place of one differing rating, and `last_fetched_at` can be empty (way A in §11). The same version holds what the Developer approved for FEAT-240: `own_values` and `has_no_end_date`. Without `is_unrated`, a saved unrated bond reads "Not known" and its red sign is lost. Existing rows keep every value. The schema is locked, so this needs a change request. |
| 3 | When does a lowered rating mean Danger? | **Answered by the Developer, 2026-12-26:** any step down is Danger, in red, in the label itself; the same rating is no issue; a higher one is good; there is no softer level. Planned in §11, "A lowered rating". |
| 4 | Raw answers are kept for one day (DBC-14), but the midnight job (FEAT-231) comes much later. Who clears them until then? | **Accepted in review 1, this feature:** after each stored Fetch it deletes the snapshots of earlier days, in a transaction of its own. FEAT-231 later calls the same function. A failure here is logged and does not fail the Fetch. |
| 5 | A better website is silent today and a lower one gives another value. Which one is stored? | **Accepted in review 1, the value of today:** what the owner sees is what is stored, and a new danger is never held back. A fact that nobody sent today keeps its stored value, and the form shows that value. |
