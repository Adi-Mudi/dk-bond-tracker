# L4 — Integrity rules (db-claude lane)

- Date: 2026-12-10 · Input: logical v0.3.0 (L3 locked, commit 56bb1f69) · Status: **LOCKED 2026-12-10** (developer decisions in §7)
- Method: Connolly & Begg Step 2.4 (integrity constraints: required data, domains, entity, referential, general/business), Elmasri & Navathe ch. 5.
- Each rule names WHERE it is enforced. Two layers, both always on:
  - **DB** — the database itself refuses bad data (constraint or trigger, written in Physical/SQLite). Protects against any code bug.
  - **ENGINE** — the Python backend checks first and returns the friendly error the front end already shows.
- Requirement links: `docs/requirements/db_claude_core_rules_psrs_20261209.json` (DBC-xx).

## 1. Required data (NOT NULL)

Set column by column in `logical_erd.json` (L2/L3). Rule of thumb used: a value the user or the fetch must supply at creation is required; a value that arrives later (received amount, exit date, override) is optional until it arrives.

## 2. Domain rules (allowed values) — DB: CHECK

| Domain | Columns | Allowed values |
|---|---|---|
| ISIN | `bond_instrument.isin` | 12 chars, uppercase, `^[A-Z]{2}[A-Z0-9]{9}[0-9]$` (contract `Isin`) |
| Issuer code | `issuer_company.issuer_code` | 4 chars, uppercase letters/digits |
| Month | `monthly_payment.payout_month`, `alert.payout_month` | `YYYY-MM`, month 01–12 |
| Money | every `*_minor` | whole number ≥ 0 (paise) |
| Percent | `coupon_percent`, `offered_yield_percent` | 0–100, max 4 decimals |
| Counts | `quantity` ≥ 1 · `credit_day` 1–31 · `cycle_number` ≥ 1 · `priority_rank` ≥ 1 · `sources_ok`, `sources_failed`, `rows_purged` ≥ 0 · `notification_retention_days` 1–365 · `watchlist_auto_delete_days` 0–90 | |
| Contract value lists | `issuer_type` (IssuerType) · `payout_cycle` (PayoutCycle) · `rating_agency` (RatingAgency) · `listing_status` (ListingStatus) · `payment_type` (PayoutType) · `remarks_chip` (RemarksChip) · `exit_reason_chip` (ExitReasonChip) · `goal_status` (GoalStatus) · `severity` (AlertSeverity) · `direction` (upgrade/downgrade) · `lock_timeout` · `snapshot_status` · `check_status` | exactly the signed contract enum values (DBC-20) |
| Internal value lists | `liquidity_grade` {liquid, active, thin, noTrades} · `fetch_outcome` {ok, notFound, error, timeout} · `trigger_code` {isinEntry, refreshIcon} · `run_outcome` · `job_type` {rawDataClear} · `send_status` {pending, sent, failed} · `actor` {user, job} · `action_code` {saved, removed, moved, fieldFilled, limitOverride, paymentRecorded} · `alert_type` {ratingChange, paymentDue, paymentDelayed, maturityNear, fetchFailed} | fixed lists, camelCase like the contract |
| Dates | `end_on` > `start_on` (goal) · `maturity_on` ≥ `start_on` (bond) · `finished_at` ≥ `started_at` (runs) | |

## 3. Entity integrity (keys) — DB

| Rule | Where |
|---|---|
| Every table has a primary key; ULID `id`, or the supertype key for subtypes, or the 3-part key for `source_snapshot` | PK |
| Business keys unique: `isin`, `issuer_code`, `source_code`, (goal name + dates), (holding + payout_month), (job type + date), `idempotency_key`, `install_key`, (instrument + field + time), (position + action + time), (instrument + broker + saved time) | UNIQUE |
| Single-row tables `app_settings`, `update_check`: exactly one row | CHECK on fixed key + UNIQUE `install_key` |
| `alert` unique key contains optional columns | Physical uses an expression key (empty treated as a value), because SQL lets several empty values repeat |

## 4. Referential integrity (links) — DB: FOREIGN KEY

| Link | On delete |
|---|---|
| All 14 links | **Restrict** — a parent with children cannot be deleted |
| `source_snapshot` → `fetch_run` | **Cascade** — deleting a day's fetch runs deletes their raw rows (midnight clear, DBC-14) |
| `bond_instrument.issuer_company_id` | must equal the company whose `issuer_code` = ISIN characters 4–7 (ENGINE at merge; DB CHECK via trigger) |

## 5. Business rules (cross-row / cross-table)

