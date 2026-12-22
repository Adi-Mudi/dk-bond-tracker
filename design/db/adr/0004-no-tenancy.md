# ADR-0004 — Tenancy: none (single user)

- Status: **accepted** · Date: 2026-12-09 (L0) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
One person uses the app on one phone, and there is no server.

## Options
- no tenancy (chosen)
- a user_id column (rejected: no second user; adds a false boundary)

## Decision
There is no tenant or user column. The isolation boundary is the Android app sandbox (DBC-42).

## Consequences
Simpler keys. Adding multi-user later would be a new major schema version.
