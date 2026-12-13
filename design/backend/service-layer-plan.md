# Service layer plan

Low-level design, Service layer. Version `1.0.0+first-service-plan`.

One section per feature (structure.json pointer "service-layer-plan.md, one section per feature"). For each service: the functions (one per API operation, named after its operationId), the tables it touches through **repositories** (from `design/db/coverage/crud-matrix.csv`; C create, R read, U update, D delete), the **gateways** it calls, and the timed work it runs.

## Rules every service follows

1. A service is the only place for business rules; it never builds SQL and never opens a network connection itself.
2. Database work goes through repositories inside one **unit of work** (one transaction, `BEGIN IMMEDIATE`, short commit) through the single **DB writer**; reads use the shared connection (WAL, readers never block the writer).
3. Outside work goes through gateways. A gateway failure leaves last-known data in place and returns `502 fetchFailed` (IF-EXT-001); it never rolls back unrelated saved data.
4. Fetched facts are merged in the DS-03 order (NSDL 1 … SEBI 11), each value keeps its provenance (DS-06), and a value the user edited is never overwritten by a fetch.
5. Money is integer minor units; dates are YYYY-MM-DD; no floating point (shared-conventions).

## dashboard · `dashboard_service`

**Functions:** `get_dashboard`

**Repositories (tables):** `app_settings` R, `alert` R, `fetch_run` CR, `bond_instrument` RU, `source_snapshot` C, `holding` R, `monthly_payment` R, `issuer_company` R

**Gateways:** none — works offline

## watchlist · `watchlist_service`

**Functions:** `get_bonds`, `create_bond`, `delete_watch_bond`, `move_bond`, `get_bond_facts`, `browse_facts`, `lookup_isin`, `apply_lookup`, `get_watch_months`, `refresh_watchlist`

**Repositories (tables):** `alert` RU, `data_source` R, `issuer_company` CRU, `bond_instrument` CRU, `fetch_run` CR, `source_snapshot` CR, `instrument_change` CR, `bond_position` CRUD, `watchlist_entry` CRUD, `holding` CR, `change_log` CRD, `monthly_payment` CR, `goal` CR

**Gateways:** Source gateways (Data Sources, DS-03..05)

## portfolio · `portfolio_service`

**Functions:** `get_bond`, `update_bond`, `get_bond_detail`, `get_bond_history`, `refresh_bond_facts`, `set_listing_status`, `remove_invalid_bond`, `get_payments`, `create_payment`, `update_payment`, `get_cashflow_matrix`, `get_payout_schedule`

**Repositories (tables):** `app_settings` R, `alert` R, `fetch_run` CR, `holding` CR, `monthly_payment` RUD, `bond_instrument` RU, `source_snapshot` C, `instrument_change` C, `issuer_company` R

**Gateways:** Source gateways (Data Sources, DS-03..05)

## goals · `goals_service`

**Functions:** `get_goals`, `create_goal`, `get_goal_detail`, `update_goal`, `archive_goal`

**Repositories (tables):** `goal` CRU, `app_settings` R, `alert` R, `fetch_run` CR, `bond_position` R, `holding` R, `monthly_payment` R, `bond_instrument` U, `source_snapshot` C

**Gateways:** none — works offline

## alerts · `alerts_service`

**Functions:** `get_alerts`, `get_alert`, `dismiss_alert`, `mark_all_alerts_read`, `clear_alerts`

**Repositories (tables):** `app_settings` R, `alert` RU, `fetch_run` R, `holding` R

**Gateways:** none — works offline

**Timed work:** Job scheduler: Alert rules after each Sync and at midnight

## search · `search_service`

**Functions:** `search_entities`

**Repositories (tables):** `app_settings` R, `alert` R, `fetch_run` CR, `goal` R, `bond_position` CR, `holding` R, `issuer_company` CRU, `bond_instrument` CRU, `monthly_payment` R, `data_source` R, `watchlist_entry` C, `source_snapshot` C, `change_log` C, `instrument_change` C

**Gateways:** Source gateways (Data Sources, DS-03..05)

## settings · `settings_service`

**Functions:** `get_prefs`, `update_prefs`, `auto_fetch_consent`, `auto_fetch_sync`, `test_email_alert`

**Repositories (tables):** `app_settings` RU, `alert` D

**Gateways:** Google gateway (Gmail send), Source gateways (Data Sources, DS-03..05)

## about · `about_service`

**Functions:** `get_about`, `dismiss_update`, `check_updates`

**Repositories (tables):** `app_settings` R, `alert` R, `fetch_run` R, `update_check` RU

**Gateways:** GitHub Releases gateway

**Timed work:** Job scheduler: Update Check once a day

## sync · `sync_service`

**Functions:** `get_sync_state`, `trigger_sync`

**Repositories (tables):** `fetch_run` CRU, `source_snapshot` C, `bond_instrument` RU, `app_settings` R

**Gateways:** Source gateways (Data Sources, DS-03..05)

**Timed work:** Job scheduler: Sync on the user's auto-fetch setting (never on app start, DS-05)

## oauth · `oauth_service`

**Functions:** `start_gmail_connect`, `oauth_callback`, `disconnect_gmail`

**Repositories (tables):** `app_settings` RU

**Gateways:** Google gateway (token revoke)

## feedback · `feedback_service`

**Functions:** `send_feedback`, `retry_feedback`

**Repositories (tables):** `feedback_outbox` CRU

**Gateways:** Feedback desk gateway

**Timed work:** Job scheduler: Feedback Outbox retry with backoff

## Engine jobs (no API call)

From `design/db/coverage/role-access.csv`, role "engine jobs":

- **Midnight Job Run** (`job_run` CRU): marks missed payment dates, clears Source Snapshots older than one day, runs incremental vacuum, writes one Job Run row.
- **Fetch merge** (`bond_instrument` RU, `source_snapshot` RD, `instrument_change` C, `fetch_run` RU): the Sync service's merge step.
- **Alert rules** (`alert` CD, `holding` R, `monthly_payment` R): raise Danger, Mismatch and Reminder alerts; 90-day retention.
- **First start** (install role: `data_source`, `app_settings`, `update_check` C): seeds the 11 Data Sources and default settings.
