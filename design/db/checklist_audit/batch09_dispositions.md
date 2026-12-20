# Batch 9 (Migrations, S11) — one merged findings list with dispositions (S11-8.11, S11-8.12)

Rounds: P7 dual audit (`db/` in scope) · old checklist batch 9 · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch09_v2_agy.txt` (FAIL 36/27/4/20). OpenCode's batch 9 report is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1 | S11-3.8 | contexts / labels | **fixed**: policy (no contexts, labels by change kind) + labels on every v001 changeset (v001 regenerated, unreleased) | migration-plan.md, tools/db-changelog/build_changelog.py, db/on-device/v001/ |
| 2 | S11-5.11 | emergency path | **fixed**: "none" with reason | migration-plan.md |
| 3 | S11-8.15 | hand-over list | **fixed**: M1–M7 | migration-plan.md |
| 4 | S11-8.12 | dispositions | **fixed**: this file | — |
| 5 | S11-1.2 | source ERD version | **fixed** | migration-plan.md header |
| 6 | S11-1.4 | conventions S1/S6/S7, P9/O1 | **fixed**: M2, M3, M6 | migration-plan.md |
| 7 | S11-8.13 | "56 rule triggers" in db/README.md | **rejected (evidence)**: `db/README.md` line 11 already reads "58 rule triggers" (grep finds no "56") | db/README.md |
| 8 | S11-2.8 | runOnChange | **fixed** (policy: re-create in next version) | migration-plan.md |
| 9, 10 | S11-3.2, 3.3 | phone user_version vs DATABASECHANGELOG; checksums | **fixed** (boundary recorded) | migration-plan.md |
| 11 | S11-3.7 | preconditions | **fixed** (policy); runner support **deferred** → Migrations/Back End with the first v002 (M7) | migration-plan.md |
| 12 | S11-3.9 | release tags | **fixed** (`db-vNNN` rule) | migration-plan.md |
| 13, 15, 17 | S11-5.2, 5.10, 5.18 | PR checklist, risk tiers, proposer ≠ approver | **fixed**; branch protection **deferred by the developer to merge time** (M5, outside the database design) | migration-plan.md, .github/pull_request_template.md |
| 14, 22, 23, 24 | S11-5.7, 8.6, 8.7, 8.10 | audit record, policy version, change-record link, requirement ids | **fixed** | migration-plan.md |
| 16 | S11-5.12 | migration linter D15 | **deferred** → Schema Lock, batch 11 (M3) | migration-plan.md |
| 18–21 | S11-6.2, 6.3, 6.19, 7.3 | rehearsal, expand/contract, rebuild, constraints on populated tables | **fixed** (rules) | migration-plan.md |
| 25 | S11-8.2 | CI run + on-device | **deferred by phase** → first push (M2), build step 8 (M4) | migration-plan.md |
| 26–29 | S11-1.1, 1.3, 4.1, 8.4 | CR-002/003, Operations gate, walkthrough, freeze | **waiting for the developer** | locks/ |
| 30, 31 | S11-8.11, 8.16 | OpenCode report, gate | **waiting** | — |

Locked file changed: `migration-plan.md` → change request CR-004.

**Round 2:** AGY `reports/batch09_v2_r2_agy.txt` (55/12/0/20) and OpenCode `reports/batch09_v2_r2_opencode.txt` (61/12/0/14) — both PASS-WITH-MINORS. Dispositions of the round-2 items: S11-4.2 / 1.1 lock re-approval → **waiting for the developer** (CR-006); S11-4.1 owner walkthrough → **waiting for the developer**; S11-5.18 → **deferred by the developer** to merge time; S11-8.10 → **accepted**: v001 traces through `schema.sql` → `coverage/backward-trace.csv`, and `v002+` changesets name requirement ids (policy); S11-8.2, 8.4 → **open by phase** (first push, first release); S11-5.12 → **closed** at Schema Lock (D15 decided, `schema-lock.md` §5); S11-3.7 → **deferred** to the first v002 (M7). Out-of-scope stale "56 triggers" text in the Physical records → **fixed** where it is a current statement (`physical/P2_constraints_triggers.md`); `P7_audit_brief.md` is a dated historical brief and stays as written.
