# Checklist audit · Stage 4 Async & jobs — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–3 are complete and audited clean; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 4 = checklist subtab 6 "Backend Async & jobs" (65 checkpoints). Pass 1 = group 1 (1.1–1.7) + walkthrough 2.1 and lock 2.2; pass 2 starts only after the lock. Signatures are recorded PROVISIONAL under the same delegation — judge the records, not the absence of a final signature.
Print the checkpoints: `python3 -B docs/reviews/be-design/show_batch.py 6`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.
The engine is one process on one phone with one SQLite file: no broker, no second consumer, no server. Judge each checkpoint for this engine; "queue" here is the engine's job door (ADR-BE-0005).

## 1. Pass 1 — audit now
**S6-L1-1.1 … 1.7 and S6-L1-2.1 (this audit is the walkthrough: back-end lead = the author, operations owner = the Developer, provisional) = 8 checkpoints.** Records: `design/backend/async-jobs/async-outline.json` and `design/backend/adr/0005-job-door-database-durability.json`. Check every claim against `design/backend/layers/layers-detail.json` (cross_cutting jobs table, service 4.12, 4.13, 4.16), `design/backend/service-layer-plan.json` (engine_jobs), `design/backend/adr/0004-user-fetch-is-request-reply.json`, `design/backend/data-access/data-access-detail.json` (3.5, 4.4, 4.7, 5.8, 6.1), `design/db/schema.sql` (job_run, feedback_outbox, data_source, alert) and `contracts/openapi.yaml` 0.3.2. The outline also corrects three rows of the Stage 1 jobs table (CX-S4-1…3) and opens handoff HO-S4-01 — judge them. Do not audit 2.2–2.4 or groups 3+ yet.

