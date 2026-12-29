# L3 — Normalisation record (db-claude lane)

- Date: 2026-12-09 · Input: `design/db/erd/logical_erd.json` v0.2.0 (L2, commit a219dfaf) · Status: **LOCKED 2026-12-09 — F1–F4 applied, F5 withdrawn (developer approved)**
- Method: Codd normal forms (1NF, 2NF, 3NF; BCNF where keys overlap) — Elmasri & Navathe ch. 14, Connolly & Begg Step 2.2.
- Rule applied: a column must depend on **the key, the whole key, and nothing but the key**. A value that can be calculated from other stored values is not stored (it goes stale), unless it is a deliberate snapshot that must not change later — such snapshots are named and justified.

## 1. First normal form (atomic values, no repeating groups)

| Table | Result | Note |
|---|---|---|
| all 17 | PASS | No lists, no numbered column sets (checker B9/B10 pass). |
| `bond_instrument.field_sources` | PASS — documented exception | One JSON document (domain `document`) recording which source supplied each merged field. It is always read and written as a whole, never searched by part. Normalising it into a table (instrument × field × source) adds a table for no query need. Contract `fieldSources` is an object. |
| `instrument_change.old_value/new_value`, `change_log.old_value/new_value` | PASS | Single text values of one changed field (audit trail standard). |

## 2. Second normal form (no partial dependency on part of a composite key)

| Table | Key | Result |
|---|---|---|
| `source_snapshot` | (fetch_run_id, bond_instrument_id, data_source_id) | PASS — every fetched value belongs to one source's answer for one ISIN in one run (the full key). |
| All other tables | single-column `id` (composite business keys are UNIQUE candidates) | PASS — 2NF cannot be broken with a single-column key. |

## 3. Third normal form (no column depends on another non-key column)

| # | Finding | Why it breaks 3NF / is redundant | Proposed fix |
|---|---|---|---|
| **F1** | `monthly_payment.scheduled_gross_minor` and `expected_net_minor` | gross = interest + principal; net = gross − TDS. Stored totals can disagree with their parts. | **Remove both.** Keep `interest_minor`, `principal_minor`, `tds_minor` as required (0 when none). Gross and net are computed — still exact, because they are sums of whole paise (DBC-17 M-4). |
| **F2** | `monthly_payment.is_tds_applied` | Fully determined by `tds_minor > 0`. | **Remove**; computed. |
| **F3** | `holding.interest_payout_minor` | Duplicates the per-cycle amount already stored on each `monthly_payment` row. | **Remove**; the API reads it from the schedule. |
| **F4** | `holding.holding_status` (Danger / Maturing / On-going / Matured) | Depends on today's date vs `maturity_on` and on payment rows — it changes with time, so a stored value goes stale unless a job rewrites it daily. | **Remove; compute at read time** from maturity date, payments and exit rows. |
| **F5** | `alert.severity` | Determined by `alert_type` + `direction` (e.g. rating downgrade → Danger, upgrade → positive, reminder → Reminder; AL-L3). | **Remove; compute** from a fixed mapping in the engine. |

### Checked and kept (not violations)

| Column(s) | Why it stays |
|---|---|
| `source_snapshot` fact columns (same as `bond_instrument`) | Different facts: one source's raw answer for one day (DBC-13), not a copy of the merged value. |
| `source_snapshot.company_name` | Raw value as returned by that source; may differ from `issuer_company.company_name`. |
| `bond_instrument.issuer_company_id` | Foreign key; the issuer code can be read from the ISIN, but the link row holds the company name and the company rules. |
| `monthly_payment.cycle_number`, `payout_month` | Both depend on the full business key (holding + month). |
| `watchlist_entry.moved_at` | A fact about the watchlist phase (when it ended); the holding does not store its creation time. |
| `bond_position.planned_amount_minor` vs `holding.invested_minor` | Different facts: plan vs actual purchase. |
| `app_settings.company_limit_buffer_minor` | Fixed Rs 5,000 today (DBC-05), stored so it can change later without a schema change. |
| Goal health, target, total months, saved amount, pace; bond tenure | Already not stored (L2). |
| `bond_instrument.last_fetched_at` (L6) | Cannot be derived: per-source snapshots are purged daily, so the last successful fetch of this ISIN would be lost. |
| `issuer_company.normalised_name` (L6) | Derived from `company_name`, kept on purpose so the database can enforce B1 mechanism 2; Physical makes it a generated column, so it can never disagree with the name. |
| `bond_instrument.dissenting_rating` (L6) | No longer read since version 3 (CR-031): every rating stands in `instrument_rating`, one row for each sentence of one website in one unbroken run (contract ratingAudit); dropped in a later version. |
| `bond_position.broker_key` (CR-031) | Generated column, so it can never disagree with `broker_name`; one key for the three names of one broker (rule B1). |

