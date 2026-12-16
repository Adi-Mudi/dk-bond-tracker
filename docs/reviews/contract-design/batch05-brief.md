# Checklist audit · Contract design batch 5 — Stage 2 Internal Layer Contract (S5, 96 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same system and method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batches 1–4 passed with both auditors. No backend code exists yet (`backend/src/` holds README skeletons only); the layer rules are design and configuration, checked against the back-end design.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 5` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 96 checkpoints S5-L1-1.1 … S5-L4-11.3.** The author's verdict and evidence per row: `docs/reviews/contract-design/batch05-stage-2.json` (rows[]; pass 83, partial 5, pending 4, n/a 3, exception 1).
Changed in this batch (`git diff c9e21109 -- contracts/ .importlinter.ini`): `contracts/layer_contract.json` 1.2.0-dev.1 — CR-BE-01 resolved (2_catalog_current = the 12 feature services from `design/backend/service-layer-plan.json`), current notes on the backend/src layout, guard, legacy debt and tables, new rules 3.8 (not-found) and 5.7 (type check), open items; the signed 2026-12-13 text stays, the revision is PROVISIONAL. `.importlinter.ini` rewritten for `backend.src` (5 contracts). `contracts/catalog.json`: HO-CT-05.
Main sources: `contracts/layer_contract.json`, `contracts/internal_api_selection.json`, `.importlinter.ini`, `design/backend/layers/` (layers.json, layers-detail.json, three-layer-rules.json), `design/backend/feature-folder-map.json`, `design/backend/service-layer-plan.json`, `design/backend/locks/s3-layers-pass1-v0.4.0.json`, `design/backend/errors-logs/errors-and-logs.json`.
Judge: is every pass true? Does the new catalog match service-layer-plan exactly (services, levels, owned tables)? Are the 5 import-linter contracts valid import-linter syntax and faithful to layers.json enforcement.planned_contracts — and is anything important missing (the cross-feature repository ban is deferred to the first code, see the ini comment)? Is revising the signed record by an added revision acceptable (as in batch 3)?
Out of scope: later subtabs.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 96). 5. Last line exactly: `TAG: CT-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
