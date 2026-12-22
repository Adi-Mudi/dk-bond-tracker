# Batch 8 (Operations & Resilience, S10) — one merged findings list with dispositions (S10-10.4, S10-10.5)

Rounds: old checklist batch 8 · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch08_v2_agy.txt` (FAIL 21/26/2/16). OpenCode round 2 `reports/batch08_v2_r2_opencode.txt` (PASS-WITH-MINORS 40/9/0/16) merged below.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1 | S10-10.8 | hand-over list | **fixed**: O1–O8 | operations/handover.md |
| 2 | S10-10.5 | dispositions | **fixed**: this file | — |
| 3, 14 | S10-1.4, 6.8 | G4 restore warning; key recovery link | **fixed** | operations/backup-and-restore.md, handover.md O2/O7 |
| 4 | S10-7.6 | disk full / busy runbooks | **fixed** | operations/runbooks.md |
| 5–7 | S10-1.2, 2.1, 2.3 | NFR version, SLOs, error budget | **fixed**: NFR v1.0.6 (NFR-P4) table + fail-fast policy | operations/topology.md |
| 8 | S10-2.4 | capacity forecast + review | **fixed** | operations/topology.md |
| 9 | S10-6.2 | backup cadence, stale threshold | cadence **fixed** (owner-started); stale age **moved to the backend lane** — app behaviour, not database design (Developer 2026-12-10, O3) | operations/backup-and-restore.md |
| 10–13 | S10-6.3, 6.4, 6.5, 6.7 | copies/WORM, drill cadence, failure surfacing, verification | **fixed** | operations/backup-and-restore.md |
| 15 | S10-4.5 | DR restore measured | **deferred by phase** → Verification, build step 8 (O4) | operations/handover.md |
| 16 | S10-4.6 | recovery window | **fixed** | operations/backup-and-restore.md |
| 17 | S10-7.3 | slow-query log | **fixed** (rule) + hand-over O6 | operations/topology.md |
| 18 | S10-7.5 | Python/SQLite patch policy | **fixed** | operations/topology.md |
| 19 | S10-10.1 | pragmas / maintenance in operations/ | **fixed** | operations/topology.md |
| 20, 21 | S10-10.6, 10.3 | stale test count, freeze wording, sign-off block | **fixed** (go-live sign-off rows PENDING) | operations/readiness-checklist.md |
| 22–26 | S10-1.1, 1.3, 3.1, 3.2, 10.2 | CR-002/CR-003, S9 gate, walkthrough, S10 sign-off | **waiting for the developer** | locks/ |
| 27, 28 | S10-10.4, 10.9 | OpenCode report, gate | **waiting** for OpenCode and the sign-offs | — |

Locked files changed by these fixes are recorded as change request CR-003.

**OpenCode round 2:** S10-3.2, 10.9 → **waiting for the developer** (CR-006); S10-3.1 walkthrough → **waiting for the developer**; S10-6.2 stale age → **moved to the backend lane** by the developer (O3, app behaviour); S10-6.8, 4.5, 6.4, 10.3 → **deferred by phase** (O2 backend, O4 build step 8); S10-6.3 → **accepted limitation** (2 copies, no WORM). Cross-batch note (logical B16 = 3) → **in progress**: System-area retag through DrawDB MCP (evidence-pack corrected).
