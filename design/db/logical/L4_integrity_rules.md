# L4 — Integrity rules (db-claude lane)

- Date: 2026-12-10 · Input: logical v0.3.0 (L3 locked, commit 56bb1f69) · Status: **LOCKED 2026-12-10** (developer decisions in §7) · **L6 audit fixes applied 2026-12-10** (logical v0.5.0, §8)
- Method: Connolly & Begg Step 2.4 (integrity constraints: required data, domains, entity, referential, general/business), Elmasri & Navathe ch. 5.
- Each rule names WHERE it is enforced. Two layers, both always on:
  - **DB** — the database itself refuses bad data (constraint or trigger, written in Physical/SQLite). Protects against any code bug.
  - **ENGINE** — the Python backend checks first and returns the friendly error the front end already shows.
- Requirement links: `docs/planning/db_claude_core_rules_psrs_20261209.json` (DBC-xx).

## 1. Required data (NOT NULL)

Set column by column in `logical_erd.json` (L2/L3). Rule of thumb used: a value that must exist at creation is required; a value that arrives later (received amount, exit date, override, fetched facts, company name) is optional until it arrives. **A failed or empty fetch never blocks Save** (AF-02, WL-X5): the ISIN alone is enough, because the issuer code comes from the ISIN itself; company name and facts are filled by a later fetch or the bundled CC0 snapshot (AF-11).

## 2. Domain rules (allowed values) — DB: CHECK

| Domain | Columns | Allowed values |
|---|---|---|
| ISIN | `bond_instrument.isin` | 12 chars, uppercase, `^[A-Z]{2}[A-Z0-9]{9}[0-9]$` (contract `Isin`) |
| Issuer code | `issuer_company.issuer_code` | 4 chars, uppercase letters/digits |
| Month | `monthly_payment.payout_month`, `alert.payout_month` | `YYYY-MM`, month 01–12 |
| Money | every `*_minor` | whole number ≥ 0 (paise) |
| Percent | `coupon_percent`, `offered_yield_percent` | 0–100, max 4 decimals |
| Counts | `quantity`, `planned_quantity` ≥ 1 · `credit_day` 1–31 · `cycle_number` ≥ 1 · `priority_rank` ≥ 1 · `sources_ok`, `sources_failed`, `rows_purged` ≥ 0 · `notification_retention_days` 1–365 (empty = never purge) · `watchlist_auto_delete_days` 0–90 | |
| Contract value lists | `issuer_type` (IssuerType) · `payout_cycle` (PayoutCycle) · `rating_agency` (RatingAgency) · `listing_status` (ListingStatus) · `payment_type` (PayoutType) · `remarks_chip` (RemarksChip) · `exit_reason_chip` (ExitReasonChip) · `goal_status` (GoalStatus) · `severity` (AlertSeverity) · `direction` (upgrade/downgrade) · `lock_timeout` · `snapshot_status` · `check_status` | exactly the signed contract enum values (DBC-20) |
| Internal value lists | `liquidity_grade` {liquid, active, thin, noTrades} · `fetch_outcome` {ok, notFound, error, timeout} · `trigger_code` {isinEntry, refreshIcon} · `run_outcome` · `job_type` {rawDataClear, watchlistExpiry (CR-010)} · `send_status` {pending, sent, failed} · `actor` {user, job} · `action_code` {saved, moved, fieldFilled, limitOverride, paymentRecorded} (no `removed`: Remove leaves no trace) · `alert_type` {ratingChange, paymentDue, paymentDelayed, maturityNear, fetchFailed} | fixed lists, camelCase like the contract |
| Dates | `end_on` > `start_on` (goal) · `maturity_on` ≥ `start_on` (bond) · `finished_at` ≥ `started_at` (runs) | |

## 3. Entity integrity (keys) — DB