## 2. How to judge
PASS = the record answers the checkpoint for this engine with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 8). 5. Last line exactly: `TAG: BE-CHECKLIST-B7P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B7P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Pass 1 fixes + lock, and pass 2 batch A — when work goes async, messages
Round 1 (commit `cce5ecb8`): AGY PASS-WITH-MINORS (6/2/0: 1.1 citation, 2.1 record); OpenCode FAIL tag (7/1/0: 2.1 record REAL; note 1.1 citation). Both findings were record fixes with no design change, so the fixes and the lock were cut together in commit `4e193e9f`: 1.1 now cites layers-detail S3-L2-4.6; `async/pass1-walkthrough.json` written (open findings 0); lock `locks/s6-async-pass1-v0.1.0.json` (PROVISIONAL). **Confirm the two fixes (re-check S6-L1-1.1 and 2.1)** and judge whether that order is acceptable.
Batch A: **S6-L1-2.2, 2.3, 2.4 and S6-L2-3.1 … 3.6, 4.1 … 4.6 = 15 checkpoints** in `design/backend/async-jobs/async-detail.json`. Check lock hashes; every cross-reference (layers-detail, data-access-detail, ADR-BE-0004 / 0005, api-detail, errors-and-logs, third_party_contract), every schema claim against `design/db/schema.sql` (e.g. send_status values) and the contract (sendFeedback / retryFeedback). "Adapted" items must give a reason that holds for this engine.
Counts total 17 (1.1 + 2.1 + 15). Last line `TAG: BE-CHECKLIST-B7A <…>` (AGY) or `TAG: BE-CHECKLIST-B7A-OC <…>` (OpenCode). Deliver to t29f.

## 5. Pass 2 batch B — outbox, consumers & retries, workflows
Batch A (commit `a7a37fd0`): AGY PASS 17/17; OpenCode PASS 17/17.
Batch B: **S6-L3-5.1 … 5.4, 6.1 … 6.12, 7.1 … 7.3 = 19 checkpoints** in `async/async-detail.json` 1.1.0. Batch B also records correction **CX-S4-4** (a sent feedback row is deleted with its Idempotency-Key by the retention rule, so a replay after an engine restart can send a second copy) and applies it to `data-access/data-access-detail.json` 4.8 and `layers/layers-detail.json` 3.14 — judge it. Check every claim against `design/db/schema.sql` (feedback_outbox, job_run, data_source), `design/db/governance/retention-and-erasure.md`, `contracts/third_party_contract.json` SEC-20, `contracts/openapi.yaml` (no operation may be implied that the contract lacks), and Stage 3 records. "Adapted" / "not applicable" reasons must hold for this engine.
Counts total 19. Last line `TAG: BE-CHECKLIST-B7B <…>` (AGY) or `TAG: BE-CHECKLIST-B7B-OC <…>` (OpenCode). Deliver to t29f.

## 6. Batch B round 2 — confirmation
Round 1 (commit `08ff62d9`): AGY FAIL tag (17/2/0: 6.9, 7.2 REAL); OpenCode FAIL tag (14/5/0: 5.3, 6.2, 6.5 REAL; 6.9, 7.2 MINOR). Fixes in `async/async-detail.json` 1.1.1 › round_2. While fixing 7.2 a Stage 3 defect was found and corrected as **CX-S4-5**: the job_run claim `ON CONFLICT … DO NOTHING` could never retry a failed day; it is now `ON CONFLICT … DO UPDATE … WHERE run_outcome = 'failed' OR stale 'running'` (tested on the real schema) in `data-access/data-access-detail.json` 4.4 / 4.7, async-detail 3.6, and query R18 (`tools/gen_query_index_map.py`, regenerated map and notes).
Re-check the same 19 ids plus **S6-L2-3.6** and the CX-S4-5 edits (run the claim SQL from R18 on a scratch database built from `design/db/schema.sql` if you can). Counts total 20. Last line `TAG: BE-CHECKLIST-B7BC <…>` (AGY) or `TAG: BE-CHECKLIST-B7BC-OC <…>` (OpenCode). Deliver to t29f.

## 7. Pass 2 batch C — scheduled jobs, shutdown & observability, errors checked absent
Batch B round 2 (commit `4e013fda`): AGY PASS 20/20; OpenCode PASS-WITH-MINORS 20/20 (note: 6.9 / 7.2 evidence — completed).
Batch C: **S6-L4-8.1 … 8.4, 9.1 … 9.5 and S6-L5-10.1 … 10.10 = 19 checkpoints** in `async/async-detail.json` 1.2.0. For 10.x "checked absent", the named guard must exist in this record or an earlier stage. For 10.10 check git: the three locked pass 1 files unchanged since `4e193e9f` and their SHA-256 still match. Verify log fields against `design/backend/errors-logs/errors-and-logs.json`, schema claims against `design/db/schema.sql`, and the trace decision against layers-detail S3-L3-6.6 / api-detail S4-L5-7.7.
Counts total 19. Last line `TAG: BE-CHECKLIST-B7C <…>` (AGY) or `TAG: BE-CHECKLIST-B7C-OC <…>` (OpenCode). Deliver to t29f.

## 8. Batch C round 2 (2 ids) + pass 2 batch D — output and gate
Batch C (commit `514ec6f8`): AGY PASS 19/19; OpenCode PASS-WITH-MINORS (9.4 MINOR; note 8.3). Fixes: 9.4 handoff **HO-S4-02** to Stage 7 and corrected evidence; 8.3 pointer. Re-check **S6-L4-8.3, 9.4**.
Batch D: **S6-L5-11.1 … 11.4 = 4 checkpoints.** New files: `async/async-catalog.json` (every job with producer, consumer, owner, class, schedule, timeout, retry, idempotency and a JSON Schema input — check against async-outline 1.7, async-detail and service-layer-plan) and `async/pass2-review.json` (check it against this brief and the replies you sent).
Counts total 6. Last line `TAG: BE-CHECKLIST-B7D <…>` (AGY) or `TAG: BE-CHECKLIST-B7D-OC <…>` (OpenCode). Deliver to t29f.
