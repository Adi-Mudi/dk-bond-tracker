# ADR-0003 — Delete policy: hard delete through guarded flows; permanent tables

- Status: **accepted** · Date: 2026-12-09/10 (DBC-11, 22, 23, 38, 43) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
The owner wants Remove to leave no trace, holdings never lost, and no automatic deletion.

## Options
- hard delete with guards (chosen)
- soft-delete flags (rejected: leaves a trace, conflicts with DBC-22/43)

## Decision
Restrict on every link except raw snapshots → fetch run (Cascade). Triggers refuse DELETE on permanent tables. Remove deletes the change log, the watchlist entry and the position in one transaction. secure_delete is ON and the WAL is checkpointed.

## Consequences
There is no 'deleted' state to filter; the rules are enforced in the database (L4 B5, B6, B16; P2).

## Addition 2026-12-26 (CR-041, core rule "Only What the Owner Keeps")
- Decided by the Developer. A bond, its company, facts, ratings and history are no longer permanent. In the Portfolio they stay for good, on the Watchlist until the last entry is removed, and a bond that was only looked up goes 24 hours after its last Fetch (DBC-32).
- One function deletes all of one bond, inside the transaction of its caller. The links stay Restrict, so a forgotten table gives an error and no loss. The triggers refuse the delete only while the bond is in use. Goals and data websites stay permanent.
- Rejected: Cascade from the bond (one wrong delete would take the history of a holding), and a mark "deleted" (leaves a trace).
