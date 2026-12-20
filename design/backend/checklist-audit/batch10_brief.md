# Checklist audit · Stage 7 Errors & logs — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Stages 1–6 are complete; their gates are PROVISIONAL (the Developer delegated sign-off and signs everything once at the end). Stage 7 = checklist subtab 9 "Backend Errors & logs" (92 checkpoints). Pass 1 = groups 1–2 (1.1–1.9, 2.1–2.3) + walkthrough 3.1 and lock 3.2; pass 2 only after the lock. Signatures are PROVISIONAL under the delegation.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 9`. Checklist md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 1. Stage 6 carry-over (1 id)
**S8-L6-14.2** — OpenCode's batch E MINOR (an "at most one alert per source per day" rule with no mechanism) was fixed after that round: re-check it in `design/backend/integrations/integration-detail.json` against `design/db/schema.sql` alert and data-access-detail 3.5.

## 2. Pass 1 — audit now
**S9-L1-1.1 … 1.9, 2.1 … 2.3 and S9-L1-3.1 (this audit is the walkthrough: back-end lead = the author, operations owner = the Developer (provisional), reviewers AGY and OpenCode) = 13 checkpoints.** Records: `design/backend/errors-logs/errors-outline.json` (new) and `design/backend/errors-logs/errors-and-logs.json` (the registry, updated in place to 1.2.0+pass1). Check them against `contracts/shared-conventions.json` ($defs/Problem, ErrorCode), `contracts/openapi.yaml` components.responses, `design/backend/layers/layers-detail.json` (S3-L2-3.9, 4.8, S3-L3-6.7, shared_terms), `design/backend/data-access/data-access-detail.json` (database busy) and the handoffs it takes: HO-S4-02 (async-detail), HO-S5-05 (auth-detail), HO-S7-01 (layers-detail); HO-S5-06 and HO-S6-02 are left for pass 2 — confirm that is stated.
Do not audit 3.2–3.4 or groups 4+ yet.

## 3. How to judge
PASS = the record answers the checkpoint for this system with evidence that exists. PARTIAL = something is missing or a claim is wrong. FAIL = not answered. N/A only with a reason. REAL = would mislead a builder or breaks a rule; MINOR = wording / count.

## 4. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 14). 5. Last line exactly: `TAG: BE-CHECKLIST-B10P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B10P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 5. Pass 1 round 2 (re-check) + pass 2 batch A — error contract and taxonomy
Round 1 (commit `8a6a27e4`): AGY FAIL (1.1 MINOR, 1.5 REAL, 3.1 REAL); OpenCode FAIL (3.1 REAL + note on 1.8 / 2.3). Fixes W1–W4 are in `errors-logs/pass1-walkthrough.json`; pass 1 was then locked: `design/backend/locks/s9-errors-pass1-v0.1.0.json` (verify the three SHA-256 at HEAD).
Re-check **S9-L1-1.1, 1.5, 1.8, 2.3, 3.1, 3.2** (3.2 = the lock record; also confirm 3.3: no pass 2 file before the lock commit `a7b6ae5c`).
Batch A: **S9-L2-4.1 … 4.13 and S9-L3-5.1 … 5.9 = 22 checkpoints** in the new `design/backend/errors-logs/errors-detail.json`. Check counts and headers against `contracts/openapi.yaml` (0.3.2) by script where it says so (4.5, 4.6, 4.10), 4.13 against `contracts/schemas/sync-result.json`, 5.2 against layers-detail S3-L3-6.16, 5.8 against integration-detail S8-L5-7.6 and auth-detail (GrantLost). New handoff HO-S7-02 (frontend lane).
Counts total 28. Last line `TAG: BE-CHECKLIST-B10A <…>` (AGY) or `TAG: BE-CHECKLIST-B10A-OC <…>` (OpenCode). Deliver to t29f.

