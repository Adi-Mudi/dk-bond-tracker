# ADR-0009 — Per-source fetch limits, fetch error detail, backup check and retry counters (CR-009)

- Status: **proposed** (CR-009, 2026-12-13) — the developer chose db-claude as the base design on 2026-12-13 ("we will take db-Claude and we will improve") and approved items 1–7 of the improvement list ("proceed"); the lock approval of this change request is still PENDING.
- Context: the 4-way comparison (`.IDE_Plans/db_four_way_comparison_20261213.html`, main worktree) found useful columns in the wt-agy and wt-fb designs that db-claude lacked: per-source fetch limits (DS-04 / DS-05), a stored fetch error (AF-A5, contract Problem), a page fingerprint, the rating-change direction, retry counters, and backup-check fields (DBC-44).
- Options per column: (1) store it; (2) compute it in the engine when read; (3) leave it out.
- Decision — **13 columns stored** (232 columns in total, up from 219):
  - `data_source`: `cache_hours` (default 168, 1–720), `minute_request_limit` (default 30, 1–600), `last_error_code` (notFound / error / timeout), `next_retry_at`.
  - `fetch_run`: `error_code` (contract ErrorCode, only on a partial or failed run), `error_detail` (≤ 500, SEC-09 safe).
  - `source_snapshot`: `content_fingerprint` (SHA-256 lower-case hex).
  - `instrument_change`: `rating_direction` (upgrade / downgrade, only when `changed_field = 'credit_rating'`; stored because the row is append-only, so it can never go stale, and agency scales include non-ordered tokens such as Withdrawn).
  - `feedback_outbox`: `send_attempts`.
  - `app_settings`: `last_backup_schema_version`, `last_backup_hash_algorithm` (only after a backup exists).
  - `job_run`: `attempt_number` (default 1), `missed_dates_processed` (default 0).
- Rejected (option 2, computed in the engine — storing them would be a derived value, the same fault the comparison found in other lanes): `fetch_run.error_status` and `error_title` (fixed per error code), `fetch_run.is_stale` (true exactly when the run failed and earlier data exists). Names changed from the source lanes to pass the naming lint and checker: `cache_ttl_hours` → `cache_hours`, `rate_limit_per_minute` → `minute_request_limit`, `attempt_count` → `send_attempts`, `attempt_no` → `attempt_number`, `catch_up_runs` → `missed_dates_processed`.
- Not decided here (waiting for the developer): whether the PRD watchlist auto-delete (WL-X7 / ST-X5) or DBC-11 wins, and whether automatic per-source caching (DS-04) replaces manual fetch (DBC-12). The `data_source` columns are useful under manual fetch as well (retry pause and polite access) and ready for DBC-H3.
- Consequences: Logical v0.8.0, Physical v0.7.0 (via DrawDB MCP); glossary v0.3.0 (+10 terms); trigger count unchanged (58); v001 regenerated (not yet released); `test_p11_cr009.py` adds 11 tests (110 in total); checker 0 errors at all three levels; coverage targets met (232 / 232 columns traced).
