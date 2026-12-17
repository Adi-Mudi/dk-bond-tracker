# Developer decisions on the front-end gaps report (2026-12-17) and work state

| Point | Decision |
|---|---|
| FE-S-02 | The number beside the dots is only an illustration. When hidden, amounts are fully hidden (SE-R6) |
| FE-S-03 | The global top bar (DK Bond Tracker, sync, eye, bell, avatar) is final for every page, Goals included (AF-A2, DB-A1, GL-04, ST-A1) |
| FE-D-02 | No export of anything; verify again in all documents |
| FE-D-03 | One theme now; more themes coming soon (ST-X8) |
| FE-D-04 | Cleared: the layout page is the global standard, page content differs. Developer asked for an explanation of the point |
| FE-D-05 | Navigation diagram: one YAML file as the source, shown in HTML (Developer asked if this is good) |
| FE-D-06 | Finish the checkpoints first; the Developer seals after that |
| FE-D-08 | BLOCKER: app icon and app name must be discussed and locked before implementation, after all checkpoints |
| FE-D-09 | Proceed: 12 characters, not digits, in every document except the locked front-end design |
| FE-B-01 | On hold |
| FE-B-02 | Proceed: spoken names (AF-A12), phone font size up to 200 % (AF-A13), in-app text size option coming soon (ST-X7) |

## Done
PRD v1.2, RTM, README, glossary; database coverage CR-012; contract wording CR-API-06 (text only); integration catalog wording; back-end coverage and plans regenerated.

## Left (in this order) — do not merge before steps 1 to 3
1. Back end: CR-BE-L-04 in layers-detail.json, new lock s3-layers-pass1-v0.5.0 (SearchService projections, `default` answer, contract 0.4.1), evidence manifest, be-lock.json, README; `gen_coverage.py --check`, `check_locks.py`.
2. Contract: CR-API-06 text names getBondFacts, only lookupIsin changed (correct it); new hashes in contract-baseline.json, s5-third-party-pass1-v0.2.0; integration lock-record.json; `tools/versioning/check_locks.py` to 0 problems.
3. Remove the duplicate CR-012 line in design/db/locks/02; run check_versions.py and all generators again.
4. FE-D-02: old export texts remain in android_update_safety_psrs_20261114, dk_bond_tracker_android_psrs_20261109, ui_layout_redesign_psrs_20261110 (mark superseded). GL-04 wording in feature-inventory.html (FEAT-051). "12-digit" in feature-inventory.html.
5. Put these decisions into developer-list.json and the report; add FE-D-08 as a blocker in the planning pages; navigation YAML + HTML view.
6. Batch 2: AGY answered FAIL with 3 rows to lower to partial (S2-L1-1.2, S2-L2-2.4, S2-L4-6.1) and register corrections (10 PSRS, 226 features + 4 proposed, evidence path, go_router, 5,000 cache rows, release 2.0.36). OpenCode's answer is not in yet. Then round 2, merge, batches 3 to 13.