| Rule | Where |
|---|---|
| Every table has a primary key; ULID `id`, or the supertype key for subtypes, or the 3-part key for `source_snapshot` | PK |
| Business keys unique: `isin`, `issuer_code`, `source_code`, (goal name + dates), (holding + payout_month), (job type + date), `fetch_run.started_at`, `idempotency_key`, `install_key`, (instrument + field + time), (position + action + **field** + time), (instrument + broker + saved time), alert (type + holding + payout_month) | UNIQUE |
| Single-row tables `app_settings`, `update_check`: exactly one row | CHECK on fixed key + UNIQUE `install_key` |
| Optional columns inside unique keys (`change_log.changed_field`, `alert.holding_id` / `payout_month`) | Empty values do not clash (SQL standard). Intended: a rating / fetch alert (no holding) may repeat; a reminder is unique per holding + month + type (B14) |

## 4. Referential integrity (links) — DB: FOREIGN KEY

| Link | On delete |
|---|---|
| 13 of the 14 links | **Restrict** — a parent with children cannot be deleted |
| `source_snapshot` → `fetch_run` (the 14th) | **Cascade** — only if a run is ever deleted. The midnight clear deletes `source_snapshot` rows directly; `fetch_run` rows are kept (B12) |
| `bond_instrument.issuer_company_id` | must equal the company whose `issuer_code` = ISIN characters 4–7 (ENGINE at merge; DB CHECK via trigger) |

## 5. Business rules (cross-row / cross-table)

