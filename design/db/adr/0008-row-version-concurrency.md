# ADR-0008 — Optimistic concurrency with a row version number

- Status: **accepted** (Developer, 2026-12-11) · supersedes the concurrency part of ADR-0007 ("updated_at as the concurrency token")
- Context: the self-check against industry practice (2026-12-11) found that a millisecond timestamp can let two edits in the same millisecond pass the same check, so the second silently overwrites the first.
- Options: (1) keep `updated_at` as the token; (2) an integer `row_version` per editable row; (3) pessimistic locking (not available in SQLite, and the engine already serialises writes with `BEGIN IMMEDIATE`).
- Decision: **(2)**. Every editable table (14) has `row_version INTEGER NOT NULL DEFAULT 1 CHECK (row_version >= 1)`. One trigger per table (`tr_<table>_au_row_version`) raises it by 1 on every change and refreshes `updated_at` in the same step. The engine never writes `row_version`; it updates with `WHERE id = ? AND row_version = ?` and returns 409 conflict when 0 rows change. `updated_at` stays as the audit timestamp and the contract's `updatedAt`.
- Consequences: lost updates are refused regardless of timing (`test_p9_concurrency.py`); 14 columns added (219 total); trigger count unchanged (58); no contract change (the version can be sent as an ETag later without a schema change).
