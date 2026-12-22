# Checklist audit · Contract design batch 6 — Stage 3 Inter-service Contract (S6, 92 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batches 1–5 passed with both auditors. From now on the AGENTS.md "Checklist Audit Loop" applies: every finding (REAL and MINOR) is fixed and re-audited until both auditors PASS.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 6` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 92 checkpoints S6-L1-1.1 … S6-L4-11.3.** Author's verdicts: `docs/reviews/contract-design/batch06-stage-3.json` (pass 15, n/a 77). Checklist row 1.1 says: "Stage 0 output includes Stage 3? No → mark this tab N/A and stop". `contracts/stage_selection.json` records Stage 3 = No (reason corrected and passed in batch 3).
Judge: is Stage 3 = No still true at HEAD (one engine process in one APK; any second service, separate repo or inter-process link anywhere in `contracts/`, `design/backend/`, `.github/workflows/`)? Is N/A correctly applied — any row that must be answered even when the tab is N/A? Are the group-10 "checked absent" rows honest? Is anything inside this app (for example the Flutter app ↔ engine link, or the in-process jobs) wrongly treated as inter-service, or wrongly left out?
Out of scope: other subtabs.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 92). 5. Last line exactly: `TAG: CT-CHECKLIST-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B6-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## 4. Round 2 — re-check of the round 1 findings
Round 1 (commit `2d5f6919`): AGY PASS 92/92; OpenCode PASS-WITH-MINORS (10.9, 10.11, 10.12: verdict right, reason not row-specific; residual: re-open trigger citation). Under the Checklist Audit Loop every finding is fixed and re-audited. Dispositions: `batch06-stage-3.json` › round_1. Diff: `git diff 2d5f6919 -- docs/reviews/contract-design/batch06-stage-3.json`.
Re-check only the **12 group-10 rows** S6-L4-10.1 … 10.12 (the re-open trigger text changed on all of them; 10.9, 10.11, 10.12 have new reasons).
Reply as in §3 (counts out of 12). Last line exactly: `TAG: CT-CHECKLIST-B6R2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B6R2-OC <…>` (OpenCode). Deliver to **t29n** with `hc send`.
