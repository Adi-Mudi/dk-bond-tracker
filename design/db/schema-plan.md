# Schema plan

All tables, columns, types and relationships: `design/db/erd/physical_erd.json` (v0.5.1) and the readable `design/db/dictionary.md`. It was planned at P1 (2026-12-10: 17 STRICT tables, 205 columns, 14 links) **before** the first migration was generated at P6. Approved by the developer at the P1 gate ("P1 also completed"). Build order: reference → master → transactions → history → system.

**Encoding and collation:** UTF-8 (SQLite default, `PRAGMA encoding = 'UTF-8'`), text normalised to NFC by the engine before writing; collation BINARY on every column (no NOCASE, no locale collation). Rules: `conventions.md` §4.

## Every table traces to a mandatory input (S4-3.8)

| Table | Feature spec (FEAT) | Domain model (IN-09) entity | Requirement / contract |
|---|---|---|---|
| issuer_company | FEAT-011, 012 | Issuer | DBC-01..03, DBC-39 |
| data_source | FEAT-009 | Data Source (feed) | DBC-13, DBC-15 |
| bond_instrument | FEAT-009, 012–017 | Bond / bond_master | DBC-28, DBC-32; bond-master.json |
| instrument_change | FEAT-035 (View history) | Bond fact history | DBC-28, DBC-32, B11 |
| goal | FEAT-060–083 | Financial Goal | GL-13..36; goal.json |
| bond_position | FEAT-013–021, 026 | Bond (watch) | DBC-07, DBC-35; bond.json |
| watchlist_entry | FEAT-021–026, 036 | Bond (watch state) | DBC-11, DBC-22 |
| holding | FEAT-030, 033 | Bond (held) | DBC-10, DBC-23, DBC-33 |
| monthly_payment | FEAT-095–113 | Payment ledger entry | DBC-16, DBC-25, DBC-40; payment.json |
| change_log | FEAT-035 | Audit trail | DBC-24 |
| alert | FEAT-006, 007, 170–184 | Notification | DBC-30, DBC-36, DBC-41; alert.json |
| source_snapshot | FEAT-009, 010 | Fetch result | DBC-13, DBC-14 |
| fetch_run | FEAT-047, 219, 220 | Sync run | DBC-12, DBC-14; sync-result.json |
| job_run | (system: midnight job) | Scheduled job | DBC-14 (BR13) |
| app_settings | FEAT-151–169 | App preferences | ST-*; prefs.json |
| feedback_outbox | FEAT-210 (feedback row) | Feedback | contract sendFeedback |
| update_check | FEAT-208–214 | App update state | AB-*; about.json |
