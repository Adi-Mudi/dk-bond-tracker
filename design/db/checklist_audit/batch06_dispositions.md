# Batch 6 (Physical, S8) — one merged findings list with dispositions (S8-8.22)

Rounds: P7 dual audit (AGY + OpenCode, `physical/P7_audit/`, decisions in `physical/P7_review_freeze.md` §2) · old checklist batch 6 (`reports/batch06_agy.txt`) · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch06_v2_agy.txt` (FAIL 97/23/5/15). The OpenCode report for the updated checklist was not received (OpenCode Go monthly limit); it is added here when it arrives. Convention: **deferred** always names its target subtab.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1–3, 13, 14 | S8-8.2, 9.6, 9.9, 5.2, 5.8 | no complete index list | **fixed**: all 41 indexes (24 named + 17 automatic PK), generated from `schema.sql`, each with query or rule, unique, partial condition | physical/index-list.md (gen_docs.py) |
| 4 | S8-8.26 | no Physical hand-over list | **fixed**: P1–P11 with target subtab | physical/handover.md |
| 5 | S8-5.14 | no post-go-live index-usage plan | **fixed** | physical/P3 §7 |
| 6 | S8-8.10 | dictionary lacks indexes | **fixed**: Indexes line per table | dictionary.md |
| 7, 8 | S8-6.7, 6.1 | sizes per table / index; size class | **fixed**: measured with dbstat; 12-month and 10-year; class per table | physical/P8_measured_baseline.md, tools/p8_measure.py, P5 §5 |
| 9 | S8-7.5 | no saved Q1–Q12 baseline | **fixed** | physical/P8_measured_baseline.md |
| 10 | S8-7.4 | no contention test | **fixed**: WAL reader during write, busy_timeout wait then clean failure, stale updated_at updates 0 rows | physical/tests/test_p9_concurrency.py |
| 11, 12 | S8-7.1, 1.3 | peak rates, volumes | **fixed** | physical/P3 §6 |
| 15 | S8-8.3 | PDM checklist summary | **fixed** | physical/P7 §6 |
| 16 | S8-8.6 | migration process inside physical/ | **fixed**: P6 marked as build record; Migrations owns the procedure (batch 9) | physical/P6 header |
| 17 | S8-3.7 | 28 technical defaults | **fixed**: recorded as allowed physical-only defaults | physical/P1 |
| 18 | S8-3.13 | views without owner | **fixed**: purpose + owner columns | physical/P4 §4 |
| 19–22 | S8-4.2, 8.12, 8.13, 8.14 | DrawDB SQL export / re-import | **fixed**: export applied (0 errors, 0 column differences), gaps hand-checked; re-import not possible with the MCP (no SQL import; DBML re-import fails in DrawDB) — recorded | physical/P7 §5 |
| 23 | S8-8.22 | no dispositions | **fixed**: this file | — |
| 24 | S8-9.1 | physical_erd.json name | **accepted (house convention)** | erd/README.md |
| 25 | S8-1.1 | Logical gate | B15 **fixed** (developer-approved checker fix, Logical v0.6.1, 0 errors); CR-001 and the Logical gate signature **waiting for the developer** | locks/05_*, checklist batch 5 |
| 26, 27 | S8-1.2, 8.5 | Select gate signature; P7 freeze approval | **waiting for the developer** | conventions.md §9, physical/P7 §4 |
| 28 | S8-12.1 | Physical gate | **waiting** for #25–27 | — |

Also added: index tests for goal detail (Q11) and last sync (Q10) in `test_p3_indexes.py`.