### BCNF

No table has overlapping candidate keys; 3NF tables after F1–F5 are also BCNF.

## 3a. Revision after checking the front-end design (2026-12-09)

Evidence: PF-E1..E7 (Payment Edit sheet), PF-H3/H4 (status pills), design note 9 ("due amounts unknown — user enters paid manually; amounts only in paid cells"), AL-L3/AL-X2 (severity), legacy `src/status.py` (status computed, not stored).

| # | Revised proposal |
|---|---|
| F1 | Store what the user CONFIRMS in the Payment Edit sheet: bank amount received (exact), payment type (auto-matched, user-changeable, PF-E4), TDS amount (10% of interest only, rounded once at confirm, PF-E3), principal part. Compute exactly by addition: gross = received + TDS; interest = gross − principal. The Scheduled Gross / Expected Net shown as a hint (PF-E1/E2) is computed from the bond facts at read time — it is only a matching hint and is not stored. Columns removed: scheduled_gross_minor, expected_net_minor, interest_minor. |
| F2 | Unchanged — the 10%/0% toggle equals TDS > 0. |
| F3 | Unchanged — expected interest per cycle is computed from face value x quantity x coupon / cycles. |
| F4 | Unchanged — status computed at read time, the same way legacy `src/status.py` did (paid months vs today + credit day). |
| F5 | **WITHDRAWN — keep `alert.severity`.** An alert is a historical event; its severity is recorded as it was when raised (event-log practice), so a later rule change never rewrites past alerts. |

## 4. Effect of F1–F5

- Columns: 177 → 171 (−6: scheduled_gross, expected_net, interest, is_tds_applied, interest_payout, holding_status). Tables unchanged (17).
- Contract: no change. The API still returns `scheduledGross`, `expectedNet`, `tdsApplied`, `interestPayout`, `status`, `severity` — computed by the engine instead of read from a column.
- Requirements: DBC-16 wording "suggested amount" now means interest + principal − TDS, computed.

## 5. Open questions carried from L2 (developer)

1. Should a `bond_instrument` row be kept for an ISIN that was only looked up and never saved?
2. ~~Is quantity always a whole number of units?~~ **Closed: yes — DBC-33 (whole units, industry standard).**

## 6. Lock record (developer 2026-12-09)

- F1, F2 LOCKED — match the confirmed Payment Edit design (PF-E1..E7).
- F3 LOCKED — the official inputs (face value, coupon rate, interest frequency, maturity) come from web scraping (NSDL corporate bond master provides `coupon_rate`, `face_value`, `interest_frequency`, `maturity_date`); no official source in the contract provides a per-holding payout amount, because it depends on the user's quantity. The suggestion is calculated from those official facts and shown as a hint only; the bank amount the user records is the truth.
- F4 LOCKED — holding status computed by the backend engine, not stored in the database.
- F5 withdrawn — `alert.severity` stays (historical event snapshot).
- Logical model v0.3.0: 17 tables, 171 columns.

## 7. Per-table normal-form check, 1NF → 4NF (checklist S7-7.8, S7-7.11, S7-7.12, S7-7.17; logical v0.6.0)

Method: for every table the functional dependencies are written from the business rules (L4 §3, §5) and the glossary, not from sample rows; they are listed per table in `design/db/dictionary.md` (generated). The closure of each candidate key is the whole row (each key determines every other column), and no non-key column or column set determines another column except the generated `normalised_name` (register D1 below). 4NF: a table breaks 4NF only if it holds two independent multi-valued facts about the same key; no table here holds any multi-valued fact (lists live in their own child tables: payments, changes, alerts, snapshots).

