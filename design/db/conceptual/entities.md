# Conceptual Entity Definition list — DK Bond Tracker (CDM v1.0.3)

- Diagram: `design/db/erd/conceptual_erd.json` (DrawDB, conceptual stage `v1.0.3`, 2026-12-09)
- Owner of every entity: DK Bond Tracker — single-owner local Android app (no team split, no tenant split)
- Data categories: reference · foundation · master · transaction · link · history (DAMA-DMBOK2)
- States are the business states named in the requirements truth; value lists come from the contract enums.

## 1. Bond

- Purpose: This stores a bond tracked by the user — initially as a watchlist candidate (`watching`) and permanently as a portfolio holding (`holding`) on the same row after Move to Portfolio.
- Owner / bounded context: Watchlist + Portfolio (Watchlist owns candidate tracking and multi-broker comparison; Portfolio owns held positions, monthly payouts, and early exits).
- Data category: master.
- Identity rule: one row per `(ISIN, broker)` among active entries across both states (`WL-C4`, `WL-D6`); the bond's internal identity never changes at Move (`watching -> holding`).
- Lifecycle states: `watch state` {`watching` -> `holding` strictly one-way; `holding -> watching` demotion is RETIRED with no reverse path}; `holding status` {On-going, Maturing, Matured, Settled, Danger, Delayed} (valid only while `holding`); `listing status` {listed, unlisted, unknown}.
- Removal asymmetry (`INV-DEL`): `watching` rows are removable via guarded remove (type full ISIN + 2s hold, `WL-F1..F4`) and N-day auto-delete (`WL-X7`, `watchlistAutoDeleteDays`). `holding` rows are **PERMANENT** — no delete path exists anywhere; position exit happens only via `PaymentLedgerEntry` `earlyExit` or `maturityRedemption` (`PF-E9`) with the `Bond` row retained. Move `watching -> holding` MUST append a `BondChangeHistory` row (`changed field = watch state`, `from = watching`, `to = holding`, `change source = user`).

## 2. BondMaster

- Purpose: This stores the externally supplied instrument facts for one ISIN.
- Owner / bounded context: Portfolio — external reference feed (NSDL/CDSL/BSE/CRISIL/NSE bhavcopy).
- Data category: reference.
- Identity rule: one row per ISIN — the depository identifier tells two instances apart; the row is never user-edited (IF-EXT-001, AF-12).
- Liquidity grade (`LIQ-01..LIQ-04`): carries `liquidity grade` (`LIQUID` >= 15 traded days, `ACTIVE` 5–14, `THIN` 1–4, `NO TRADES` 0 over the latest 30 NSE sessions; separate liquidity danger indicator at <= 2 days or 60 days without trade). Shown beside position status and never overwrites `Bond` lifecycle status (`LIQ-03`).
- Lifecycle states: none — read-only cache; freshness is carried by `fetched at`, not by a state.

## 3. PaymentLedgerEntry

- Purpose: This stores one payout row of one bond for one month.
- Owner / bounded context: Portfolio — payments.
- Data category: transaction.
- Identity rule: one row per (bond, month) — the same bond and month never repeat (PF-E1); exit payouts replace the regular row for that month (PF-E9).
- Lifecycle states: `ledger_state` {due, sched, paid, settled}; `payment_type` {interestAfterTds, grossInterest, interestPlusPrincipal, principalOnly, maturityRedemption, earlyExit}.

## 4. BondChangeHistory

- Purpose: This stores one recorded change of one bond field.
- Owner / bounded context: Portfolio — audit trail.
- Data category: history.
- Identity rule: one row per field change event — bond, `at` and the changed field tell two events apart (WL-F2); rows are append-only.
- Lifecycle states: none — an append-only trail never transitions.

## 5. Goal

- Purpose: This stores one savings goal of the user.
- Owner / bounded context: Goals.
- Data category: master.
- Identity rule: one row per named goal window — name plus start and end dates tell two goals apart (GL-13).
- Lifecycle states: `status` {active, achieved, archived}; `health` {behind, onTrack, safe, achieved} is derived at read time (GL-09).

## 6. Alert

