# Batch 3 (Select, S5) — one merged findings list with dispositions (S5-11.6, S5-11.7)

Rounds: old checklist round 1 + R2 (AGY + OpenCode, `reports/batch03_agy.txt`, `batch03_opencode.txt`, `batch03_r2_agy.txt`; fixed in `e50bd5ab`; record `docs/reviews/2026-12-10-db-select-conventions-review.md`) · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch03_v2_agy.txt` (FAIL 62/19/1/6). The OpenCode report for the updated checklist was not received (OpenCode Go monthly limit); it is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1 | S5-11.10 | no hand-over list | **fixed**: §10 hand-over list S1–S10 with target subtabs | conventions.md §10 |
| 2 | S5-7.4 | encoding / collation not in the schema plan | **fixed** | schema-plan.md |
| 3 | S5-2.9 | reserved-words ban not written | **fixed**: rule in §2 + linter test `test_no_reserved_words` | conventions.md §2, tests/test_p9_lint.py |
| 4 | S5-8.7 | JSON-use rule not written | **fixed** | conventions.md §3 |
| 5 | S5-3.13 | diagram sync + version bump rule | **fixed** | conventions.md §6 |
| 6 | S5-11.1 | the three clauses above | **fixed** with #3–#5 | conventions.md |
| 7 | S5-3.8 | lines cross boxes | **fixed**: the SVG router draws lines around tables and area names on all 3 levels (before: 4 / 9 / 10 crossings, now 0); `test_p9_layout.py` proves 0 overlaps and 0 crossings | tools/gen_docs.py, erd/*.svg |
| 8–9 | S5-11.6 / 11.7 | no merged list / dispositions | **fixed**: this file | — |
| 10–19 | S5-1.1, 1.2, 1.4, 5.1–5.4, 10.1, 11.3, 11.5 | lock signatures, waiver, walkthrough confirmation, gate | **waiting for the developer** | locks/, conventions.md §9, docs/reviews/ |
| 20 | S5-11.11 | Select gate | **waiting** for #10–19 | conventions.md §9 |
