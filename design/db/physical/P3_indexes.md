# P3 — Indexes (db-claude lane)

- Date: 2026-12-10 · Status: **COMPLETE** · Physical ERD v0.3.0
- Method: Connolly & Begg Step 4 ("analyse transactions → choose indexes → estimate cost"). SQLite docs: query planner, partial indexes, EXPLAIN QUERY PLAN.
- Rule used: **measure, don't guess.** An index costs space and slows every write, so it is added only when a real screen query shows a full scan or an extra sort step, and measuring proves the gain.
- Checker 0 errors · tests: `python3 -m unittest design/db/physical/tests/test_p2_rules.py design/db/physical/tests/test_p3_indexes.py` → **38 pass**.

## 1. Workload (what the screens actually ask)
Tool: `design/db/physical/tools/p3_workload.py`. The heavy-but-realistic volume:
- 400 companies, bonds and positions;
- **250 holdings × 10 years = 30,000 payment rows**;
- 5,400 alerts;
- 20,000 change-log rows.

| # | Screen / rule | Query | Contract operation |
|---|---|---|---|
| Q1 | Engine company-name lookup: pre-save duplicate check (friendly AF-04 error) and fetch-merge company match (P7: the B1 trigger itself reads `v_bond_position` since P4) | company by `normalised_name` | createBond, lookupIsin |
| Q2 | Cashflow matrix | payments of one calendar year | getCashflowMatrix |
| Q3 | Next payout / full schedule / due & danger | **unpaid** rows from a month, in date order | getDashboard, getPayoutSchedule |
| Q4 | Returns ledger | received + TDS per month | getDashboard |
| Q5 | Bond detail payments | rows of one holding | getPayments |
| Q6 | Alert feed (after Clear all) | newest alerts after the cleared-at time | getAlerts |
| Q7 | Alert retention purge | alerts older than N days | midnight job |
| Q8 | View history | log of one position | getBondHistory |
| Q9 | ISIN lookup / duplicate | bond by ISIN | lookupIsin |
| Q10 | Top-bar sync state | latest fetch run | getSyncState |
| Q11 | Goal detail | positions of one goal | getGoalDetail |
| Q12 | Watchlist list | watching positions | getBonds |

## 2. Before P3 (P1/P2 keys only)
Q5, Q8, Q9, Q10, Q11 and Q12 were already served by existing keys and foreign-key indexes, all ≤ 0.2 ms. The query plans showed full **scans** or extra **sorts** in Q1, Q3, Q4, Q6 and Q7.

## 3. Candidates measured (EXPLAIN QUERY PLAN + average of 50 runs)

| Candidate index | Query | Before | After | Decision |
|---|---|---|---|---|
| `ix_issuer_company_normalised_name` | Q1 | scan, 0.017 ms | index, 0.002 ms | **KEEP**: B1 runs on every Save; 8× faster |
| `ix_monthly_payment_open` = `payout_month WHERE recorded_at IS NULL` (**partial**: only unpaid rows) | Q3 | scan + sort, 1.78 ms | index, no sort, **0.011 ms** | **KEEP**: 160× faster, and tiny because paid rows are not in it |
| `ix_alert_raised_at` | Q6 / Q7 | scan + sort 0.84 ms / scan 0.24 ms | 0.021 / 0.029 ms | **KEEP**: 40× / 8× faster |
| `ix_monthly_payment_payout_month` (plain) | Q2 / Q4 | 2.29 / 6.26 ms | 2.30 / **10.0 ms** | **REJECTED**: no gain for a year (3,000 rows are read anyway), and the returns ledger got **slower** |

Final measurement: Q1 0.003 · Q2 2.1 · Q3 0.012 · Q4 6.4 · Q6 0.021 · Q7 0.029 ms. Every screen query is under 7 ms at heavy volume.

## 4. Result
- **3 indexes added** (24 total, counting the keys and foreign-key indexes from P1).
- The partial index is stored in the diagram as an index with a `where` condition. DrawDB keeps it through import and export (verified), and `tools/gen_ddl.py` writes `CREATE INDEX … WHERE recorded_at IS NULL`.
- **Rule for the engine:** "unpaid months" queries must include `recorded_at IS NULL` literally. That is how SQLite knows it can use the partial index.
- Not indexed on purpose:
  - free-text search (`LIKE '%x%'` can't use a normal index, and the tables are small);
  - goal status, send status (a handful of rows);
  - `source_snapshot.fetched_at` (only one day of data, deleted nightly).
- Statistics (`ANALYZE` / `PRAGMA optimize`) are set in P5 so the planner keeps choosing well as data grows.

## 5. Tests
`design/db/physical/tests/test_p3_indexes.py` checks the query plan, so if a later change breaks an index the test fails:
- B1 name match uses its index;
- unpaid months use the partial index with **no sort step**;
- feed and purge use the alert-time index;
- payments of one holding use the business key;
- ISIN lookup uses its unique index.

Next: **P4, calculated data and views.**
