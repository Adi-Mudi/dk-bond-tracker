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
- Known and accepted: no code exists yet (backend/src holds READMEs only); CI checks (AST rules, import-linter, ruff banned-api) are designed here and built with the first code (group 10, batch D). Statuses 413/415/422 and ETag are handed to Stage 2 API as CR-BE-02 — judge whether that hand-off is acceptable for a Layers stage.

## 3. How to judge
PASS — evidence meets the condition · PARTIAL — say exactly what is missing · FAIL — missing or wrong · N/A — does not apply, with reason. Project rule (AGENTS.md Q11): one audit round; real findings get fixed, minor ones are accepted — mark each finding **REAL** or **MINOR**.

## 4. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once): PASS / PARTIAL / FAIL / N/A. 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 42). 5. Last line exactly: `TAG: BE-CHECKLIST-B4A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B4A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.
