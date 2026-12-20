# Checklist audit · Contract design batch 3 — Stage 0 selection (S3, 48 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same system and method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batches 1 (Overview) and 2 (Inputs) passed with both auditors (records batch01-overview.json, batch02-inputs.json).
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 3` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 48 checkpoints S3-L1-1.1 … S3-L3-5.3.** The author's verdict and evidence per row: `docs/reviews/contract-design/batch03-stage-0.json` (rows[]).
Changed in this batch: `contracts/stage_selection.json` 1.1.0-dev.1 (`git diff 3ff0eead -- contracts/stage_selection.json`) — the record was frozen and signed 2026-12-03 against an older 11-parameter list; this revision answers the current checklist's 1.12–1.17, adds stage rules 2.7–2.12, revisit triggers, stage owner and order, boundary-map pointer, current notes on stale texts (IF-P1 decided, Gmail API only, 17 tables), closes S0-P3. The stage list (1, 2, 5, 6 Yes; 3, 4 No) is unchanged; the revision is PROVISIONAL (approval_record.revision_1_1_0).
Judge: is every answer true for this system (check against AGENTS.md IF-P1, `contracts/catalog.json`, `contracts/api_style_selection.json`, `contracts/third_party_contract.json`, `design/backend/async-jobs/`, `design/backend/feature-folder-map.json`)? Is Stage 4 = No still right with 8 in-process jobs (rows 2.4, 4.2 — the checklist says a cron makes Stage 4 a candidate)? Is editing a frozen record by an added revision acceptable, or should it be a new record? Is anything stale that the revision missed?
Out of scope: later subtabs.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 48). 5. Last line exactly: `TAG: CT-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (commit `d326e386`): AGY PASS-WITH-MINORS (1.3, 1.10, 2.6, 3.4 minor), OpenCode FAIL (2.3 REAL; 1.6, 2.1, 5.2 minor). All accepted; dispositions in `docs/reviews/contract-design/batch03-stage-0.json` › round_1. Diff: `git diff d326e386 -- contracts/stage_selection.json docs/reviews/contract-design/`.
Re-check only these **8 rows**: S3-L1-1.3, 1.6, 1.10 · S3-L2-2.1, 2.3, 2.6, 3.4 · S3-L3-5.2. Main point: the Stage 3 reason now uses the checklist's four conditions (1.1, 1.2, 1.6, 1.7) and keeps 1.9 as the separate compliance clause.
Reply as in §3 (counts out of 8). Last line exactly: `TAG: CT-CHECKLIST-B3R2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B3R2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
