# Checklist audit · Stage 8 Runtime & config — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–7 are complete; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 8 = checklist subtab 10 "Backend Runtime & config" (65 checkpoints). Pass 1 = group 1 (1.1–1.8) + walkthrough 2.1 and lock 2.2; pass 2 only after the lock. The engine is a Python / Flask app inside a Flutter Android app (AGENTS.md: HTTP loopback 127.0.0.1:5000; old Chaquopy app retired). Many checkpoints are written for servers / containers: an adaptation must state the reason for this system; N/A needs a reason.
Print the checkpoints: `python3 -B docs/reviews/be-design/show_batch.py 10`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 1. Pass 1 — audit now
**S10-L1-1.1 … 1.8 and S10-L1-2.1 (this audit is the walkthrough: back-end lead = the author, operations owner = the Developer (provisional), reviewers AGY and OpenCode) = 9 checkpoints.** Records: `design/backend/runtime-config/runtime-outline.json` (new) and `design/backend/adr/0008-engine-embedding-serious-python.json` (new). Also judge decisions D8-1…D8-4, correction CX-S8-1 (planned for pass 2), the handoffs it takes (HO-S4-01 async-outline, HO-S6-01 integration-outline, HO-S5-04 auth-detail) and OI-S8-01. Check facts against AGENTS.md, `contracts/openapi.yaml` (getHealth), auth-detail (nonce, start channel), integration-outline (D6-3, D6-4, D6-5), and the serious_python pages the ADR links (web check allowed).
Do not audit 2.2–2.4 or groups 3+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once, plus D8-1…4 / CX-S8-1 as notes). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 9). 5. Last line exactly: `TAG: BE-CHECKLIST-B11P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B11P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Pass 1 round 2 (re-check) + pass 2 batch A — configuration, process model, health & lifecycle
Round 1 (commit `a63ca825`): AGY FAIL (1.2 REAL — CX-S8-1 would change the locked auth outline; 1.6 REAL; 2.1 REAL; 1.1 MINOR); OpenCode FAIL (1.6 REAL, 2.1 REAL). Fixes W1–W4 are in `runtime/pass1-walkthrough.json`: CX-S8-1 is withdrawn and D8-3 now defines the start channel (one-time app-private file) under the locked rule. Pass 1 was then locked: `design/backend/locks/s10-runtime-pass1-v0.1.0.json` (verify the three SHA-256 at HEAD; confirm 2.3: no pass 2 file before the lock commit `43078655`).
Re-check **S10-L1-1.1, 1.2, 1.6, 2.1, 2.2** (and D8-3 against the locked auth-outline S7-L1-1.1 and errors-and-logs authRequired next_action).
Batch A: **S10-L2-3.1 … 3.7, S10-L2-4.1 … 4.5, S10-L3-5.1 … 5.10 = 22 checkpoints** in the new `design/backend/runtime-config/runtime-detail.json` (with `config_keys`). Correction CX-S8-2 adds memory_high, config_drift and peak RSS to `errors-logs/errors-detail.json` (not locked) — check by `git diff 43078655 -- design/backend/`. Check 5.3 against inputs NFR-PERF-004 / NFR-REL-005, 5.4 against NFR-REL-006, 5.2 / 5.5 against the contract's getHealth. Scan runtime-detail for any log event not in the Stage 7 event_catalog.
Counts total 28 (5 + 22 + CX-S8-2). Last line `TAG: BE-CHECKLIST-B11A <…>` (AGY) or `TAG: BE-CHECKLIST-B11A-OC <…>` (OpenCode). Deliver to t29f.

## 5. Batch A round 2 (2 ids) + pass 2 batch B — files, telemetry, supply chain
AGY reached its usage quota (resets about 2026-12-18): from batch A on, OpenCode audits alone; AGY gets one catch-up brief for every round it missed when it is back. Batch A (commit `f9a5cc9e`): OpenCode PASS-WITH-MINORS (3.1 startup_failed has no key field; 3.6 flag line missing from the 14.9 pack). Fixes: CX-S8-3 (errors-detail catalog: startup_failed key; also engine_started buildCommit / buildTime and metrics_summary runtime counts and per-operation p50 / p95 for batch B) and CX-S8-4 (integration-detail 14.9 pack: flags with expiry, scan waivers). Re-check **S10-L2-3.1, 3.6**.
Batch B: **S10-L3-6.1 … 6.7, S10-L4-7.1 … 7.7, S10-L4-8.1 … 8.4 = 18 checkpoints** in `runtime-detail.json`. Verify the 6.x N/A claim (no file bodies in `contracts/openapi.yaml`) by script, 6.2 against api-detail (64 KiB) and integration-detail 3.13, and the catalog fields batch B uses. `git diff f9a5cc9e -- design/backend/` shows the CX edits.
Counts total 22 (2 + 18 + CX-S8-3, CX-S8-4). Last line `TAG: BE-CHECKLIST-B11B-OC <…>`. Deliver to t29f.

## 6. Batch B note + pass 2 batch C — checked absent, output & gate
Batch B (commit `ac95ba1c`): OpenCode PASS 17/0/0 + 5 N/A; its note (SBOM per build) is applied to 8.2. Re-check **S10-L4-8.2**.
Batch C: **S10-L5-9.1 … 9.9 and S10-L5-10.1 … 10.4 = 13 checkpoints** in `runtime-detail.json`, plus the new `runtime/pass2-review.json` (10.3 — check it against this brief and your replies; AGY rounds are marked not run). Check 9.9 by git.
Counts total 14. Last line `TAG: BE-CHECKLIST-B11C-OC <…>`. Deliver to t29f.
