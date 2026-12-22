# Checklist audit · Contract design batch 2 — Inputs (S2, 61 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same system and method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batch 1 (Overview) passed with both auditors in round 2 (`docs/reviews/contract-design/batch01-overview.json` › round_2).
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 2` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 61 checkpoints S2-L1-1.1 … S2-L3-5.6.** The author's verdict and evidence per row: `docs/reviews/contract-design/batch02-inputs.json` (rows[]).
Changed in this batch (`git diff e3c20618 -- contracts/catalog.json`): every arrow `boundaries[]` A1…A11 now carries initiator, sync/async + reason, data, trust_boundary, data_class, volume, failure_path, latency_budget, idempotency, consistency, features; new `boundary_rules`, `clients`, hand-offs HO-CT-02 (front-end design) and HO-CT-03 (RTM + feature map). Also `contracts/shared-conventions.json` x-conventions.extensible_enums wording (batch 1 residual note a).
Main input sources: `design/backend/inputs/inputs.json` (register BE-IN-01…20, capacity, client_behaviour, trust_boundaries, latency_budget, assumptions), `docs/planning/feature-inventory.html`, `docs/planning/feature-component-map.csv`, `docs/planning/` (PRD, RTM v1.1, `db_claude_core_rules_psrs_20261209.json` supersedes_items / front_end_design_needed), `design/frontend/stitch/confirmed/`, `design/db/inputs/inputs_baseline.md`, `contracts/stage_selection.json`, `contracts/third_party_contract.json`.
Check every number on the arrows against its source (capacity, latency D-BE0-1 / D-BE0-6, 64 KiB, feature counts 63 / 226 / 155 + 44 + 27). Judge the 6 partial rows (1.8, 1.17, 2.15, 3.3, 4.1, 4.7): are the gaps stated honestly and owned (hand-offs, OD-2, branch `flowchart`)? Is anything marked pass that is really stale or missing?
Out of scope: Stage 0 and later subtabs.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 61). 5. Last line exactly: `TAG: CT-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
