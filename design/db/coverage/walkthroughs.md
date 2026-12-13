# Walk-throughs (S4-10.x)

## 1. Every list, report and search traced to its columns (S4-11.1)

| Screen list / report | Relationships walked | Columns shown |
|---|---|---|
| Watchlist ledger (company cards, rows) | bond_position → bond_instrument → issuer_company; ← watchlist_entry; ← holding | company_name, isin, broker_name, offered_yield_percent, quantity, invested_minor, maturity_on |
| Portfolio holdings + filter chips | holding → bond_position → bond_instrument → issuer_company; ← monthly_payment (status) | credit_rating, isin, series, invested_minor, payout block (payout_month, recorded_at) |
| Cashflow matrix (CY) | monthly_payment → holding → bond_position → bond_instrument → issuer_company | payout_month, received_minor, recorded_at, company_name |
| Payments mini-ledger, payment sheet | monthly_payment → holding | cycle_number, payment_type, received_minor, tds_minor, principal_minor, credit_on, remarks_chip |
| Dashboard KPIs, returns ledger, cashflow rhythm | monthly_payment (sums by month), holding | received_minor, tds_minor, payout_month, invested_minor |
| Goals list and detail | goal ← bond_position (goal_id) → holding, monthly_payment | goal_name, monthly_amount_minor, start_on, end_on, goal_status |
| Alerts feed (filter chips, order) | alert → holding / bond_instrument | alert_type, severity, title, message, raised_at, is_read, dismissed_at |
| Search (scope pills, grouped results) | bond_position, holding, goal, bond_instrument, issuer_company | as above |
| History (overflow › View history) | change_log → bond_position; instrument_change → bond_instrument → data_source | action_code, changed_field, old_value, new_value, actor, logged_at / changed_at, source_name |
| Top bar sync, settings rows, About | fetch_run; app_settings; update_check | finished_at, run_outcome; settings columns; check_status, latest_version |

Exports: **none** (no-export ruling). The query shapes and measured plans are in `design/db/physical/P3_indexes.md` (Q1–Q12) and `inputs/inputs_baseline.md` §7.

## 2. Spec examples loaded (S4-11.2)
`design/db/physical/tests/test_p8_examples.py` loads the Given/When/Then examples of the DB requirements as sample rows, through the real migration, with 0 key, null or foreign-key conflicts. Examples used:
- the 8-card portfolio roster (PF-H7);
- the TDS example ₹41,175 + ₹4,575;
- the one-active-ISIN example (DBC-01);
- the early exit (DBC-38);
- the clear-all (DBC-36).

## 3. Edge rows (S4-11.3)
The same test file tries at least 3 edge rows **per entity** (all 17):
1. every optional value empty;
2. every limited text at its maximum length (and one character more, refused);
3. a boundary row: instants at the IST/UTC day boundary, month and leap-day dates, and the maximum children (120 payment rows for a 10-year monthly bond).
Single currency (INR) and single language (English) are recorded in `inputs/inputs_baseline.md` §10, so no other-currency row applies.
