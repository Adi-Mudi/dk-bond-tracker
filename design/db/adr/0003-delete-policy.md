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
