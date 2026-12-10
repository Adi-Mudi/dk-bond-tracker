# P1 — Base tables (db-claude lane)

- Date: 2026-12-10 · Status: **COMPLETE** · Physical ERD v0.1.0 (`design/db/erd/physical_erd.json`, DrawDB database = sqlite)
- Input: logical v0.5.0 (tag `v0.5.0-db-claude-logical`) + P0 rulings.
- Method: Connolly & Begg Step 3.1 ("design base relations for the target DBMS"). SQLite docs: STRICT tables, CREATE TABLE, foreign keys.
- Checker: `check_levels.py physical design/db/erd/physical_erd.json --against design/db/erd/logical_erd.json --technical created_at,updated_at` → **0 errors**.

## 1. What P1 did
1. **Copied every logical table and column 1:1.** Nothing was added or dropped except the technical columns. Required/optional, keys and links are identical to logical v0.5.0, which the checker verifies.
2. **Applied the P0 type mapping.** TEXT for ids, codes, text, dates and JSON; INTEGER for money (paise), percent (× 10,000), counts, instants (epoch ms UTC) and booleans (0/1). No REAL. Logical VARCHAR sizes become length CHECKs in P2, because STRICT has no VARCHAR.
3. **Every table is STRICT.**
4. **Technical columns** `created_at` / `updated_at` were added to the 14 changeable tables: 28 columns, so 177 → **205 columns**. Their default is the current time in epoch ms (`julianday`-based, works from SQLite 3.37). `updated_at` is kept current by a trigger in P2. The 3 append-only tables (`instrument_change`, `change_log`, `source_snapshot`) keep their own single timestamp.
5. **Defaults** come from the contract and settings requirements:
   - ST-X4: alerts ON, hide amounts OFF, biometric ON, email OFF, auto-fetch OFF, Drive not connected;
   - ST-P3: lock timeout Immediate;
   - DBC-04/05: limit ₹1,00,000 = 10000000 paise, buffer ₹5,000 = 500000 paise;
   - `watchlistAutoDeleteDays` 3 (unused in MVP);
   - status columns start as `running` / `pending` / `notChecked`;
   - counters start at 0.
6. **Keys.** `pk_<table>` primary keys; business keys become UNIQUE indexes (`uq_*`). Where a logical unique equals the primary key (`watchlist_entry`, `holding`), no second index is made, because it would be a wasted duplicate.
7. **Foreign keys.** The 14 links are named `fk_<child>_<parent>`, with ON DELETE / ON UPDATE Restrict, except `fk_source_snapshot_fetch_run`, which is Cascade. **Every foreign key has an index** (`ix_<table>_<column>`, 7 added) or leads the primary key. This is industry practice: without it, a parent delete or update scans the whole child table.
8. `issuer_company.normalised_name` is marked as a **generated column**. Its expression is written in P2 with the other rules.

**Defaults recorded (checklist S8-3.7, 2026-12-10):** the physical model has 51 defaults. 23 are business defaults carried from Logical v0.6.1 (item 5). 28 are **technical defaults** for the audit columns `created_at` / `updated_at` (the current time in epoch ms). Logical v0.6.1 now holds these two columns too, but without a default, because "now" is a physical mechanism (`julianday`-based expression) and Logical has no engine functions. These 28 are allowed physical-only defaults; no other physical default exists.

## 2. Tables

| Table | Columns | Primary key | Unique business keys | FK indexes added | created/updated_at | Defaults |
|---|---|---|---|---|---|---|
| `issuer_company` | 6 | id | issuer_code | — | yes | — |
| `data_source` | 8 | id | source_code | — | yes | is_enabled=1 |
| `bond_instrument` | 23 | id | isin | issuer_company_id | yes | — |
| `instrument_change` | 7 | id | (bond_instrument_id, changed_field, changed_at) | data_source_id | no (append-only) | — |
| `goal` | 9 | id | (goal_name, start_on, end_on) | — | yes | — |
| `bond_position` | 13 | id | (bond_instrument_id, broker_name, saved_at) | goal_id | yes | — |
| `watchlist_entry` | 4 | bond_position_id | — | — | yes | — |
| `holding` | 8 | bond_position_id | — | — | yes | — |
| `monthly_payment` | 18 | id | (holding_id, payout_month) | — | yes | — |
| `change_log` | 8 | id | (bond_position_id, action_code, changed_field, logged_at) | — | no (append-only) | — |
| `alert` | 15 | id | (alert_type, holding_id, payout_month) | bond_instrument_id, holding_id | yes | is_read=0 |
| `source_snapshot` | 22 | fetch_run_id, bond_instrument_id, data_source_id | — | data_source_id, bond_instrument_id | no (append-only) | — |
| `fetch_run` | 9 | id | started_at | — | yes | run_outcome='running', sources_ok=0, sources_failed=0 |
| `job_run` | 9 | id | (job_type, run_on) | — | yes | run_outcome='running', rows_purged=0 |
| `app_settings` | 22 | id | install_key | — | yes | company_limit_minor=10000000, company_limit_buffer_minor=500000, is_amounts_hidden=0, is_startup_amounts_hidden=0, is_biometric_lock_on=1, lock_timeout='immediate', is_payout_alert_on=1, is_rating_alert_on=1, is_sync_alert_on=1, is_email_alert_on=0, is_drive_connected=0, is_auto_fetch_on=0, watchlist_auto_delete_days=3 |
| `feedback_outbox` | 10 | id | idempotency_key | — | yes | send_status='pending' |
| `update_check` | 14 | id | install_key | — | yes | check_status='notChecked', is_update_dismissed=0 |

## 3. Proof: built and tested in real SQLite (3.46.1, in memory)
The DDL was generated from the diagram (preview only; the real SSOT is the Liquibase changelog in P6). Results:

| Test | Result |
|---|---|
| Create all 17 tables + 21 indexes | ✅ all STRICT |
| Defaults `created_at` / `updated_at` | ✅ filled with current epoch ms |
| Delete a company that still has a bond | ✅ refused (FK Restrict) |
| Insert a bond for a company that doesn't exist | ✅ refused (FK) |
| Text in a money column | ✅ refused (STRICT) |
| Same ISIN twice | ✅ refused (UNIQUE) |
| Delete a fetch run | ✅ its raw snapshot rows removed (Cascade) |
| `PRAGMA foreign_key_check` | ✅ clean |

## 4. Left for later layers
- **P2:** CHECK constraints (domains, length limits, B8 / B13 / B14), the triggers for B1, B2, B4–B7, B11, B15 and B16 plus `updated_at`, the normalised-name expression, and the single-row guard for `app_settings` / `update_check`.
- **P3:** indexes driven by the screens' filters and sorts.
- **P5:** PRAGMAs per connection.
- **P6:** Liquibase changelog and seed rows (11 data sources, the settings row).
