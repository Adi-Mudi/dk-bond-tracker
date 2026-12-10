# ADR-0007 — Audit columns for a single-user store

- Status: **accepted** · Date: 2026-12-10 (checklist batch 2) · Decider: Developer (data owner) · Proposed by: db-claude lane

## Context
The checklist's audit-column standard is `created_at`, `created_by`, `updated_at`, `updated_by` and a version number (S4-9.2).

## Options
- the full standard set (rejected: `*_by` would always hold the same single owner);
- timestamps only, actor in the event log, `updated_at` as the concurrency token (chosen).

## Decision
- Every changeable table has `created_at` and `updated_at` (UTC epoch ms; `updated_at` is set by trigger).
- "Who" is recorded only where it varies, in `change_log.actor` (user / job).
- Optimistic concurrency uses `updated_at`, matching the contract's `updatedAt`.

## Consequences
There are fewer columns and no redundant constant values. If multi-user is ever added, it is a new major schema version (ADR-0004).