## 6. Pass 2 batch B — logging standards, plus correction CX-S7-1
Batch A (commit `3d36636a`): both PASS 28/28. OpenCode's note (157 = inline; 225 per-operation entries in all) is applied to 4.5, 4.6, 5.1.
Batch B: **S9-L4-6.1 … 6.18 = 18 checkpoints** in `errors-logs/errors-detail.json`, with its new `field_dictionary` and `event_catalog`, and `handoffs_taken` (HO-S5-06, HO-S6-02 — check against auth-detail S7-L5-7.1 / 7.10 and integration-detail HO-S6-02).
Correction **CX-S7-1** (`errors-detail.json` corrections, open item OI-S7-01): the earlier detail files named a "Settings › System information" screen that exists neither in `contracts/` nor in `design/frontend/stitch/confirmed/settings/`. Check that claim, then check the six edited files (api-detail, async-detail, auth-detail, data-access-detail, integration-detail, integration-runbook) by `git diff 3d36636a -- design/backend/` — only those sentences and a changelog row each changed, none of them is a locked file.
Counts total 19 (18 + CX-S7-1). Last line `TAG: BE-CHECKLIST-B10B <…>` (AGY) or `TAG: BE-CHECKLIST-B10B-OC <…>` (OpenCode). Deliver to t29f.

## 7. Batch B round 2 (2 ids) + pass 2 batch C — pipeline & tracking
Batch B (commit `723112a0`): AGY PASS 19/19; OpenCode FAIL (6.4 REAL: job_queue_slow, job_stuck missing from the catalog; 6.6 MINOR: field dictionary held only the common fields). Fixes: both events added, plus source_stale (integration-detail 14.2) found by a scan of all design files; the dictionary now holds every field the catalog uses. Re-check **S9-L4-6.4, 6.6** — scan the design files yourself for any event name not in `event_catalog`.
Batch C: **S9-L5-7.1 … 7.15 = 15 checkpoints** in `errors-detail.json`. Check 7.2 against inputs NFR-OBS-001 and integration-detail 12.5, 7.5 against auth-detail (allowBackup = false), 7.11 against `design/db/schema.sql` tr_*_b11, 7.13 against the frontend manifests it cites. 7.10 is N/A with a reason.
Counts total 17. Last line `TAG: BE-CHECKLIST-B10C <…>` (AGY) or `TAG: BE-CHECKLIST-B10C-OC <…>` (OpenCode). Deliver to t29f.

## 8. Batch C round 2 (1 id) + pass 2 batch D — operate & ship gate
Batch C (commit `0733f7cf`): both PASS-WITH-MINORS (6.6: fields, query, bytes missing from the dictionary) — added. Re-check **S9-L4-6.6** (every field of every catalog event is in field_dictionary).
Batch D: **S9-L6-8.1 … 8.21 = 21 checkpoints** in `errors-detail.json`, its new `runbook`, two new events (error_spike, new_error_fingerprint), and the new `errors-logs/pass2-review.json` (8.21 — check it against this brief and the replies you sent). Check 8.20 by git, 8.9 / 8.2 against integration-detail 14.9 / 14.2, 8.12 / 8.13 against auth-detail 7.2 / 7.10.
Counts total 22. Last line `TAG: BE-CHECKLIST-B10D <…>` (AGY) or `TAG: BE-CHECKLIST-B10D-OC <…>` (OpenCode). Deliver to t29f.

## 9. Batch D round 2 — re-check (9 ids)
Batch D (commit `cc75240e`): AGY FAIL (8.1, 8.6, 8.15 REAL; 8.13, 8.21 MINOR); OpenCode FAIL (8.1, 8.2/8.6 REAL; 8.9, 8.12 MINOR). Fixes are listed in `errors-detail.json` round_4; correction CX-S7-2 edits integration-detail S8-L6-14.9 (not locked) — check by `git diff cc75240e -- design/backend/`.
Re-check **S9-L6-8.1, 8.2, 8.6, 8.9, 8.12, 8.13, 8.15, 8.21** and **CX-S7-2** = 9 items. For 8.21 the D-2 round and the gate stay open until this reply.
Last line `TAG: BE-CHECKLIST-B10D2 <…>` (AGY) or `TAG: BE-CHECKLIST-B10D2-OC <…>` (OpenCode). Deliver to t29f.