| # | Rule | Req | ENGINE | DB (Physical) |
|---|---|---|---|---|
| B1 | **One active ISIN per company.** Same company = same issuer code OR same normalised name. "Active" = a Bond Position that is watching, or holding without a recorded final exit (maturity redemption / early exit). Saving a Watchlist entry for another ISIN of an active company is refused with the existing duplicate-company error. | DBC-01..03, AF-04 | check before save | trigger on `bond_position` insert |
| B2 | **Company limit.** At Move: `invested_minor` ≤ (`limit_override_minor` if set, else `app_settings.company_limit_minor`) + `company_limit_buffer_minor`. Above it the Move is refused until an acknowledged override is set on THIS position (override + `limit_override_acknowledged_at` set together, logged). Never carries over. | DBC-04..08 | check at Move | trigger on `holding` insert |
| B3 | **One purchase per position; no re-buy.** A position has at most one Holding (1:1 key). | DBC-10 | — | PK on `holding` |
| B4 | **Move is one-way and ordered.** A Holding may be created only for a position whose Watchlist entry exists; `watchlist_entry.moved_at` is set in the same transaction; no path back. | conceptual BR4 | Move transaction | trigger: `moved_at` write-once |
| B5 | **Holding permanent.** A Holding row can never be deleted; a position with a Holding can never be removed. | DBC-23 | Remove disabled | trigger BEFORE DELETE on `holding` + Restrict |
| B6 | **Human-only Remove.** Remove deletes, in one transaction: the position's `change_log` rows → `watchlist_entry` → `bond_position`. Allowed only when no Holding exists. No automatic deletion. | DBC-11, DBC-22, WL-F1..F4 | Remove transaction | Restrict blocks other orders |
| B7 | **Fill-once.** Entered values never change; an empty value may be filled once. Applies to: `bond_position.goal_id`, `planned_amount_minor`, `planned_quantity` (Edit target); `holding.*`; `monthly_payment` recorded fields (`received_minor`, `tds_minor`, `principal_minor`, `credit_on`, `remarks_chip`, `note`, `exit_*`, `recorded_at`) — `payment_type` may change only until recorded. Every fill writes a `change_log` row. | DBC-24, DBC-25 | update API allows only empty → value | trigger BEFORE UPDATE: refuse changing a non-empty value |
| B8 | **Payment recorded as a set.** `received_minor`, `tds_minor`, `principal_minor`, `recorded_at` are all empty or all filled; `principal_minor` ≤ `received_minor` + `tds_minor`; TDS only on interest (TDS ≤ 10% of interest, rounded). | DBC-25, PF-E3 | Payment Edit confirm | CHECK on row |
| B9 | **One payment per holding per month.** | DBC-16 | — | UNIQUE |
| B10 | **Official facts read-only.** `bond_instrument` and `issuer_company` are written only by the fetch merge; every changed value writes an `instrument_change` row. | DBC-15, DBC-28 | merge only | — (single writer) |
| B11 | **History is append-only.** `instrument_change` rows are never updated or deleted; `change_log` rows are never updated (deleted only with their position by B6). | conceptual BR6 | — | triggers BEFORE UPDATE/DELETE |
| B12 | **Raw data kept one day.** Midnight job deletes fetch runs older than today (cascade to snapshots); one `job_run` per type per date. | DBC-14 | job | UNIQUE (job_type, run_on) |
| B13 | **Override pair.** `limit_override_minor` and `limit_override_acknowledged_at` both empty or both set. | DBC-07 | — | CHECK |
| B14 | **Alert targets.** A rating alert names a bond; a payment / maturity reminder names a holding (+ payout_month); a fetch alert names neither. | AL-D3 | raise | CHECK by `alert_type` |
| B15 | **Final exit counts only when recorded** (added in L5). A holding is finished only when a `monthly_payment` row of type Maturity redemption or Early exit has `recorded_at` set. Expected-type schedule rows don't count. | DBC-02, DBC-37 | B1 check | trigger on `bond_position` insert reads recorded rows only |
| B16 | **Early exit clean-up** (added in L5). Recording an Early exit deletes the later *unrecorded* schedule rows of that holding in the same transaction; recorded rows are never deleted. | DBC-38 | Record payment transaction | trigger BEFORE DELETE on `monthly_payment`: refuse when `recorded_at` is set |

## 6. Transactions (all-or-nothing units)

| Unit | Steps |
|---|---|
| Save to Watchlist | B1 check → insert `bond_position` + `watchlist_entry` + `change_log(saved)` |
| Move to Portfolio | B2 check → insert `holding` → set `watchlist_entry.moved_at` → insert `monthly_payment` schedule rows (no amounts) → `change_log(moved)` (+ `limitOverride`) |
| Record payment | B7/B8 checks → fill the payment fields → (Early exit only: delete later unrecorded schedule rows, B16) → `change_log(paymentRecorded)` |
| Remove (human) | B5/B6 → delete `change_log` → `watchlist_entry` → `bond_position` |
| Fetch merge | insert `fetch_run` + `source_snapshot` rows → upsert `issuer_company`, `bond_instrument` → `instrument_change` rows → alerts |
| Midnight clear | `job_run` row → delete old `fetch_run` (cascade) → finish `job_run` |

## 7. Developer decisions (locked 2026-12-10)

1. **"Active" for B1 — CONFIRMED.** A holding stays active (company blocked) while it is On-going, Maturing or Delayed. It stops being active only when its final exit is recorded in Payment Edit: payment type **Maturity redemption** (matured) or **Early exit** (withdrawal — with Exit Date, Liquidation Proceeds, Exit Remarks). Checked against the locked front end: PF-E4 (six payment types) and PF-E9 (exit details). A watching-only entry frees its company when the human removes it. → DBC-02.
2. **Remove leaves no trace — CONFIRMED.** Remove deletes the position's Change Log rows, the Watchlist entry and the Bond Position in one transaction; no "removed" record is kept. → DBC-22.
