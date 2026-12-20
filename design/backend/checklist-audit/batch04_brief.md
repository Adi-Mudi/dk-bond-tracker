# Checklist audit · Stage 1 Layers — PASS 2 (detail), batches A–D — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 0. Background
Checklist subtab 3 "Backend Layers" (172 checkpoints). Pass 1 (S3-L1-1.1…1.20, 2.1, 2.2) was audited PASS 21/21 by both auditors and its lock `design/backend/locks/s3-layers-pass1-v0.1.0.json` was **signed by the Developer on 2026-12-14 (commit `173dea07`)**. Pass 2 is written batch by batch into `design/backend/layers/layers-detail.json`; each batch gets one audit and one confirmation.
Print the checkpoints: `python3 -B design/backend/checklist-audit/show_batch.py 3`. Checklist `tools/checklists/design/06_back-end.json` md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 1. Batch A — audit now
**S3-L1-2.3, S3-L1-2.4, S3-L2-3.1 … 3.19 (controller), S3-L2-4.1 … 4.21 (service) = 42 checkpoints.** Do not audit groups 5–12 yet (later batches).

## 2. Evidence
- **Start here:** `design/backend/layers/layers-detail.json` 1.0.0 — lock_rules (2.3, 2.4), controller (request pipeline, action shape, 3.1–3.19, status_map), service (function shape, 4.1–4.21, service_inventory), decisions D-BE1-1..5, handoff CR-BE-02.
- New decision: `design/backend/adr/0004-user-fetch-is-request-reply.json` (4.6).
- Pass 1 (locked, do not expect edits): `design/backend/layers/layers.json`, `adr/0001–0003`, `service-layer-plan.json`, `api-route-plan.json`, `feature-folder-map.json`. Verify the 7 SHA-256 values in the lock still match (2.4).
- Inputs to check against: `contracts/layer_contract.json` (signed — binding: sections 1–6), `contracts/openapi.yaml` 0.2.9 (50 operations; responses and Idempotency-Key per operation), `contracts/shared-conventions.json` (Problem, ErrorCode, idempotency_key, pagination), `contracts/third_party_contract.json` (SEC-20 retry policy), `design/db/schema.sql` (row_version, unique indexes, triggers B1–B17), `design/db/adr/0003`, `0004`, `0008`, `design/backend/errors-logs/errors-and-logs.json`, `design/backend/inputs/inputs.json` (client_behaviour, latency_budget, capacity).
- Verify yourself: every claim that cites the contract or schema (e.g. 25 POST/PATCH with Idempotency-Key, 48/50 operations under LoopbackNonce, the unique indexes named in 3.14, the status map vs layer_contract 6_exception_map); that the git history shows no pass 2 file before the lock commit (2.3).
- Known and accepted: no code exists yet (apps/backend/src holds READMEs only); CI checks (AST rules, import-linter, ruff banned-api) are designed here and built with the first code (group 10, batch D). Statuses 413/415/422 and ETag are handed to Stage 2 API as CR-BE-02 — judge whether that hand-off is acceptable for a Layers stage.

## 3. How to judge
PASS — evidence meets the condition · PARTIAL — say exactly what is missing · FAIL — missing or wrong · N/A — does not apply, with reason. Project rule (AGENTS.md Q11): one audit round; real findings get fixed, minor ones are accepted — mark each finding **REAL** or **MINOR**.

## 4. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once): PASS / PARTIAL / FAIL / N/A. 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 42). 5. Last line exactly: `TAG: BE-CHECKLIST-B4A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 5. Round 2 — batch A confirmation + batch B audit (one reply)
Batch A round 1 (commit `b07e91f8`): AGY PASS-WITH-MINORS (40/2/0), OpenCode FAIL tag (41/1/0, one REAL: 3.14). Fixes in `layers/layers-detail.json` 1.1.0 and `adr/0004`:
3.14 durable backstop for createBond = B1 rule / trigger `tr_bond_position_bi_b1_one_active` (not `uq_bond_position_1`) · 4.6 + ADR-BE-0004 add retryFeedback and disconnectGmail (204/502) · status_map has its own 405 row · 4.1 trigger citation (L4_integrity_rules.md, schema.sql, DB ADR-0011/0003) · 4.9 job_run scope (only rawDataClear and watchlistExpiry).
Own finding, pass 1 change by change request (2.4): **CR-BE-L-01** (in `lock_rules › S3-L1-2.4 › change_requests`) — `service-layer-plan.json` engine_jobs no longer claims every job writes job_run; `tools/gen_plans.py` 2.0.1 regenerated the plans; new lock record `locks/s3-layers-pass1-v0.2.0.json` (approver status PROVISIONAL — the Developer delegated sign-off and signs once at the end; judge the CR process, and verify the SHA-256 values).

**Audit now (one reply):**
- Part A — confirm batch A: re-check the same 42 ids (2.3, 2.4, 3.1–3.19, 4.1–4.21) at HEAD; confirm each round 1 finding closed.
- Part B — audit batch B: **S3-L2-5.1 … 5.24 (repository) and S3-L3-6.1 … 6.17 (cross-cutting) = 41 checkpoints**, evidence `layers-detail.json` › repository and › cross_cutting (placement, jobs). Extra inputs: `contracts/api_style_selection.json` (1.8 pagination, 1.9 cache, 1.7 rate limit), `design/db/logical/L3_normalisation.md`, `design/db/adr/0009` (cache_hours, minute_request_limit), schema.sql change_log / instrument_change / job_run.
Reply format as section 4, with verdict lines and counts per part (A 42, B 41). Last line exactly: `TAG: BE-CHECKLIST-B4AB <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4AB-OC <…>` (OpenCode). Deliver to **t29f**.

