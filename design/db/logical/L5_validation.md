# L5 — Validate the logical model against screens and the contract (db-claude lane)

- Date: 2026-12-10 · Input: logical v0.3.0 + L4 locked (commit 03352005) · Status: **COMPLETE 2026-12-10** (developer approved G1–G4 and R2; logical ERD v0.4.0, 175 columns, checker 0 errors)
- Method: Connolly & Begg Step 2.3 ("check the model supports the user transactions") + CRUD matrix (DAMA-DMBOK2 data-to-process mapping).
- Sources checked:
  - all 50 operations in the signed contract `contracts/openapi.yaml` (v0.2.9), including their request and response fields;
  - the locked front-end boards `frontend/confirmed/watchlist|portfolio/*_all_sections.html`;
  - the page requirements (WL-, PF-, DB-, GL-, AL-, ST-, AB-);
  - `docs/requirements/db_claude_core_rules_psrs_20261209.json` (DBC-xx).
- Question asked for every operation: **does every field it sends have a column to land in, and does every field it returns come from a column or from a backend calculation?**

## 1. Result in one line

All 50 operations are covered. The checks found:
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
| Facts | getBondFacts, browseFacts | R bond_instrument (security master) · browse NSDL list is v1.1 (WL-D8) | OK |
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
| Feedback | sendFeedback, retryFeedback | C/U feedback_outbox | OK |
| Health | getHealth | none | OK |

## 3. CRUD matrix: every table has an owner

| Table | Created by | Updated by | Deleted by |
|---|---|---|---|
| issuer_company | createBond (issuer code from ISIN, works offline) / fetch merge | fetch merge (name, normalised name) | never |
| data_source | install seed (reference data) | — | never |
| bond_instrument | createBond (bare ISIN when fetch fails, AF-02) / fetch merge | fetch merge only (facts, dissenting_rating) | never (permanent security master) |
| instrument_change | fetch merge | never (B11) | never |
| goal | createGoal | updateGoal, archiveGoal | never (hard delete deferred, Q-DELETE) |
| bond_position | createBond | updateBond (fill-once), moveBond (goal, override) | Remove (B6) |
| watchlist_entry | createBond | moveBond (moved_at) | Remove (B6) |
| holding | moveBond | never (fill-once fields only) | never (B5) |
| monthly_payment | moveBond (schedule rows); createPayment inserts only when no row exists for that month (off-cycle Early exit) | createPayment fills the existing month row; updatePayment fills empty fields (fill-once) | **R2**: unrecorded rows after a final exit |
| change_log | every position action | never | only with its position (B6) |
| alert | backend rules (payout due/delayed, rating, maturity, fetch) | dismissAlert, markAllAlertsRead | retention purge (notification_retention_days) |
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

Not needing storage now (v1.1 / coming soon): Browse NSDL list (WL-D8; `bond_instrument` already works as the security master), Default History (WL-C9), multi-broker compare (WL-D6), Link to Goal at Move is v1.1 (WL-E2) but `goal_id` already exists.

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
