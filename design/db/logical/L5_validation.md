# L5 — Validate the logical model against screens and the contract (db-claude lane)

- Date: 2026-12-10 · Input: logical v0.3.0 + L4 locked (commit 03352005) · Status: **COMPLETE 2026-12-10** (developer approved G1–G4 and R2; logical ERD v0.4.0, 175 columns, checker 0 errors)
- Method: Connolly & Begg Step 2.3 ("check the model supports the user transactions") + CRUD matrix (DAMA-DMBOK2 data-to-process mapping).
- Sources checked:
  - all 50 operations in the signed contract `contracts/openapi.yaml` (v0.2.9), including their request and response fields;
  - the locked front-end boards `design/frontend/stitch/confirmed/watchlist|portfolio/*_all_sections.html`;
  - the page requirements (WL-, PF-, DB-, GL-, AL-, ST-, AB-);
  - `docs/planning/db_claude_core_rules_psrs_20261209.json` (DBC-xx).
- Question asked for every operation: **does every field it sends have a column to land in, and does every field it returns come from a column or from a backend calculation?**

## 1. Result in one line

All 58 operations are covered. The checks found:
- **4 storage gaps (G1–G4)**: small column changes, no new tables.
- **2 rule clarifications (R1–R2)**.
- **4 contract notes (C1–C4)**: no database change; recorded for the contract owner.

## 2. Operation coverage (50 / 50)

C = create · R = read · U = update · D = delete · calc = computed by the backend, not stored (DBC-31)

| Area | Operations | Tables touched | Result |
|---|---|---|---|
| Dashboard | getDashboard | R holding, monthly_payment, bond_instrument, alert · calc counts/KPIs/status | OK |
| Watchlist add | lookupIsin, applyLookup | R bond_instrument, issuer_company, bond_position (duplicate + existing broker) · C/U via fetch merge | **G1** (credit day) |
| | createBond | C issuer_company?, bond_instrument?, bond_position, watchlist_entry, change_log | **G2, G3** · C3, C4 |
| Watchlist read | getBonds, getBond, getWatchMonths | R position + subtypes + instrument · calc status, tenure, value per unit, months | OK |
| Watchlist edit | updateBond | U bond_position (fill-once only, DBC-24) + C change_log | C3 |
| Remove | deleteWatchBond, removeInvalidBond | D change_log → watchlist_entry → bond_position (B6, no trace) | OK |
| History | getBondHistory | R change_log + instrument_change (`source` = actor / data_source) | OK |
| Move | moveBond | C holding, monthly_payment schedule rows · U watchlist_entry.moved_at, bond_position.goal_id (fill-once), limit override · C change_log | **G1** · C2 |
| Facts | getBondFacts, browseFacts | R bond_instrument · browse NSDL list is v1.1 (WL-D8) | OK |
| Fetch | refreshBondFacts, refreshWatchlist, triggerSync, getSyncState, autoFetchSync | C fetch_run, source_snapshot · U bond_instrument · C instrument_change · R last fetch_run | OK (auto = coming soon) |
| Listing | setListingStatus | would U bond_instrument.listing_status | **C1** (unused) |
| Payments | getPayments, createPayment, updatePayment | R/U monthly_payment (fills the pre-generated month row) · calc gross, interest, tdsApplied, suggestion | **R1, R2** |
| Portfolio views | getBondDetail, getCashflowMatrix, getPayoutSchedule | R holding, monthly_payment, bond_instrument, alert · calc returns, XIRR, cells | OK |
| Goals | getGoals, createGoal, getGoalDetail, updateGoal, archiveGoal | C/R/U goal (archive = goal_status) · R linked positions · calc target, months, health | OK |
| Alerts | getAlerts, getAlert, dismissAlert, markAllAlertsRead | R/U alert (is_read, dismissed_at) | OK |
| | clearAlerts | "rows kept, cleared-through timestamp advances" | **G4** |
| Search | searchEntities | R position, instrument, goal · calc | OK |
| Settings | getPrefs, updatePrefs, autoFetchConsent, testEmailAlert | R/U app_settings · last sync from fetch_run | C2 (limit field) |
| About | getAbout, checkUpdates, dismissUpdate | R/U update_check · version/licence are constants | OK |
| Gmail | startGmailConnect, oauthCallback, disconnectGmail | none: tokens live in the Android Keystore (SEC-15), never in the database | OK |
| Google Drive backup | startDriveConnect, disconnectDrive, listBackups, createBackup, restoreBackup, setExtraLock, removeExtraLock, checkExtraLock | R/U app_settings (is_drive_connected, last_backup_at, snapshot_status, last_backup_schema_version, last_backup_hash_algorithm) · restore replaces the whole file while no bond and no goal exists · token and backup key live in the Android Keystore | OK |
| Feedback | sendFeedback, retryFeedback | C/U feedback_outbox | OK |
| Health | getHealth | none | OK |

