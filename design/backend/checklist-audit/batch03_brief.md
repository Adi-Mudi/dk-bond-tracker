# Checklist audit · Stage 1 Layers — PASS 1 (outline) — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audit the HEAD when you start (report the hash).

## 1. This batch
Checklist subtab 3 "Backend Layers" has 172 checkpoints. The checklist orders it in two passes: **pass 1 = Level 1 group 1 (S3-L1-1.1 … 1.20)**, closed by a walkthrough and a signed lock (2.1–2.4); pass 2 (all other groups) may only start after the lock.
**Audit now: S3-L1-1.1 … S3-L1-1.20 (20) + S3-L1-2.1 (this audit is the pass 1 walkthrough) = 21 checkpoints.** Do not audit 2.2–2.4 or later groups (not started by rule — say if you find pass 2 detail written early; 11.13).
Print them: `python3 -B design/backend/checklist-audit/show_batch.py 3` (first 25 lines). Checklist `tools/checklists/design/06_back-end.json` md5 `8b8b46ee9058a1fcb190de13b593d598`.

## 2. Evidence
- **Start here:** `design/backend/layers/layers.json` 2.0.0 (pass 1 record): layers, dependency_rule, feature_folder_rule, features (table owners, allowed service calls, levels), table_owner_rule, shared_kernel, naming, composition_root, fourth_layer_check, fit_test, anti_goals, sinkhole_review, enforcement, contract_alignment.
- Decisions: `design/backend/adr/0001-three-layers.json`, `0002-feature-folders-and-table-owners.json`, `0003-closed-layers-no-open-read-path.json`.
- Inputs to check against: `contracts/layer_contract.json` (signed 1.0.0 — binding), `contracts/openapi.yaml` 0.2.9 (12 tags, 50 operations), `design/db/schema.sql` (17 tables), `tools/structure/structure.json` (apps/backend/ paths), `apps/backend/.importlinter.ini`, `design/backend/inputs/inputs.json` (Stage 0, approved), `docs/planning/glossary.csv`.
- Verify yourself: every one of the 17 tables has exactly one owner; the feature call graph has no cycle and the levels are right; the sinkhole count; that nothing conflicts with the signed layer contract without being recorded.
- Known and accepted: code does not exist yet (apps/backend/src holds READMEs only), so CI enforcement (1.12) can only be planned + tool named at this stage — judge whether the plan is concrete enough.

## 3. How to judge
PASS — evidence meets the condition · PARTIAL — say exactly what is missing · FAIL — missing or wrong · N/A — does not apply, with reason. Project rule (AGENTS.md Q11): one audit round; real findings get fixed, minor ones are accepted — so mark each finding **REAL** or **MINOR**.

## 4. Reply format (chat only) — compact
1. Audited commit. 2. Verdict lines (every id once): PASS / PARTIAL / FAIL / N/A. 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (total 21). 5. Last line exactly: `TAG: BE-CHECKLIST-B3P1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B3P1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29f** with `hc send t29f "$(cat <<'REPORT' … REPORT)"`, then stop.

## 5. Confirmation check (after fixes)
Pass 1 audit (commit `9e57110a`): AGY PASS-WITH-MINORS (19/2/0), OpenCode FAIL tag (19/2/0, 2 REAL). Fixes: `layers/layers.json` 2.1.0 (table_owner_rule wording), `tools/gen_plans.py` 2.0.0 regenerates `feature-folder-map.json`, `service-layer-plan.json`, `api-route-plan.json` from layers.json with an ownership check (run it: `python3 -B design/backend/tools/gen_plans.py --check`), walkthrough record `layers/pass1-walkthrough.json` (2.1), and an UNSIGNED lock record `locks/s3-layers-pass1-v0.1.0.json` (2.2 — verify the SHA-256 values match the files).
Re-check the same 21 checkpoints at the current HEAD and confirm each finding closed. Tags: `BE-CHECKLIST-B3P1C` (AGY) · `BE-CHECKLIST-B3P1C-OC` (OpenCode). Deliver to t29f.
