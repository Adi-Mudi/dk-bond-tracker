# Checklist audit · Contract design batch 7 — Stage 4 Async & Events Contract (S7, 102 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batches 1–6 passed with both auditors. AGENTS.md "Checklist Audit Loop": every finding (REAL and MINOR) is fixed and re-audited until both auditors PASS.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 7` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 102 checkpoints S7-L1-1.1 … S7-L4-11.3.** Author's verdicts: `docs/reviews/contract-design/batch07-stage-4.json` (pass 18, n/a 84). Row 1.1: "Stage 0 output includes Stage 4? No → mark this tab N/A and stop". `contracts/stage_selection.json` records Stage 4 = No; batch 3 asked both auditors whether that is still right with 8 in-process jobs and both said yes.
Judge: is Stage 4 = No still true at HEAD (any broker, queue, webhook, event stream, AsyncAPI channel or out-of-process scheduler in `contracts/`, `design/backend/`, `requirements*.txt`, `.github/workflows/`)? Is N/A correctly applied? The group-10 "common async errors" rows each carry their own reason, checked against the in-process jobs in `design/backend/async-jobs/` (async-detail.json, async-catalog.json) — is each reason true and specific to its row (10.8 time zone and 10.9 missed-run need the closest look)?
Out of scope: other subtabs.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 102). 5. Last line exactly: `TAG: CT-CHECKLIST-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B7-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (commit `d40fdb2a`): AGY FAIL (10.9 REAL, 10.8 / 10.14 MINOR); OpenCode FAIL (10.9 REAL, 10.8 MINOR). Dispositions: `batch07-stage-4.json` › round_1. Diff: `git diff d40fdb2a <round-2 commit> -- docs/reviews/contract-design/batch07-stage-4.json`.
Re-check only rows **S7-L4-10.8, 10.9, 10.14**. Read files with `git show <round-2 commit>:<path>` (the working tree may hold the PM's uncommitted next-batch edits — ignore them).
Reply as in §3 (counts out of 3). Last line exactly: `TAG: CT-CHECKLIST-B7R2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B7R2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