## 3. CRUD matrix: every table has an owner

| Table | Created by | Updated by | Deleted by |
|---|---|---|---|
| issuer_company | createBond (issuer code from ISIN, works offline) / fetch merge | fetch merge (name, normalised name) | the clean-up, with its last bond (DBC-32, CR-041) |
| data_source | install seed (reference data) | — | never |
| bond_instrument | createBond (bare ISIN when fetch fails, AF-02) / fetch merge | fetch merge only (facts, dissenting_rating) | the clean-up: when nobody holds or watches it (DBC-32, CR-041); refused while in use |
| instrument_change | fetch merge | never (B11) | the clean-up, only with its bond (B11, DBC-32) |
| goal | createGoal | updateGoal, archiveGoal | never (hard delete deferred, Q-DELETE) |
| bond_position | createBond | updateBond (fill-once), moveBond (goal, override) | Remove (B6) |
| watchlist_entry | createBond | moveBond (moved_at) | Remove (B6) |
| holding | moveBond | never (fill-once fields only) | never (B5) |
| monthly_payment | moveBond (schedule rows); createPayment inserts only when no row exists for that month (off-cycle Early exit) | createPayment fills the existing month row; updatePayment fills empty fields (fill-once) | **R2**: unrecorded rows after a final exit |
| change_log | every position action | never | only with its position (B6) |
| alert | backend rules (payout due or missed, rating, maturity, fetch) | dismissAlert, markAllAlertsRead | retention purge (notification_retention_days) |
| source_snapshot | fetch | never | midnight clear (rows older than today) |
| fetch_run | fetch / sync | fetch end | never (kept for last-synced time and failure state; L6) |
| job_run | midnight job | job end | never |
| app_settings | install (single row) | updatePrefs | never |
| feedback_outbox | sendFeedback | retryFeedback | after successful send |
| update_check | install / checkUpdates | checkUpdates, dismissUpdate | never |

No orphan table (each one is created and read by something). No operation needs a table that does not exist.

## 4. Gaps found (database changes)

