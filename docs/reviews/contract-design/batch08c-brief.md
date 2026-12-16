# Checklist audit · Contract design batch 8c — Stage 5 Third-party Contract (S8) groups 8–10 (30 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). Batches 8a and 8b passed with both auditors. AGENTS.md "Checklist Audit Loop" applies.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 8` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only rows with group number 8, 9 and 10.

## 1. What to audit
**30 checkpoints S8-L3-8.1 … S8-L4-10.3.** Author's verdicts: `docs/reviews/contract-design/batch08c-stage-5.json` (pass 19, n/a 8, partial 1, pending 2). Contract: `contracts/third_party_contract.json` 1.0.2-dev.7 (`git diff <commit>~1 <commit> -- contracts/third_party_contract.json`).
Look hardest at: `3_6_wrapper_tests` (rewritten — OpenCode's batch 8b round-2 scan finding: the legacy suite "PASS today" was deleted 2026-12-15); the n/a webhook rows 8.1–8.3, 8.6–8.10 (is "no webhooks" still true, and is n/a right for 8.6 / 8.7?); `8_13_data_return_on_exit`; the group-9 "checked absent" reasons; freeze-gate rows 10.1–10.3 (is the open list in 10.2 complete — every partial / pending row of 8a, 8b and 8c?).
Out of scope: groups 1–7 (closed).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 30). 5. Last line exactly: `TAG: CT-CHECKLIST-B8C <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B8C-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
