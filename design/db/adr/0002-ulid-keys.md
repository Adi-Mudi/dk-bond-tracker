# ADR-0002 — Keys: ULID surrogate keys + business keys

- Status: **accepted** · Date: 2026-12-09 (L0 C2) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
Rows need stable ids before they reach the API (contract `Id` = ULID) and should sort by time.

## Options
- ULID TEXT (chosen)
- INTEGER rowid (rejected: leaks counts, not the contract format)
- UUIDv4 (rejected: not time-sortable)

## Decision
Every entity has `id` = ULID. Natural keys are UNIQUE: `isin`, `issuer_code`, `source_code`, `install_key`, and (holding, month). Reference rows have fixed ULID-style ids.

## Consequences
Ids match the contract and the engine generates them. The 26-character length is checked.