| # | Gap | Evidence | Proposed change |
|---|---|---|---|
| G1 | **Official interest credit day has no column.** The Add form shows *Interest Credit Day: auto, read-only*. The Move form has its own optional credit day. | WL-C8 ("never user-entered; the separate Move credit-day stays a Move-form field"); lookup.creditDay (nullable, auto); moveBond.creditDay (optional); the locked Move form shows 4 inputs | Add `bond_instrument.credit_day` (count, empty if the website doesn't publish it) and `source_snapshot.credit_day`. Make `holding.credit_day` **optional**: the backend uses the holding's own value if entered, else the official one. |
| G2 | **Planned Quantity has no column.** | WL-C11 (Target Invested + Planned Quantity), WL-C12 (value per unit = target ÷ quantity), createBond.qty | Add `bond_position.planned_quantity` (count, optional). Value per unit stays calculated. |
| G3 | **Target Invested is forced to be required, but the contract and screen make it optional.** | createBond requires only `isin` + `watchState`; WL-C11 says the field "starts empty" | Make `bond_position.planned_amount_minor` **optional**. It can be filled once later through *Edit target* (DBC-24). |
| G4 | **"Clear all alerts" has nowhere to store its marker.** | clearAlerts: "rows kept, cleared-through timestamp advances" | Add `app_settings.alerts_cleared_at` (instant, optional). The feed hides alerts raised before it; the rows are kept until the retention purge. |

## 5. Rule clarifications

| # | Rule | Why |
|---|---|---|
| R1 | **Final exit = a payment row whose type is Maturity redemption or Early exit AND that has been recorded** (`recorded_at` set). | Schedule rows are created at Move (DBC-16). The last one already carries the *expected* type "Maturity redemption", so the B1/DBC-02 check must look at recorded rows only. |
| R2 | **On Early exit, the remaining unrecorded schedule rows after the exit month are deleted** in the same transaction. | They will never be paid. If they stay, the backend would show them as Due/Danger. Recorded rows are never deleted. |

## 6. Contract notes (no database change; for the contract owner)

| # | Note |
|---|---|
| C1 | `setListingStatus` lets the user change listing status, but DBC-28 makes listing status an official, read-only scraped fact, and no locked screen uses it. Mark it unused in MVP. |
| C2 | The company limit (DBC-04) has no `prefs` field, and the Move override (DBC-06/07) has no `moveBond` fields. Both need front-end design first; they are already in the requirements `front_end_design_needed` list. |
| C3 | `createBond` / `updateBond` accept official facts (coupon, rating, etc.). The backend ignores client values for official facts (DBC-28) and accepts only fill-once user fields (DBC-24). |
| C4 | `createBond` says "same ISIN under a different broker allowed (WL-D6)". That is v1.1, parked as DBC-H4; MVP blocks it through DBC-01. |

Not needing storage now (v1.1 / coming soon): Browse NSDL list (WL-D8), Default History (WL-C9), multi-broker compare (WL-D6), Link to Goal at Move is v1.1 (WL-E2) but `goal_id` already exists.

## 7. Developer decisions (approved 2026-12-10: "fix and update")

1. **G1–G4 applied** in DrawDB (MCP), then exported to `design/db/erd/logical_erd.json` v0.4.0 (171 → 175 columns):
   - `bond_instrument.credit_day` + `source_snapshot.credit_day` added;
   - `holding.credit_day` made optional;
   - `bond_position.planned_quantity` added;
   - `bond_position.planned_amount_minor` made optional;
   - `app_settings.alerts_cleared_at` added.
2. **R1 + R2 accepted.** Recorded as L4 rules B15/B16 and requirements DBC-37/DBC-38. G1–G4 are recorded as DBC-34..36.
3. Contract notes C1–C4 added to the requirements `contract_flags`.
4. Checker (`check_levels.py logical --against conceptual`): 0 errors.

## 8. L6 audit corrections (2026-12-10)

The CRUD matrix above was corrected after the dual audit:
- `fetch_run` is now kept;
- `createPayment` either fills the month's row or inserts a row;
- Save creates bare `issuer_company` / `bond_instrument` rows when a fetch fails.

The contract `updatedAt` fields are served by the Physical technical columns `created_at` / `updated_at`. Details are in L4 §8.

## 9. Logical table list (checklist S7-2.6; logical v0.6.0)

Owner of every table's data: Developer (data owner). Writer = who creates rows (§3).

| # | Table | Purpose (one line) | Source Conceptual entity | Writer |
|---|---|---|---|---|
| 1 | data_source | one of the 17 websites bond facts come from, with its priority | Data Source | install seed |
| 2 | app_settings | the owner's preferences for this install (single row) | — System area (app-owned, Logical 2.16) | install, updatePrefs |
| 3 | update_check | the last app-release check (single row) | — System area | install, checkUpdates |
| 4 | issuer_company | one bond issuer (NSDL issuer code + name) | Issuer Company | createBond, fetch merge |
| 5 | bond_instrument | the merged official facts of one ISIN | Bond Instrument | createBond (bare), fetch merge |
| 6 | goal | one savings goal (monthly amount over a date window) | Goal | createGoal |
| 7 | bond_position | one saved bond the owner tracks (supertype) | Bond Position | createBond |
| 8 | watchlist_entry | the watching phase of a position | Watchlist Entry (subtype) | createBond |
| 9 | holding | the bought phase of a position (one purchase) | Holding (subtype) | moveBond |
| 10 | monthly_payment | one payout month of a holding (scheduled or recorded) | Monthly Payment | moveBond, createPayment |
| 11 | alert | one raised notification | Alert | engine alert rules |
| 12 | fetch_run | one manual fetch attempt | — System area | fetch |
| 13 | feedback_outbox | one feedback message waiting to be sent | — System area | sendFeedback |
| 14 | source_snapshot | one source's raw answer for one ISIN in one fetch | junction "Bond Instrument is supplied by Data Source" | fetch |
| 15 | job_run | one midnight job run per type per date | — System area | midnight job |
| 16 | change_log | one user action on a position, with old/new value | Change Log | every position action |
| 17 | instrument_change | one change of an official fact | Instrument Change | fetch merge |

## 10. Logical model validation walks (checklist S7-9.1 … 9.6, 10.1, 10.3)

**Sample data (9.1).** The spec examples and ≥ 3 edge rows per entity of `tests/integration/test_p8_examples.py` were loaded against tables that carry exactly this model's keys, links and rules (Physical adds only types, indexes and triggers); all load and all bad rows are refused. Result: 0 key, link or rule gaps.

**Query join paths Q1–Q12 (9.2)** (`inputs/inputs_baseline.md` §7) — every path follows declared links only:

| Q | Path through the model | Ok |
|---|---|---|
| Q1 | issuer_company (issuer code / normalised_name) → bond_instrument → bond_position (active) | yes |
| Q2 | monthly_payment (payout_month in the year) → holding → bond_position → bond_instrument | yes |
| Q3 | monthly_payment (recorded_at empty, month ≥ from) → holding → bond_position → bond_instrument | yes |
| Q4 | monthly_payment (recorded) grouped by payout_month | yes |
| Q5 | monthly_payment by holding_id | yes |
| Q6 | alert (not dismissed, raised after app_settings.alerts_cleared_at) | yes |
| Q7 | alert (raised before the retention date) — delete | yes |
| Q8 | change_log by bond_position_id + instrument_change by its bond_instrument_id | yes |
| Q9 | bond_instrument by isin (UNIQUE) | yes |
| Q10 | fetch_run latest by started_at (UNIQUE) | yes |
| Q11 | bond_position by goal_id → goal | yes |
| Q12 | bond_position ⋈ watchlist_entry (moved_at empty) | yes |

**CRUD walk (9.3).** All 232 rows of `design/db/coverage/crud-matrix.csv` (226 features + 6 system/contract rows) were walked against this model by `gen_coverage.py` (each C/R/U/D names an existing table; every table has a creator and a reader). Result: 0 unknown tables, 0 orphan tables; `role-access.csv` is built from the same matrix.

**Delete paths (9.4)** — every D in the CRUD matrix against `entities.csv` deletion types:

| Table | Deleted by | Children handled | Ok |
|---|---|---|---|
| bond_position, watchlist_entry, change_log | Remove (B6), one transaction, children first | holding blocks it (Restrict, B5) | yes |
| monthly_payment | early-exit clean-up of later unrecorded rows (B16) | none | yes |
| alert | retention purge | none | yes |
| source_snapshot | midnight clear | none | yes |
| feedback_outbox | after a successful send | none | yes |
| all others | never (triggers or no path) | — | yes |

**Insert order per create unit (9.5)** — the 14 links form a cycle-free graph, so each unit inserts parents first:

| Unit | Insert order |
|---|---|
| install | data_source → app_settings → update_check |
| createBond | issuer_company → bond_instrument → bond_position → watchlist_entry → change_log |
| moveBond | holding → monthly_payment (schedule) → update watchlist_entry.moved_at → change_log |
| fetch | fetch_run → source_snapshot → update bond_instrument / issuer_company → instrument_change → alert |
| createGoal / createPayment | goal / monthly_payment (+ change_log) |
| sendFeedback · midnight job | feedback_outbox · job_run |

**One global model (10.1).** N/A — a single global logical model was built from the one Conceptual model; there were no local or per-team models to merge.

**Growth check, 12 months and v1.1 (10.3):**

| Coming feature | Model impact | Risk | Owner |
|---|---|---|---|
| DBC-H1 re-buy (top-up) of the same ISIN | `holding` key = `bond_position_id` (1:1) must become its own id + purchase number, or a new `purchase` child table | key change on holding and its payment link — medium | Developer (v1.1) |
| DBC-H2 approval-based watchlist expiry | new expiry columns on `watchlist_entry` + a job | low (additive) | Developer (v1.1) |
| DBC-H3 auto-fetch | uses `app_settings.is_auto_fetch_on` + `fetch_run.trigger_code` (already in the model) | low | Developer (v1.1) |
| DBC-H4 multi-broker | `bond_position.broker_name` → a broker reference table | low–medium (additive, then backfill) | Developer (v1.1) |
| 12-month volume (`entities.csv`) | ≤ 2,000 change_log, ≤ 540 alerts, ≤ 300 payments | none: single-device SQLite | — |

## 11. Held back for Physical (checklist S7-11.23)

| Item | Physical group | Where it was done |
|---|---|---|
| engine types (TEXT / INTEGER, STRICT), money in paise, instants in epoch ms | Physical types (S8) | `physical/P1_base_tables.md`, `physical_erd.json` |
| indexes for Q1–Q12 | Physical indexes (S8) | `physical/P3_indexes.md` |
| triggers for B1, B2, B4–B7, B11, B15, B16 | Physical rules (S8) | `physical/P2_constraints_triggers.md`, `schema.sql` |
| generated column `normalised_name` | Physical (S8) | `physical_erd.json` |
| views `v_bond_position`, `v_payment` | Physical derived data (S8) | `physical/P4_derived_data_views.md` |
| storage, encryption, pragmas | Physical storage (S8) | `physical/P5_storage_security.md` |
| defaults computed by the database (`created_at` / `updated_at` epoch ms) | Physical (S8) | `physical_erd.json` |
