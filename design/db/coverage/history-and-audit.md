# History and audit — level per entity (S4-9.x)

The levels and reasons per entity are in `entities.csv` (columns `history_level`, `history_reason`). Summary:

| Level | Entities | Requirement |
|---|---|---|
| Event log (append-only) | `change_log` (user actions, old/new), `instrument_change` (fact changes + source), `fetch_run`, `job_run` | DBC-24, DBC-28, B11, DBC-14 |
| Full row history via an event log | `bond_instrument` (every fact change), `bond_position` (every fill) | DBC-28, DBC-24 |
| Audit columns | all 14 changeable tables (`created_at`, `updated_at`, UTC epoch ms) | P0 §5 |
| None | `source_snapshot` (raw, 1 day, never edited) | DBC-14 |

## Audit-column standard (S4-6.2): a recorded deviation
The checklist standard is `created_at`, `created_by`, `updated_at`, `updated_by` and a version number.
- **`created_by` / `updated_by` are not used.** There is a single user, so "who" is always the owner. Where the actor matters (user vs engine job), `change_log.actor` records it.
- **There is no version number.** Optimistic concurrency uses `updated_at`, which the contract calls `updatedAt` (CAS in the service layer). There is a single writer (NFR-CAP-002).
- Decision: ADR-0007.

## Business validity time (S4-6.4)
- Official facts (coupon, rating) are kept **as fetched**. `instrument_change.changed_at` is when the change was seen. The sources give no "valid from / valid to" dates, so no application-time period is stored. Recording one would guess a requirement (S4-17.6).
- `goal.start_on` / `end_on` are the goal's validity period. The tenure of a holding is `purchase_on` … `bond_instrument.maturity_on`.

## Security audit log (S4-6.5): N/A
There is no sign-in, no permission change, no data export and no admin. The app lock is handled by the OS (biometric) and is not a database event. Recorded in `governance/access-roles.md`.

## Request id in the audit rows (S9-11.3): not stored
`change_log` and `instrument_change` hold actor/source, time, action/field and old/new values, but no `request_id`. With one owner and one engine process, every change is already tied to one action and one instant; a request id would only join to HTTP logs, which the engine keeps outside the database if it needs them. Recorded as a single-user exclusion (ADR-0007 reasoning).

## Retention of history (S4-6.6)

| Data | Kept |
|---|---|
| `change_log` | with its position (deleted only by Remove of a watching position, B6) |
| `instrument_change`, `instrument_rating` | with their bond: in the Portfolio for good, on the Watchlist until its last entry is removed, only looked up 24 hours (DBC-32, CR-041) |
| `fetch_run` / `job_run` | permanent; small (≈ 5,000 / 3,650 rows in 10 years) |
| Disposal | as `governance/retention-and-erasure.md` |
