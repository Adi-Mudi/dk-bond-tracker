# Front-end checklist batch 2 (S2 Inputs), round 2, and the Developer's decisions

READ-ONLY. Never move HEAD in the main folder; work in a clone under /tmp if you need to run something.
1. Round 1 fixes: `batch02-inputs.json` (1.2, 2.4, 6.1 now partial; `round_1.dispositions`) and `fe-design-record.json` › inputs. Are all your findings fixed? Re-judge the 39 rows.
2. The Developer answered the gaps report (`decisions-2026-12-17.md`). Check that each answer is applied correctly and nowhere contradicted:
   - PRD / RTM: AF-A2, DB-A1, GL-04, ST-A1, ST-A2, AB-A2, SE-R6, AF-A12, AF-A13, ST-X7, ST-X8; totals; no "12-digit" and no live export requirement left outside the locked screens, history and superseded files.
   - Contract CR-API-06 (wording only), integration catalog, database CR-012 (coverage only: formulas in `design/db/coverage/definitions.py`, 24 newly mapped fields), back end CR-BE-L-04 (`gen_coverage.py` now takes the operations from the audited RTM; SearchService projections; `gen_plans.py` NOT_OWN_TABLES).
   - Locks: `python3 -B tools/versioning/check_locks.py`, `design/backend/tools/check_locks.py --check`, `contracts/locks/check_contract_lock.py --check`, all generators with `--check`.
3. `docs/planning/app-navigation.yaml` and `.html`: is every screen and way between screens true to the locked screens and requirements? Is one missing?
4. New points FE-S-04, FE-S-05, FE-S-06: true, fair and clearly worded? (Is the menu behind "More" really drawn nowhere?)

Reply: audited commit; disagreed rows; findings table (id, REAL / MINOR, what, evidence, fix); counts; last line TAG … PASS / PASS-WITH-MINORS / FAIL.

## Round 3 (after AGY's round 2)
Fixed: s5 lock version form; `verification-trace.csv` regenerated; navigation routes added (+ on Dashboard and Portfolio, five ways out of Search, Read Advisory, Watched bond, the full Watchlist menu); numbers in row 1.2. New: FE-S-07 (View history and Edit target have no screen; the locked notes mark them open); SE-R3 and SE-R5 no longer show an amount beside the dots (they contradicted SE-R6).
Check only these changes and anything they could break.