## 6. Round 3 — batch B confirmation + batch C audit (one reply)
Round 2 (commit `0e07a878`): batch A confirmed by both (42/42). Batch B: AGY PASS-WITH-MINORS (37/3/0 + 1 N/A), OpenCode PASS-WITH-MINORS (41/0/0, notes a–f). Fixes in `layers/layers-detail.json` 1.2.0:
5.16 cites api_style_selection 1.5_pagination, lists the 8 paged endpoints, payout schedule is paged · 5.9 repository list matches layers.json table_owner_rule · 5.20 getGoals wording · 6.8 RateLimited headers gap (11/20 inline, 9 via components.responses.RateLimited) added to CR-BE-02 · 6.4 wording vs feature-folder-map layout.files_inside · 6.7 'request bodies' → hand-off HO-S7-01 · builds_on and 2.4 evidence point at lock v0.2.0.

**Audit now (one reply):**
- Part B — confirm batch B: re-check the 41 ids (5.1–5.24, 6.1–6.17) at HEAD; confirm each round 2 finding/note closed.
- Part C — audit batch C: **S3-L4-7.1 … 7.14, S3-L4-8.1 … 8.16, S3-L5-9.1 … 9.13 = 43 checkpoints**, evidence `layers-detail.json` › extra_layers (decision, reopen_rule, per-id design + result) and › entry_points (doors, not_present, per-id). Extra inputs: `layers.json` fourth_layer_check, fit_test, sinkhole_review; `design/db/inputs/inputs_baseline.md` §7 access-pattern matrix (Q/W rows); `design/db/adr/0010`; handoff DB-HO-01. Judge whether "N/A — not used" answers for groups 7–8 are acceptable given checklist 7.14 ("If 4th not used → stay at 3").
Reply format as section 4, with verdict lines and counts per part (B 41, C 43). Last line exactly: `TAG: BE-CHECKLIST-B4BC <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4BC-OC <…>` (OpenCode). Deliver to **t29f**.

## 7. Round 4 — batch C confirmation + batch D audit (one reply)
Round 3 (commit `0af47b88`): batch B confirmed by both. Batch C: AGY PASS-WITH-MINORS (30/1/0 + 12 N/A, 9.11 path), OpenCode 43/0/0 (notes i–ii). Fixes in `layers/layers-detail.json` 1.3.0: every shared path is a folder (shared/health/, shared/config/, … — new `shared_terms › shared folder layout`) · 9.6 index sourced to Q3, alert-rules read added to DB-HO-01 · 8.10 planned types marked. Also: HTML / draw.io card 2 "11 controllers + health" (was 12 controllers).

**Audit now (one reply):**
- Part C — confirm batch C: re-check the 43 ids (7.1–7.14, 8.1–8.16, 9.1–9.13) at HEAD; confirm each round 3 finding closed.
- Part D — audit batch D: **S3-L6-10.1 … 10.7, S3-L6-11.1 … 11.13, S3-L6-12.1 … 12.4 = 24 checkpoints**, evidence `layers-detail.json` › enforcement (status_today, ci_job, import_linter_contracts, ast_rules, ruff_banned_api, per-id), › errors_absent (absent_because + kept_absent_by), › output_gate (layer_map 13 rows, per-id); review record `design/backend/layers/pass2-review.json` (roles, rounds, findings with fixes and re-checks, gate). Inputs: `apps/backend/.importlinter.ini` (legacy root, rewritten with first code), `.github/workflows/`, `.github/pull_request_template.md`, `contracts/layer_contract.json` 4.4–4.5 and 5.x, `layers.json` features / shared_kernel, `backend_design_overview.html` card 2 and `.drawio` page 2.
- Judge 12.3/12.4 knowing the approver signature is PROVISIONAL by the Developer's delegation (single final sign-off) and that the gate is set when this round is clean. Judge group 10 knowing no backend code exists yet.
Reply format as section 4, with verdict lines and counts per part (C 43, D 24). Last line exactly: `TAG: BE-CHECKLIST-B4CD <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4CD-OC <…>` (OpenCode). Deliver to **t29f**.

## 8. Round 5 — final confirmation (one reply)
Round 4 (commit `8166bbbc`): AGY PASS (C 31 + 12 N/A, D 24/24), OpenCode PASS-WITH-MINORS (67/67). Last notes fixed in `layers-detail.json` 1.3.1: 'pure rules' and 'jobs door thin' also match `features.*.gateways` · 9.6 "all three" · cross-feature contract explains the `Y.rules` import (pass 1 rule 1.16 unchanged). `pass2-review.json` 1.1.0 adds round 4, findings R4-1..R4-3 and sets the gate **PROVISIONAL** (Developer's delegation; single final sign-off). `stages.json` Stage 1: detail done, audit done, gate partial.

**Audit now:** confirm R4-1..R4-3 closed; re-check S3-L5-9.6, S3-L6-10.1–10.3, S3-L6-12.3, S3-L6-12.4 at HEAD; spot-check that no other content of `layers-detail.json` changed since `8166bbbc` (`git diff 8166bbbc -- design/backend/`), that lock v0.2.0 hashes still match, and that the four generator checks are fresh. Then give a one-line overall verdict for all 172 checkpoints of subtab 3.
Reply compact. Last line exactly: `TAG: BE-CHECKLIST-B4F <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4F-OC <…>` (OpenCode). Deliver to **t29f**.
