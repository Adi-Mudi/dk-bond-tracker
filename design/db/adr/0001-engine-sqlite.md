# ADR-0001 — Engine: SQLite (STRICT) on the device

- Status: **accepted** · Date: 2026-12-10 (P0) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
The app is Android-only and single-user, and the local Python engine owns the data (IF-P1, `contracts/stage_selection.json`).

## Options
- SQLite via Python `sqlite3` (chosen)
- Room / drift in Flutter (rejected: the engine, not the UI, owns the data)
- a server database (rejected: no server, offline-first, NFR-PERF-002)

## Decision
SQLite ≥ 3.37 with STRICT tables, one private file `bonds.db`. The engine refuses an older SQLite.

## Consequences
Exact types, CHECKs, triggers and views are available. There is no network attack surface and backup is a single file.