| # | Rule | Req | ENGINE | DB (Physical) |
|---|---|---|---|---|
| B1 | **One bought bond per company** (changed by CR-016). Same company = same issuer code OR same normalised name. While the company has a bought bond without a recorded final exit, every bond of the company is refused on the Watchlist. While nothing is bought, the Watchlist takes the same ISIN once per broker (capitals and outer spaces do not count; no broker counts as one broker; "Zerodha", "Kite" and "Zerodha-Kite" are one broker, `bond_position.broker_key`, CR-031); another ISIN of the company is refused. Refusals use the existing duplicate-company error. Mechanism 2 uses the stored `issuer_company.normalised_name`. | DBC-01..03, AF-04 | check before save | triggers on `bond_position` insert and on a broker name filled later |
| B2 | **Company limit.** At Move: `invested_minor` ≤ (`limit_override_minor` if set, else `app_settings.company_limit_minor`) + `company_limit_buffer_minor`. Above it the Move is refused until an acknowledged override is set on THIS position (override + `limit_override_acknowledged_at` set together, logged). Never carries over. | DBC-04..08 | check at Move | trigger on `holding` insert |
| B3 | **One purchase per position; no re-buy.** A position has at most one Holding (1:1 key). | DBC-10 | — | PK on `holding` |
| B4 | **Move is one-way and ordered.** A Holding may be created only for a position whose Watchlist entry exists; `watchlist_entry.moved_at` is set in the same transaction; no path back. | conceptual BR4 | Move transaction | trigger: `moved_at` write-once |
| B5 | **Holding permanent.** A Holding row can never be deleted; a position with a Holding can never be removed. | DBC-23 | Remove disabled | trigger BEFORE DELETE on `holding` + Restrict |
| B6 | **Human-only Remove.** Remove deletes, in one transaction: the position's `change_log` rows → `watchlist_entry` → `bond_position`. Allowed only when no Holding exists. No automatic deletion. | DBC-11, DBC-22, WL-F1..F4 | Remove transaction | Restrict blocks other orders |
| B7 | **Fill-once.** Entered values never change; an empty value may be filled once. Applies to: `bond_position.goal_id`, `planned_amount_minor`, `planned_quantity`, `broker_name`, `offered_yield_percent`, `source_note` (Edit target); never changes: `bond_position.bond_instrument_id`, `saved_at`; `holding.*`; `monthly_payment` recorded fields (`received_minor`, `tds_minor`, `principal_minor`, `credit_on`, `remarks_chip`, `note`, `exit_*`, `recorded_at`) — `payment_type` may change only until recorded. Every fill writes a `change_log` row. | DBC-24, DBC-25 | update API allows only empty → value | trigger BEFORE UPDATE: refuse changing a non-empty value |
| B8 | **Payment recorded as one of two sets** (by `payment_type`). Not recorded: all amount and exit fields empty, `recorded_at` empty. **Regular** (5 types): `received_minor`, `tds_minor`, `principal_minor`, `remarks_chip`, `recorded_at` filled; exit fields empty; `principal_minor` ≤ `received_minor` + `tds_minor`; TDS only on interest (≤ 10% of interest, rounded once). **Early exit**: `exit_on`, `liquidation_proceeds_minor`, `exit_reason_chip`, `exit_remark`, `recorded_at` filled; regular amounts empty (PF-E9: mutually exclusive with a regular save). | DBC-25, PF-E3, PF-E9 | Payment Edit confirm | CHECK on row by `payment_type` |
| B9 | **One payment per holding per month.** | DBC-16 | — | UNIQUE |
| B10 | **Official facts read-only.** Facts on `bond_instrument` and the name on `issuer_company` are written only by the fetch merge (Save may create the bare ISIN / issuer-code rows, never facts); every changed value writes an `instrument_change` row. | DBC-15, DBC-28 | merge only | — (single writer) |
| B11 | **History is append-only.** `instrument_change` rows are never updated; of `instrument_rating` only `last_seen_at` moves, never back (CR-031); both are deleted only together with a bond that nobody holds or watches (DBC-32, CR-041); `change_log` rows are never updated (deleted only with their position by B6). | conceptual BR6, DBC-32 | — | triggers BEFORE UPDATE/DELETE |
| B12 | **Raw data kept one day.** Midnight job deletes `source_snapshot` rows older than today; `fetch_run` rows are kept (small) so the last-synced time and the red failure state survive (AF-A3..A5, getSyncState); one `job_run` per type per date. | DBC-14 | job | UNIQUE (job_type, run_on) |
| B13 | **Override pair.** `limit_override_minor` and `limit_override_acknowledged_at` both empty or both set. | DBC-07 | — | CHECK |
| B14 | **Alert targets.** A rating alert names a bond; a payment / maturity reminder names a holding (+ payout_month), at most one per holding + month + type; a fetch alert names neither. Contract `alert.bondId` = the instrument's current position. | AL-D3 | raise | CHECK by `alert_type` + UNIQUE |
| B15 | **Final exit counts only when recorded** (added in L5). A holding is finished only when a `monthly_payment` row of type Maturity redemption or Early exit has `recorded_at` set. Expected-type schedule rows don't count. | DBC-02, DBC-37 | B1 check | trigger on `bond_position` insert reads recorded rows only |
| B16 | **Early exit clean-up** (added in L5). Recording an Early exit deletes the later *unrecorded* schedule rows of that holding in the same transaction; recorded rows are never deleted, and **earlier** unpaid months stay (they are real missed payments). | DBC-38 | Record payment transaction | trigger BEFORE DELETE on `monthly_payment`: refuse when `recorded_at` is set |
| B17 | **Nothing after a final exit** (added by CR-011). Once a holding has a recorded final exit (Maturity redemption or Early exit), no payment for a **later** month can be recorded and no second final exit can be recorded; late recording of an **earlier** month stays allowed. Credit date and note stay empty until the payment is recorded. | DBC-37 | Record payment transaction | triggers BEFORE INSERT / BEFORE UPDATE OF recorded_at on `monthly_payment` (`tr_monthly_payment_bi_b17`, `tr_monthly_payment_bu_b17`); `ck_monthly_payment_recorded_at` |
| B18 | **A Move keeps only the bought entry** (added by CR-016). When a Holding is created, the other watching entries of the same ISIN are removed in the same transaction, with their history. A refused Move removes nothing. | DBC-10 | Move transaction | trigger on `holding` insert |

### 5a. What each refusal returns (checklist S7-8.4)

Contract errors are the Problem shape of `contracts/openapi.yaml` (`code` = validationError · conflict · notFound …). The engine checks first and returns this error; the database rule is the backstop (a trigger RAISE is mapped to the same error).