| Table | 1NF (atomic, no repeats) | 2NF (no partial key dependency) | 3NF (no transitive dependency) | BCNF (every determinant a key) | 4NF (no independent multi-valued facts) | Highest |
|---|---|---|---|---|---|---|
| data_source | yes | yes (single-column key) | yes | yes | yes | 4NF |
| app_settings | yes | yes | yes | yes | yes | 4NF |
| update_check | yes | yes | yes | yes | yes | 4NF |
| issuer_company | yes | yes | yes on base columns; `normalised_name` is generated from `company_name` (D1) | yes on base columns | yes | 4NF (D1 kept) |
| bond_instrument | yes (`field_sources` is one JSON document read whole, conventions §3) | yes | yes (F1–F5 removed the derivable totals) | yes | yes | 4NF |
| goal | yes | yes | yes | yes ({goal_name, start_on, end_on} and {id} are keys) | yes | 4NF |
| bond_position | yes | yes | yes | yes | yes | 4NF |
| watchlist_entry | yes | yes (key = bond_position_id) | yes | yes | yes | 4NF |
| holding | yes | yes (key = bond_position_id) | yes (F3, F4 removed) | yes | yes | 4NF |
| monthly_payment | yes | yes: `cycle_number` depends on the whole key {holding_id, payout_month} | yes (F1, F2 removed) | yes | yes | 4NF |
| alert | yes | yes | yes: `severity` is stored as the raised value (DBC-30), not re-derived | yes | yes | 4NF |
| fetch_run | yes | yes | yes | yes | yes | 4NF |
| feedback_outbox | yes | yes | yes | yes | yes | 4NF |
| source_snapshot | yes | yes: every fact depends on the whole key {fetch_run_id, bond_instrument_id, data_source_id} | yes | yes | yes | 4NF |
| job_run | yes | yes | yes | yes | yes | 4NF |
| change_log | yes | yes | yes | yes | yes | 4NF |
| instrument_change | yes | yes | yes | yes | yes | 4NF |

**5NF / join dependency (S7-7.16):** `source_snapshot` is the only table with three links (fetch run, bond, data source). Its facts are one source's answer for one bond in one fetch — a single ternary fact that cannot be rebuilt by joining any two-way projections (the answer depends on all three together), so it has no join dependency beyond its key and is in 5NF. No other table holds a many-to-many-to-many fact.

## 8. Anomaly check per table (checklist S7-7.15)

Each table was walked for the three anomalies with the edge rows of `tests/integration/test_p8_examples.py` (≥ 3 per entity, same keys and rules as this model):

| Anomaly | Result | Why |
|---|---|---|
| Insert | none | no table needs an unrelated fact to insert a row: a bond instrument is saved bare (DBC-39), a position without a goal, a holding without payments |
| Update | none | every fact is stored once (one home per fact, conceptual §6); totals and statuses are computed (DBC-31), so no second copy can drift |
| Delete | none | removing a watching position removes its own rows (B6); with the last position the bond goes too, with its facts, ratings and history (DBC-32, CR-041); while the bond is in use nothing of it is deleted (B5, B11) |

## 9. Denormalisation register (checklist S7-7.18)

| # | Kept derived value | Source | How it stays in sync | Drift check | Gain |
|---|---|---|---|---|---|
| D1 | `issuer_company.normalised_name` | `company_name` | Physical: a GENERATED column, so the database computes it; it cannot be written by hand | none needed (cannot drift); `test_p2_rules` checks B1 mechanism 2 | lets the database enforce B1 (same company by name) with a UNIQUE index instead of trusting the engine |

The other "checked and kept" items in §3 (`last_fetched_at`, the rows of `instrument_rating`, `company_limit_buffer_minor`, snapshot fact columns, `alert.severity`) are **not** denormalisations: each is its own fact that cannot be derived after the raw-data purge or the raise time (reasons in §3). No table is below 3NF, so no denormalisation ADR is needed.
