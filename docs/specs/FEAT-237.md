# FEAT-237 Fetch merge

| | |
|---|---|
| Feature | FEAT-237 Fetch merge |
| Spec version | 0.1.0 |
| Status | Draft-outline |
| Template | 1.0.0 |
| User story | As the engine, started by an answered Fetch (trigger `isinEntry`) and later by a Sync (trigger `refreshIcon`), I want to store what the websites said and the winning value of each fact, so that the owner's saved bonds keep their facts, their history and any rating that differs. |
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
| Content hash | 5509a674acec000ca2d75750347ea311afa4d61bd8744eba36ccf20107c75b2a |

## 1. Goal and non-goals

- **Problem:** A Fetch joins the answers of the websites for the screen and then forgets them, so the owner's bond cannot be saved with its facts, a lowered rating leaves no trace, and nothing records which website said what.
- **Goal:** After every Fetch that finds the bond, one database transaction holds the Fetch Run, one Source Snapshot per asked website, the winning value and website of each fact, a history row for each changed fact and the rating that differs; after a failed Fetch the stored facts are unchanged and the failure is recorded.
- **Non-goals:**
  1. Asking the websites and choosing the winner — built in FEAT-009 ISIN lookup + Fetch.
  2. Saving the owner's own entries (broker, amounts, note) and the Watchlist Entry — FEAT-021 Source Note + Save + chips.
  3. The company rule and its message — FEAT-011 Duplicate-ISIN error banner.
  4. The Sync buttons and their routes (`triggerSync`, `refreshWatchlist`, `refreshBondFacts`) — FEAT-047 and FEAT-087 Manual Sync, FEAT-103 Instrument facts + Sync this bond. They call the function built here.
  5. Raising Alerts (`ratingChange`, `fetchFailed`) — FEAT-232 Alert rules, which adds its rows inside the transaction built here.
  6. The midnight job — FEAT-231 Midnight job; it calls the clearing function built here (question 4 in §13).
  7. News of RBI and SEBI, and the next interest date: neither is stored, the tables have no column for them.
  8. Any new screen, or showing stored facts when a Fetch fails.

### What exists and what this feature adds

| Part | State today | FEAT-237 |
|---|---|---|
| 17 website engines, waiting times, pauses | built (`features/sync/gateways/`, `Round` in `features/sync/service.py`) | no change |
| Winner per fact, with its website | built for nine facts and the rating (`rules.merge`) | adds bond name, series, exchange and start date, which the engines read and the merge drops |
| Ratings that differ, ratings that ended | built for the answer on the screen (`differing_ratings`, `without_ended`) | stores them; the merge result also has to name the website that said a rating ended |
| Outcome of each website | known inside `look_up`, then dropped | hands it on to the storing step |
| Comparing with the stored facts | missing | new pure function: stored facts and merged facts in, values to write and history rows out |
| `features/sync/repository.py` | missing | new: every read and write of the six tables |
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
- **Size:** tier M of `sizeTiers` (`tools/sequence/work-order.json`): 1 slice, planned inside the 5 working days, at most 1 contract change set, and no tier L trigger (no new screen, API operation, table, permission, personal data, payment step or security control). Not tier S: questions 1 and 2 change a contract text and the schema. Tier M asks for 4 sections; this file keeps the 13 headings because the lint requires them, and pass 2 stays short. If question 1 is answered with `applyLookup`, a route is built for the first time and the size is set again.

### What is written, when and in which transaction

The websites are asked first, with no transaction open (S5-L2-3.1). Then one `BEGIN IMMEDIATE … COMMIT` writes, in this order:

| Step | Table | What is written |
|---|---|---|
| 1 | `issuer_company` | created on the first Fetch of a company (code = ISIN characters 4 to 7); the name is changed only when it differs after `company_key`, so "Ltd" and "Limited" cause no change |
| 2 | `bond_instrument` | created or changed: the facts, `field_sources` (website of each fact), `dissenting_rating` (the weakest rating of another agency that differs), `last_fetched_at` |
| 3 | `fetch_run` | one finished row: start, end, trigger, outcome, number of websites that answered and that failed |
| 4 | `source_snapshot` | one row for each asked website, also for one that failed, did not know the bond or came too late; the same columns each time (DBC-13) |
| 5 | `instrument_change` | one row for each fact whose stored value changed, with old value, new value and website; none on the first Fetch and none when nothing changed |

`data_source` is only read. The pauses of a website stay in memory, as built. The design note S6-L3-6.9 clears two columns of `data_source` in this transaction, but the CRUD matrix gives this feature only R; this plan follows the matrix.

### What happens on a failure