| Rule | Operation | HTTP · Problem code | Message / requirement |
|---|---|---|---|
| B1, B15 | createBond | 409 · conflict | existing duplicate-company error (AF-04, DBC-01..03) |
| B2, B13 | moveBond | 409 · conflict | over the company limit until an acknowledged override is set (DBC-04..08) |
| B3, B4 | moveBond | 409 · conflict | move transition invalid for the current state (already holding) |
| B5, B6 | deleteWatchBond | 409 · conflict | held positions are never deleted (FEAT-037, SEC-16) |
| B7 | updateBond | 400 · validationError | attempt to change a filled or server-managed field (fill-once, DBC-24) |
| B8, R-MONEY | createPayment, updatePayment | 400 · validationError | wrong payment set for the type, or an amount that is not whole paise ≥ 0 (DBC-25, DBC-17) |
| B9 | createPayment, updatePayment | 409 · conflict | a row for this (bond, month) already exists |
| B10, B11, B12, B14, B16 | — (engine only: fetch merge, midnight job, alert raise, record-payment transaction) | no API path can break them; a trigger RAISE inside the engine is an internalError (500) and is logged | DBC-15/28, DBC-14, AL-D3, DBC-38 |

## 6. Transactions (all-or-nothing units)

| Unit | Steps |
|---|---|
| Save to Watchlist | B1 check → if absent, insert `issuer_company` (issuer code from the ISIN; name if known) + `bond_instrument` (ISIN; facts if fetched) → insert `bond_position` + `watchlist_entry` + `change_log(saved)`. Works offline / not found (AF-02). |
| Move to Portfolio | B2 check → insert `holding` → set `watchlist_entry.moved_at` → insert `monthly_payment` schedule rows (no amounts) → `change_log(moved)` (+ `limitOverride`) |
| Record payment | B7/B8 checks → fill that month's schedule row, or insert a row when none exists (off-cycle Early exit) → (Early exit only: delete later unrecorded schedule rows, B16) → `change_log(paymentRecorded)` |
| Remove (human) | B5/B6 → delete `change_log` → `watchlist_entry` → `bond_position` |
| Fetch merge | insert `fetch_run` + `source_snapshot` rows → upsert `issuer_company` (name + normalised name), `bond_instrument` (facts) → `instrument_rating` (every rating sentence of every website: a new row, or the last time of one that goes on; CR-031) → `instrument_change` rows → alerts; the raw answers of earlier days are cleared afterwards in a transaction of their own |
| Midnight clear | `job_run` row → delete `source_snapshot` rows older than today → finish `job_run` (fetch_run kept) |

## 7. Developer decisions (locked 2026-12-10)

1. **"Active" for B1 — CONFIRMED.** A holding stays active (company blocked) while it is in Danger, Maturing or On-going. It stops being active only when its final exit is recorded in Payment Edit: payment type **Maturity redemption** (matured) or **Early exit** (withdrawal — with Exit Date, Liquidation Proceeds, Exit Remarks). Checked against the locked front end: PF-E4 (six payment types) and PF-E9 (exit details). A watching-only entry frees its company when the human removes it. → DBC-02.
2. **Remove leaves no trace — CONFIRMED.** Remove deletes the position's Change Log rows, the Watchlist entry and the Bond Position in one transaction; no "removed" record is kept. → DBC-22.

## 8. L6 dual-audit fixes (2026-12-10)

- Inputs: AGY (15 findings) and OpenCode (24 findings), both FAIL with no BLOCKER. Reports are in `design/db/logical/L6_audit/`.
- **Applied** (logical v0.5.0, 175 → 177 columns):
  - `change_log` key includes `changed_field`;
  - B8 split into regular / early-exit sets;
  - midnight keeps `fetch_run`;
  - `bond_instrument.dissenting_rating` added;
  - `issuer_company.normalised_name` added;
  - one reminder per holding + month + type;
  - B7 lists every `bond_position` column;
  - `removed` dropped from `action_code`;
  - code lists in camelCase;
  - a failed fetch never blocks Save (AF-02, WL-X5), so `issuer_company.company_name` and `bond_position.broker_name` are optional;
  - credit-day fallback (holding → instrument → maturity day);
  - documentation clean-up.
- **Physical rule recorded:** `created_at` / `updated_at` technical columns are added to every mutable table (contract `updatedAt`).
- **Rejected:** AGY #10 (delete *earlier* unrecorded months on Early exit). Those are real missed payments and must stay visible.
- **Accepted as-is (minor):**
  - OpenCode #15: the `bond_position` key that includes `saved_at` is harmless and kept for the checker.
  - OpenCode #17: `bond_instrument.last_fetched_at` is kept, because snapshots are purged so it cannot be derived (recorded in L3).
