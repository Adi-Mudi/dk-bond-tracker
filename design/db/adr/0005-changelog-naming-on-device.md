# ADR-0005 — Change-file naming for the on-device store

- Status: **accepted** · Date: 2026-12-10 (developer ruling, checklist batch 1) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
Checklist S1-2.2 / S11-1.5 name changelog files `YYYYMMDDHHMMSS-FEAT-NNN-…sql`. The phone runner applies changes by schema version (`PRAGMA user_version`).

## Options
- named by schema version `vNNN/0x0_<part>.sql` (chosen for the on-device store)
- timestamp names (kept for server stores)

## Decision
**Server stores:** `YYYYMMDDHHMMSS-FEAT-NNN-[feature-name]-[description].sql`. **On-device store:** named by schema version, for example `v002/010_tables.sql`. One version folder per release. v001 is frozen once v002 exists, and `*_notx.sql` is only allowed in v001 (P7).

## Consequences
The runner, the drift check and the tests keep working unchanged. Each folder is one atomic upgrade.