| Failure | Stored | The owner sees |
|---|---|---|
| One website fails or is late | everything of the others; its snapshot says `error` or `timeout`; the run is `partial` | the facts, as today |
| No website sends a fact that is stored | the stored value stays; a missing answer never erases a fact | the answer of this Fetch, as today |
| A website says that the rating ended | the stored rating is emptied, with a history row | "Not known", as today |
| No website answers | the facts stay; a `failed` run with `fetchFailed` or `rateLimited`; snapshots only when the bond is already stored, because the table needs the bond | the failure message with Try again, as today |
| The bond is not found | a run without error, because the websites answered; no bond and no snapshot | "Not Found", as today |
| The database refuses one value (a check, or the company-name rule B1) | that value is left out and the stored one stays; the log says `data_rejected` with website and rule, without the value | the facts |
| The transaction fails (disk full, file busy for 5 s) | nothing of it: all or nothing, so the bonds of the owner stay as they were; a second short transaction tries to write a `failed` run, and the log says it in every case | the "App error" message (500), never "Found" |
| The app is closed during a Fetch | nothing; no run stays `running`, because the row is written only when it is finished | the form, empty of facts |

No step deletes or changes `bond_position`, `watchlist_entry`, `holding`, `monthly_payment` or `goal`.

### What the next features need from it

| Feature | Needs | From this feature |
|---|---|---|
| FEAT-021 Source Note + Save + chips | the stored bond of the ISIN, to link the Bond Position to it in its own transaction | the `bond_instrument` row, the shared transaction helper and a function that creates a bond with only its ISIN when the Fetch failed (AF-02). `last_fetched_at` cannot be empty in the schema: FEAT-021 has to settle how a bond that was never fetched is marked |
| FEAT-011 Duplicate-ISIN error banner | the issuer code and the company name, for both ways of DBC-03 | the `issuer_company` row; a company that was only looked up blocks nothing, because no Bond Position exists |
| FEAT-022 Company-first merged card | company, rating, agency, coupon, maturity, secured, "Unrated" | the `bond_instrument` row; "Unrated" needs question 2 |

**Shared with the Add Bond form work (#521):** no app file, no table and no contract field. Its five children change the form in Flutter and save nothing until FEAT-021. Shared are only the records that every feature updates (`docs/build/feature-order.json`, the traceability matrix, `CHANGELOG.md`): the later branch brings itself up to date before it lands.

### Risks

1. **A false or a hidden "Rating lowered".** DBC-29 turns a holding to Danger when the newest rating change is a downgrade. A website that is silent for one day can change the agency that is shown (question 3).
2. **Bonds of the old app.** Their facts carry the source `oldApp`. The first Fetch writes the differences as history; a rating that is weaker today than in the old app counts under the same rule as any other.
3. **Two rules disagree today:** DBC-13 and DBC-32 store every Fetch; the contract text and FEAT-009 say that a lookup saves nothing (question 1).
4. **The sync sign (FEAT-219, FEAT-220)** reads the last Fetch Run. A Fetch in the form would also turn it green or red; `trigger_code` lets those features tell the two apart.

## 12. Impact and launch

*Pass 2 — written in the feature loop after the outline approval in §13.*

## 13. Approval and version history

- **Outline approval:** pending.
- **Version history:** 0.1.0 · 2026-12-26 · first plan: header, §1 and §11 with the tables, the failures, the size and five questions. Pass 2 waits for the outline approval.

### Questions for the outline approval

| No. | Question | Recommendation |
|---|---|---|
| 1 | When are the facts stored: at Fetch, or only when the owner taps Save? | **At Fetch**, as DBC-13 and DBC-32 say. Save then needs no website and works after a restart. It needs the yes to change one sentence of the locked contract (`lookupIsin`: "nothing is saved by this call") and the same words in FEAT-009; no field changes. A bond that was only looked up stays in the database for good, as DBC-32 says. Not recommended: storing through `applyLookup`, which asks all websites a second time. |
| 2 | The database has no place for "Unrated" and none for the agency of the differing rating. Add two columns to `bond_instrument`? | **Yes**, in a new database version 3: `is_unrated` and `dissenting_agency`. Without the first, a saved unrated bond reads "Not known" and its red sign is lost. Existing rows stay as they are, with both columns empty. The schema is locked, so this needs a change request. |
| 3 | Is it a downgrade when the new, weaker rating comes from another agency? | **Only when the new rating is BB+ or lower.** Within one agency every weaker rating is a downgrade. For the rest the history row is written without a direction, so a change from one good rating to another agency's good rating never turns a holding to Danger. |
| 4 | Raw answers are kept for one day (DBC-14), but the midnight job (FEAT-231) comes much later. Who clears them until then? | **This feature:** after each stored Fetch it deletes the snapshots of earlier days, in a transaction of its own. FEAT-231 later calls the same function. A failure here is logged and does not fail the Fetch. |
| 5 | A better website is silent today and a lower one gives another value. Which one is stored? | **The value the form shows today.** What the owner sees is what is stored, and a new danger is never held back. A fact that nobody sent today keeps its stored value. |
