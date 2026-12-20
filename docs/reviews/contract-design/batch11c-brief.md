# Checklist audit · Contract design batch 11c — Contract Lock (S11) groups 5–9 (36 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 11` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 5–9 (S11-L3-5.1 … S11-L5-9.5). Batches 11a and 11b are closed. Batches 1–10 are closed (records `docs/reviews/contract-design/batch*.json`).
**Scope note:** the contract cannot be fully locked on this branch — the release tag is made only by release.yml on landing (AGENTS.md versioning rule 1), Stage 6 waits on the front-end owner (HO-FE-05), CI items wait on the Developer (HO-CT-12 / 13 / 15 / 16) and every gate waits on the Developer's signature. This batch records a PROVISIONAL baseline; judge whether each verdict is honest and whether the lock records are correct and complete.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch11c-lock.json`. New in this batch: contracts/catalog.json governance.change_control (rows 7.1–7.12), HO-CT-16 extended with the CI checksum step, contracts/locks/contract-baseline.json 0.1.0-dev.7 (OpenCode 11b minor: apps/backend/.importlinter.ini → TP3-P11; layer_contract → HO-CT-05 — please confirm). Run `python3 -B contracts/locks/check_contract_lock.py --check` and `python3 tools/versioning/check_versions.py --base origin/feat`.
Look hardest at: group 7 (is each change-control rule concrete and usable by one developer, or only words?); 6.1 / 8.7 (what the repository can and cannot show about branch protection); 8.x (avoided, or only claimed?); 9.x (no row passed while the lock is PROVISIONAL); 5.1 n/a reason.

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 36). 5. Last line exactly: `TAG: CT-CHECKLIST-B11C <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B11C-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
