# State models — entities with a status (S4-5.1 … 5.3)

Every status is ONE column with a CHECK list holding exactly the states below (S4-5.2). A derived status (no column) is calculated at read time and listed last.

## 1. Bond position lifecycle (`bond_position` + `watchlist_entry` + `holding` + `monthly_payment`)
```
[start] --Save (createBond, user)--> WATCHING --Move (moveBond, user)--> HOLDING --record maturity redemption / early exit (user)--> FINISHED [end]
WATCHING --Remove (user, guarded)--> [deleted, no trace]
```
| Transition | Event · role | Allowed | Enforced by |
|---|---|---|---|
| none → watching | createBond · user | only if the company has no active ISIN (B1) | trigger B1 + engine |
| watching → holding | moveBond · user | once; invested ≤ limit (B2) | triggers B4, B2; PK B3 |
| holding → finished | record final exit · user | only a recorded maturityRedemption / earlyExit (B15) | view `v_bond_position` |
| watching → deleted | Remove · user | only watching (B6) | triggers B6 + FK Restrict |
| **illegal:** holding → watching | — | never | trigger B4 (moved_at write-once) |
| **illegal:** holding → deleted | — | never | trigger B5 |
| **illegal:** second holding | — | never | PK `pk_holding` (B3) |
| **illegal:** finished → active | — | never (recorded rows never change, B7) | trigger B7 |

## 2. Monthly payment (`monthly_payment.recorded_at` + `payment_type`)
`SCHEDULED (recorded_at NULL) --confirm (user)--> RECORDED` · `SCHEDULED --after a recorded early exit (engine)--> deleted`.
- **Illegal:** recorded → changed; recorded → deleted; partial set; regular fields on an exit. Enforced by triggers B7, B16 and CHECK B8.

## 3. Goal (`goal.goal_status`: active · achieved · archived)
`[start] --createGoal--> ACTIVE --target reached (engine, automatic)--> ACHIEVED [end]` · `ACTIVE --archiveGoal (user)--> ARCHIVED [end]`.
- **Illegal:** achieved/archived → active, or any → deleted. Delete is refused by a trigger (database). Re-activation is refused by the **service**. Reason: there is no locked screen that offers it (GL-17/23), so no database trigger is needed yet. Recorded for the backend handover.

## 4. Alert (`alert.is_read`, `dismissed_at`, retention)
Recorded deviation from "one status column" (S4-5.2): an alert's state is two independent facts, read (0/1) and dismissed (an instant). Both are CHECK-guarded. A single status column would lose the dismiss time the feed needs.

`[start] --alert rule fires (engine)--> RAISED --open (user)--> READ --dismiss (user)--> DISMISSED --retention days pass (midnight job, engine)--> deleted [end]` · `RAISED --dismiss (user, danger items)--> DISMISSED`. "Clear all" moves `app_settings.alerts_cleared_at`, so rows are hidden, not changed (DBC-36).
- **Illegal:** changing type, severity or raised time (trigger DBC-30); a second reminder for the same holding, month and type (UNIQUE).

## 5. Fetch run (`fetch_run.run_outcome`: running · succeeded · partial · failed)
`[start] --ISIN entry or refresh (user starts; engine runs)--> RUNNING --all sources ok (engine)--> SUCCEEDED [end] | --some failed (engine)--> PARTIAL [end] | --all failed (engine)--> FAILED [end]` (one merge transaction).
- **Illegal:** a finished run back to running (service). **Why service-only:** only the engine's fetch code writes `fetch_run`, in the same transaction that sets the outcome; there is no screen or contract call that can change it, so a trigger would guard a path that does not exist. Recorded for the backend handover (`handover.md`).

## 6. Job run (`job_run.run_outcome`: running · done · failed)
`[start] --midnight (engine)--> RUNNING --job finished (engine)--> DONE [end] | --error (engine)--> FAILED [end]`. Role: engine only; no user event. One job per type per date (UNIQUE): a second run on the same date is refused (database).
- **Illegal:** DONE or FAILED back to RUNNING; a retry writes a new row only on the next date (UNIQUE). Service-only for the same reason as §5: only the midnight job writes this table.

## 7. Feedback outbox (`feedback_outbox.send_status`: pending · sent · failed)
`[start] --sendFeedback (user)--> PENDING --send ok (engine)--> SENT --deleted (engine) [end]` · `PENDING --send error (engine)--> FAILED --retryFeedback (user)--> PENDING`.
- **Illegal:** sent → pending (service). The idempotency key is unique (database). **Why service-only:** a SENT row is deleted after the successful send (deletion rule in `entities.csv`), and no screen or contract call can set a row back to pending (`retryFeedback` acts only on FAILED rows); a trigger would guard a path no caller has. Recorded for the backend handover (`handover.md`).

## 8. Update check (`update_check.check_status`: notChecked · upToDate · updateAvailable · error)
`[start] (install creates the row, engine) notChecked --checkUpdates (user or engine)--> upToDate | updateAvailable | error`; from any of these, `checkUpdates` again → the latest result wins. No end state: the single row lives as long as the install. `is_update_dismissed` / `remind_after_at` are set by `dismissUpdate` (user).
- **Allowed:** any → any by `checkUpdates`, because each check replaces the previous answer (a newer release, a lost network). **Illegal:** none by status. **Why none:** the status is a cache of the last check, not a business lifecycle; every value can legally follow every other. What IS refused: deleting the row (trigger, single row) and a second row (UNIQUE `install_key`).

## 9. Derived statuses (no column, DBC-29/31)
- **Holding status:** Danger (Missed payout or Rating lowered) · Maturing · On-going · Matured. Calculated from paid months, the credit day, rating changes, today, the maturity date and the final exit (DBC-29).
- **Goal health:** Behind · On track · Safe · Achieved.

There are no transitions to guard, because nothing is stored.
