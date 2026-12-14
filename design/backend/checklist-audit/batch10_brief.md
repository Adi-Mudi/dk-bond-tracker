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
