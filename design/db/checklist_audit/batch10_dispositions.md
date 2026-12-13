# Batch 10 (Verification, S12) — one merged findings list with dispositions (S12-7.21, S12-7.22)

Rounds: updated checklist (1,222 checkpoints): AGY round 1 `reports/batch10_v2_agy.txt` (FAIL 33/36/8/7). OpenCode round 2 `reports/batch10_v2_r2_opencode.txt` (PASS-WITH-MINORS 53/24/0/7) merged below.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1, 2 | S12-1.4, 1.5 | proof plan; incoming hand-over items | **fixed**: every check with tool, command, expected result; all incoming items placed | verification/proof-plan.md |
| 3–6 | S12-7.2, 7.5, 7.12, 7.15 | rollback criteria, GO/NO-GO block, hypercare, 14-day audit | **fixed** (sign-off rows PENDING until build step 8) | verification/go-live-plan.md |
| 7 | S12-7.25 | hand-over list | **fixed**: V1–V7 | verification/handover.md |
| 8 | S12-7.22 | dispositions | **fixed**: this file | — |
| 9–12 | S12-7.23, 7.6, 6.2, 1.2 | evidence pack stale, not tied to a version | **fixed**: version line (commit, user_version 1, tags), all tests, P8, index list | verification/evidence-pack.md |
| 13, 14 | S12-4.3, 6.1 | restore not validated at volume | **fixed**: `test_p10_restore_volume.py` — 30,000 payments, counts + money totals equal | physical/tests/ |
| 15 | S12-6.4 | dev vs phone parity | **fixed** | evidence-pack.md |
| 16 | S12-5.4 | `db/` not in secret-scan roots | **fixed** | .github/workflows/db-migrate.yml |
| 17 | S12-7.3 | first-hours watch | **fixed** | go-live-plan.md |
| 18 | S12-7.16 | DBC-H1..H4 waiver | **fixed**: waived for MVP, v1.1 review (V6) | handover.md, evidence-pack.md |
| 19, 20 | S12-2.11, 7.18 | DrawDB re-import | **accepted limitation**, recorded | evidence-pack.md, physical/P7 §5 |
| 29 | S12-4.6 | 3-2-1 | **accepted** (2 copies, owner's Drive) | evidence-pack.md |
| 40 | S12-7.11 | roles + residual risk | **fixed** (roles sign at build step 8) | go-live-plan.md |
| 21 | S12-1.1 | Migrations gate, CR-004, tag | CR-004 **approved** 2026-12-10 (`gates.md`); the Migrations gate row closes with batch 9's dual review (done) | gates.md |
| 22–28, 30–37, 39, 41, 42 | S12-3.1, 3.2, 3.5, 3.10, 4.1, 4.4, 4.5, 4.7, 5.1, 5.2, 5.3, 5.5, 5.9, 5.14, 5.15, 7.9, 7.14, 7.19 | proofs that need the phone build, the backend engine or the first CI push | **deferred by phase** with target (build step 8 / backend / first push) | proof-plan.md, handover.md V1–V5, V7 |
| 38, 43, 44 | S12-7.4, 7.21, 7.26 | gate, OpenCode report | **waiting** for OpenCode and build step 8 | — |

**AGY round 2** (`reports/batch10_v2_r2_agy.txt`, 49/27/1/7): the one FAIL, S12-5.4 — the CI secret scan matched the test marker assignment in `test_p5_storage.py` (a variable named like a secret holding a made-up note) — **fixed** (variable renamed `marker`; local run of the CI scan: SECRET SCAN PASS). The 27 PARTIAL are the open-by-phase proofs, accepted limitations and build-step-8 sign-offs already dispositioned above.

**OpenCode round 2:** all 24 PARTIAL are the build-step-8, backend and first-push proofs already planned (proof-plan.md, handover.md V1–V7) — **deferred by phase**; S12-5.14 owner/due → **fixed** (handover V8, export N/A by ST-D1); minor stale counts and the DBC-H1..H4 review date → **fixed**.
