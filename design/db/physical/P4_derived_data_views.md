# P4 — Calculated data, views and denormalisation (db-claude lane)

- Date: 2026-12-10 · Status: **COMPLETE** · Physical ERD v0.4.0 + `design/db/physical/P4_views.sql`
- Method: Connolly & Begg Step 3.2 (derived data: store or calculate?), Step 5 (user views), Step 7 (controlled denormalisation).
- Inputs: DBC-27 (suggested payout is a hint), DBC-29 (holding status calculated), DBC-31 (calculated values never stored), contract `payment.json` / `bond.json` / `goal.json`, P3 measurements.
- Tests: `python3 -m unittest tests/integration/test_p2_rules.py tests/integration/test_p3_indexes.py tests/integration/test_p4_views.py` → **46 pass**.

## 1. Decision rule for every calculated value
Connolly & Begg 3.2: store a derived value only if it is **expensive** to calculate, **read often**, and its inputs **rarely change**. P3 measured every screen query under 7 ms at heavy volume, so **nothing qualifies: every value is calculated when read.** This matches DBC-31.

Where it is calculated:
- **SQL view**, when the value is pure arithmetic or state on stored columns. It is defined once and shared by the API, the engine and the B1 trigger.
- **Python engine**, when the value depends on **today**, on the cycle/schedule context, or on presentation. It can be unit-tested, and it matches the legacy `src/status.py` reference.

## 2. Catalogue (every calculated value the contract returns)

| Value (contract field) | Where | Formula / inputs |
|---|---|---|
| `watchState` | **v_bond_position** | holding row exists → `holding`, else `watching` |
| active for B1, final exit | **v_bond_position** | watching and unmoved, or holding without a **recorded** maturity redemption / early exit (B15) |
| `paid` | **v_payment** | `recorded_at IS NOT NULL` |
| gross | **v_payment** | received + TDS |
| `interest` | **v_payment** | gross − principal (TDS applies to this part only) |
| `tdsApplied` | **v_payment** | TDS > 0 |
| holding `status` (Danger with its reason / Maturing / On-going / Matured) | engine | paid months vs **today** + credit day (holding → official → maturity day), like legacy `status.py` (DBC-29) |
| `scheduledGross`, `expectedNet`, `interestPayout` (suggestion) | engine | official face value × quantity × coupon ÷ cycles per year; net = gross − 10% TDS, rounded once (DBC-27) |
| `tenureMonths` | engine | months from start to maturity |
| `maturity` (amount) | engine | face value × quantity |
| value per unit | engine | Target Invested ÷ Planned Quantity (WL-C12) |
| `creditDay` (always returned) | engine | holding → official → day of maturity date (L6) |
| next payout, cashflow cell kind, payout block label | engine | schedule rows + today |
| goal `totalMonths`, `targetAmount`, `savedAmount`, `completedMonths`, `missedMonthsCount`, `health`, `paceText` | engine | goal dates × monthly amount, linked positions, today (GL-14/15) |
| returns overview, `percentReturned`, `xirrPercent` | engine | sums of recorded payments vs invested; XIRR over dated cash flows |
| dashboard KPIs, counts, chip counts | engine | SQL aggregates (COUNT / SUM) run by the engine over the views |
| `duplicateInWatchlist`, `existingBroker` (lookup) | engine over **v_bond_position** | an active position of the same company |
| rating audit state | engine | the rows of `instrument_rating` compared (CR-031) |
| value that counts for a saved bond | view `v_bond_fact` | the own value of the owner, else the value of the website (CR-031, FEAT-242); the asset cover is empty while an own value of Security stands (CR-042) |

Kept as **stored** on purpose, justified in L3/L6: `issuer_company.normalised_name` (generated, so it can never disagree), `bond_instrument.last_fetched_at` and `instrument_rating` (can't be rebuilt after the raw-data purge), `alert.severity` (a historical event).

## 3. The "today" rule
- **Views never use `now` / `date('now')`.** A test enforces this. SQLite's `now` is UTC, but the user's "today" and "midnight" are the **device-local date** (India: IST, UTC+5:30). Between 00:00 and 05:30 IST the UTC date is still yesterday, so a UTC-based status would be wrong for 5½ hours every night.
- The engine works out today from the device time zone and passes it **as a parameter** to any query that needs it.
- Instants stay UTC epoch ms (P0); calendar dates (`_on`, `payout_month`) are local dates.

## 4. Views (`design/db/physical/P4_views.sql`)

| View | Purpose | Columns | Used by | Owner |
|---|---|---|---|---|
| `v_bond_position` | one definition of a position's phase and "active" (B1, B15) | position id, instrument, ISIN, company, normalised name, broker, goal, saved time, **watch_state**, **has_final_exit**, **is_active** | getBonds, search, lookup duplicate check, dashboard counts, **the B1 trigger** | Developer (data owner); maintained by the db-claude lane |
| `v_payment` | calculated payment values, never stored (DBC-25/26/31) | every payment column + **is_paid**, **gross_minor**, **interest_minor**, **is_tds_applied** | getPayments, payment mini-ledger, returns ledger | Developer (data owner); maintained by the db-claude lane |

No materialised views (SQLite has none; nothing needs one at this volume).

- **The B1 trigger now reads `v_bond_position`**, so "active" has a single definition shared by the rule and the screens. It was re-tested: all B1 cases pass. Cost measured: a Save with 400 active positions takes **0.19 ms**.
- Build order is now **tables → views → triggers** (the generator, the tests and later the Liquibase changelog follow it).
- DrawDB cannot draw views, so they live in the SQL file, like the triggers.

## 5. Denormalisation (Step 7): none
No table was merged and no value was copied for speed: every measured query is fast (P3), and the data volume is that of a single person. If a real-device query ever exceeds **50 ms**, P3's workload tool is rerun and only that query is tuned, with the change recorded.

## 6. Tests (`test_p4_views.py`, 8 tests)
- **Lifecycle:** watching → held with only an expected exit (still active) → recorded maturity redemption (finished, company freed).
- **Payment arithmetic, with the front-end example numbers:**
  - ₹41,175 + ₹4,575 TDS = ₹45,750 gross and interest;
  - redemption: ₹50,41,175 + ₹4,575 − ₹50,00,000 principal → interest ₹45,750;
  - no TDS;
  - an unrecorded row.
- **Views are read-only.**
- **No `now` in any view.**

Next: **P5, security and storage.**

## 7. P7 update (dual audit)
- `is_active`: a position that is not held is active unless its watchlist row is moved. A position still being saved, with no watchlist row yet, also counts, so B1 cannot be bypassed (AGY#2).
- Contract mapping for `v_payment` (OC#8):
  - the view keeps "not known yet" as empty (NULL);
  - the engine maps it for `payment.json`: unpaid or exit rows give `tdsApplied = false`, and `amount` = received for a paid row or 0 for an unpaid one.
  - The database never invents a 0.
