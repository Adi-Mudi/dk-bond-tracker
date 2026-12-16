# Checklist audit · Contract design batch 11a — Contract Lock (S11) groups 1–2 (22 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 11` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 1–2 (S11-L1-1.1 … S11-L1-2.13). Batches 1–10 are closed (records `docs/reviews/contract-design/batch*.json`).
**Scope note:** the contract cannot be fully locked on this branch — the release tag is made only by release.yml on landing (AGENTS.md versioning rule 1), Stage 6 waits on the front-end owner (HO-FE-05), CI items wait on the Developer (HO-CT-12 / 13 / 15 / 16) and every gate waits on the Developer's signature. This batch records a PROVISIONAL baseline; judge whether each verdict is honest and whether the lock records are correct and complete.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch11a-lock.json`. New in this batch: `contracts/locks/` (contract-baseline.json, s1 / s2 / s5 pass 1 locks, s3 / s4 skip records, s6 blocked record, check_contract_lock.py), catalog EX-16, HO-CT-16, governance.baseline. Run `python3 -B contracts/locks/check_contract_lock.py --check` and `python3 tools/versioning/check_versions.py --base origin/feat`.
Look hardest at: 1.4 gate list per stage (cross-check the batch records); 1.9 + EX-16 (is the retro-dating argument honest?); 2.1 item list complete (any contract file missing?); 2.4 checksums match; 2.10 x-data-class coverage; the pending vs partial split.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 22). 5. Last line exactly: `TAG: CT-CHECKLIST-B11A <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B11A-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
