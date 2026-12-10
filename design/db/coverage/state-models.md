# State models — entities with a status (S4-6.1 … 6.3)

Every status is ONE column with a CHECK list holding exactly the states below (S4-6.2). A derived status (no column) is calculated at read time and listed last.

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
Recorded deviation from "one status column" (S4-6.2): an alert's state is two independent facts, read (0/1) and dismissed (an instant). Both are CHECK-guarded. A single status column would lose the dismiss time the feed needs.

`RAISED --open--> READ --dismiss--> DISMISSED --retention days pass (midnight job)--> deleted`. "Clear all" moves `app_settings.alerts_cleared_at`, so rows are hidden, not changed (DBC-36).
- **Illegal:** changing type, severity or raised time (trigger DBC-30); a second reminder for the same holding, month and type (UNIQUE).

## 5. Fetch run (`fetch_run.run_outcome`: running · succeeded · partial · failed)
`RUNNING --all sources ok--> SUCCEEDED | --some failed--> PARTIAL | --all failed--> FAILED` (engine, one merge transaction).
- **Illegal:** a finished run back to running (service).

## 6. Job run (`job_run.run_outcome`: running · done · failed)
`RUNNING → DONE | FAILED`. One job per type per date (UNIQUE): a second run on the same date is refused (database).

## 7. Feedback outbox (`feedback_outbox.send_status`: pending · sent · failed)
`PENDING --send ok--> SENT (then deleted)` · `PENDING --send error--> FAILED --retryFeedback--> PENDING`.
- **Illegal:** sent → pending (service). The idempotency key is unique (database).

## 8. Update check (`update_check.check_status`: notChecked · upToDate · updateAvailable · error)
Any → any by `checkUpdates` (the latest result wins). `is_update_dismissed` / `remind_after_at` are set by `dismissUpdate`.

## 9. Derived statuses (no column, DBC-29/31)
- **Holding status:** On-going · Maturing · Matured · Delayed · Settled · Danger. Calculated from paid months, today and the maturity date.
- **Goal health:** Behind · On track · Safe · Achieved.

There are no transitions to guard, because nothing is stored.