- Purpose: This stores one notification raised for the user.
- Owner / bounded context: Alerts.
- Data category: transaction.
- Identity rule: one row per alert event — `created_at` plus severity and message tell two alerts apart; a bond-linked alert names its bond, a sync alert names none (AL-D3).
- Lifecycle states: `read` boolean (unread/read); `action` {open, dismiss} with `dismissed at` set on dismiss; `severity` {Danger, Mismatch, Reminder}.
- Alert mapping rule: credit rating changes map to `Rating Mismatch` (`AL-X2`: rating downgrades carry `Danger` red-level treatment `AL-L3`, rating upgrades carry positive green treatment); liquidity is modeled as `BondMaster.liquidity grade` with **no** separate liquidity alert type.

## 7. AppPrefs

- Purpose: This stores the app settings of one install.
- Owner / bounded context: Settings and device.
- Data category: foundation.
- Identity rule: exactly one row per app install (singleton); factory defaults are ST-X4.
- Lifecycle states: none — settings rows do not transition; `snapshot_status` {fresh, stale, none} describes the backup, not the row.

## 8. FeedbackOutboxEntry

- Purpose: This stores one feedback message waiting to be sent.
- Owner / bounded context: Feedback.
- Data category: transaction.
- Identity rule: one row per submitted feedback message — `created_at` plus route tell two messages apart (IF-ASYNC-001).
- Lifecycle states: `status` {pending, sent, failed}.

## 9. SyncState

- Purpose: This stores the last fetch outcome of one install.
- Owner / bounded context: Settings and device — sync.
- Data category: foundation.
- Identity rule: exactly one row per app install (singleton); a null last fetch means never fetched successfully (AF-A5).
- Lifecycle states: `state` {synced, syncing, success, failure}.

## 10. UpdateState

- Purpose: This stores the last update check of one install.
- Owner / bounded context: Settings and device — updates.
- Data category: foundation.
- Identity rule: exactly one row per app install (singleton); the check result and the user's dismissal decisions live in the same row (AB-F2, AB-U3).
- Lifecycle states: `check_status` {notChecked, upToDate, updateAvailable, error}; dismissal `update_dismissed` (boolean) plus `remind_tomorrow_at`.

## 11. AlertFeedState

- Purpose: This stores the clear watermark of one alerts feed.
- Owner / bounded context: Alerts.
- Data category: foundation.
- Identity rule: exactly one row per app install (singleton); rows older than the watermark count as cleared.
- Lifecycle states: none — a watermark only moves forward.

## 12. WebSourceCache

- Purpose: This stores a per-source web scraping and feed payload cache refreshed daily at midnight and restored within 24 hours (`Operational state` subject area).
- Owner / bounded context: Settings and device — external source ingestion cache (`DS-01..DS-06`).
- Data category: foundation.
- Identity rule: one row per external data source (`source name` among the 11 registered websites: NSDL, CDSL, BSE, NSE, RBI, SEBI, CRISIL, ICRA, CARE, Acuite, India Ratings).
- Fields (conceptual v1.0.3): `source name`, `web address`, `fetched at`, `refresh due`, `content fingerprint`, `cached data`, `error detail`.
- Lifecycle states: none — cache entries refresh on a daily midnight schedule and restore within 24 hours; relationships to `BondMaster` (phase 2) are deferred until field refinement completes.

## Held back from this stage

- Derived values stay out of the conceptual model and are computed at query time: `Goal.total_months`, `Goal.target_amount`, `Goal.saved_amount`, `Goal.health`, `Goal.completed_months`, `Goal.missed_months_count`, `Goal.pace_text`, `SyncState.state` (8 attributes, present in the logical checkpoint).
- Data types, sizes, keys, nullability, defaults, indices, FK constraint decisions and engine dialect stay out; they live in the Stage 3 Logical ERD (`design/db/erd/logical_erd.json`).
- Surrogate/FK key attributes (`id`, `bond_id`, `goal_id`) and audit timestamps (`created_at`, `updated_at`) are held back for Logical (`logical_erd.json`); in Conceptual `v1.0.2`, fields use space-separated business phrases (`B3`) and relationships anchor on business attributes (`isin code`, `goal name`, `payout month`, `changed at`, `alert title`).
