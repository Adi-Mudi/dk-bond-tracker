# Checklist audit · Stage 0 Foundation / Inputs (batch 2 of 11) — DK Bond Tracker back-end design

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `backend-design` · audited commit: the HEAD of `backend-design` when you start (report the hash).

## 1. This batch
**60 checkpoints: checklist subtab 2 "Backend Inputs" (= Stage 0 Foundation / Inputs).** Audit only these.
Print them (read-only): `python3 -B design/backend/checklist-audit/show_batch.py 2`. Use the printed ids `S2-L<level>-<id>` exactly.
Checklist: `tools/checklists/design/06_back-end.json` (v1.0.0, 999 checkpoints, md5 `8b8b46ee9058a1fcb190de13b593d598`).

## 2. Where the evidence is
- **Start here:** `design/backend/inputs/inputs.json` — the Stage 0 record: `register` (20 inputs with version, date, source, status, owner, receipt), `scope`, `stakeholders`, `quality_goals`, `consumer_flow`, `integrations`, `assumptions`, `client_behaviour`, `hot_paths`, `trust_boundaries`, `observability_needs`, `change_control`, `pending` (P1–P5), and `checkpoints` (all 60 ids, each with status + answer + evidence). **Verify each claimed evidence in its source file; do not take the record's word for it.**
- Folder map and rules: `design/backend/README.md`; stage tracker `design/backend/stages.json`.
- Inputs it points to: `docs/requirements/` (PRD, RTM, PSRS, DBC v1.6), `docs/planning/` (feature-inventory.html, glossary.csv), `contracts/` (openapi.yaml 0.2.9, shared-conventions.json, *_selection.json, layer_contract.json, third_party_contract.json), `design/db/` (inputs/inputs_baseline.md, coverage/, governance/, adr/), `frontend/confirmed/`, and the approved NFR / Security Plan / Test plan reference copies in `legacy/pre-professional/docs/planning/` (read-only reference, as the DB design used them).
- Read-only checks you may run: `python3 -B design/backend/tools/gen_plans.py --check` · `python3 -B design/backend/tools/gen_coverage.py --check` · `python3 -B design/backend/tools/gen_stage_tracker.py --check` (all must print fresh / none).

Product context: single-user Android app; a local Python (Flask) engine on 127.0.0.1:5000 inside the app owns one SQLite file; Flutter is the only client; no server, no tenants.
Known, accepted design rules: backend design is local-only, JSON documents (Born-JSON), one folder per design stage; the backend code will be written from scratch; `legacy/` code is reference only.

## 3. How to judge each checkpoint
- **PASS** — evidence exists and meets the condition (cite one file, section if useful).
- **PARTIAL** — some of it exists; say exactly what is missing.
- **FAIL** — missing or wrong.
- **N/A** — genuinely does not apply to a single-user, on-device app; give the reason. Missing ≠ N/A.
- A checkpoint recorded as **pending with owner + due date** meets the gate rule S2-L4-7.1 but is itself **PARTIAL** (say so); judge whether the owner and date are real and sufficient.

## 4. Reply format (in chat only, no files) — compact
1. **Audited commit:** `<hash>`
2. **Verdict lines** — every id of this batch exactly once: `PASS: …` · `PARTIAL: …` · `FAIL: …` · `N/A: id (reason), …`
3. **Findings table** for every PARTIAL and FAIL, most important first: `# | id | PARTIAL/FAIL | what is missing or wrong | evidence looked at | suggested fix (which file)`.
4. **Counts:** PASS / PARTIAL / FAIL / N/A (total 60).
5. **Last line exactly:** `TAG: BE-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: BE-CHECKLIST-B2-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. **Delivery:** send the complete reply to my terminal through herdr (`hc send t290 "$(cat <<'REPORT' … REPORT)"`), then stop. Do not wait for me to read your screen.

## 5. Re-audit (pass 2)
Pass 1 (commit `81d89de0`): AGY `BE-CHECKLIST-B2 PASS-WITH-MINORS` (48/12/0/0), OpenCode `BE-CHECKLIST-B2-OC PASS-WITH-MINORS` (51/9/0/0). Fixes are in `inputs/inputs.json` 2.1.0 (`audit`, `changelog`, `capacity`, `client_behaviour`, `pending` P1–P8) and `stages.json` 1.0.3 (`gate_hold`).
Re-audit **all 60** at the new HEAD with the same rules and reply format; in the findings table mark each pass-1 finding **closed** or **still open**. Items that are pending with a real owner and a calendar date stay PARTIAL by rule; say whether the owner and date are sufficient. Tags: `BE-CHECKLIST-B2R` (AGY) · `BE-CHECKLIST-B2R-OC` (OpenCode).
