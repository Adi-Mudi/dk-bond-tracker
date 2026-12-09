# Conceptual Entity Definition list — DK Bond Tracker (CDM v1.0)

- Diagram: `design/db/erd/conceptual_erd.json` (DrawDB, conceptual stage, 2026-12-09)
- Owner of every entity: DK Bond Tracker — single-owner local Android app (no team split, no tenant split)
- Data categories: reference · foundation · master · transaction · link · history (DAMA-DMBOK2)
- States are the business states named in the requirements truth; value lists come from the contract enums.

## 1. Bond

- Purpose: This stores the user's own holding in one bond.
- Owner / bounded context: Portfolio.
- Data category: master.
- Identity rule: one holding per (ISIN, broker) among active entries — the same ISIN held at another broker is a different holding (WL-C4, WL-D6).
- Lifecycle states: `watch_state` {holding, watching}; `status` {On-going, Maturing, Matured, Settled, Danger, Delayed}; `listing_status` {listed, unlisted, unknown}.

## 2. BondMaster

- Purpose: This stores the externally supplied instrument facts for one ISIN.
- Owner / bounded context: Portfolio — external reference feed (NSDL/CDSL/BSE/CRISIL).
- Data category: reference.
- Identity rule: one row per ISIN — the depository identifier tells two instances apart; the row is never user-edited (IF-EXT-001, AF-12).
- Lifecycle states: none — read-only cache; freshness is carried by `fetched_at`, not by a state.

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
- Lifecycle states: `read` boolean (unread/read); `action` {open, dismiss} with `dismissed_at` set on dismiss; `severity` {Danger, Mismatch, Reminder}.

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

## Held back from this stage

- Derived values stay out of the conceptual model and are computed at query time: `Goal.total_months`, `Goal.target_amount`, `Goal.saved_amount`, `Goal.health`, `Goal.completed_months`, `Goal.missed_months_count`, `Goal.pace_text`, `SyncState.state` (8 attributes, present in the logical checkpoint).
- Data types, sizes, keys, nullability, defaults, indices, FK constraint decisions and engine dialect stay out; they live in the logical checkpoint `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json`.
- Link and surrogate attribute names (`id`, `bond_id`, `goal_id`, `isin`) are kept as names only, with every key flag off, because DrawDB anchors each relationship line on a field id. Identity strategy itself is decided at Logical.
