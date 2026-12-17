# Checklist audit · Contract design batch 11b — Contract Lock (S11) groups 3–4 (16 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted; no git write command. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Same method as batch 1 (`batch01-brief.md` §0). AGENTS.md "Checklist Audit Loop" applies. Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 11` (checklist md5 `aaa57c731042dba2999955a41bd68819`) — audit only groups 3–4 (S11-L2-3.1 … S11-L2-4.7). Batch 11a (groups 1–2) is closed. Batches 1–10 are closed (records `docs/reviews/contract-design/batch*.json`).
**Scope note:** the contract cannot be fully locked on this branch — the release tag is made only by release.yml on landing (AGENTS.md versioning rule 1), Stage 6 waits on the front-end owner (HO-FE-05), CI items wait on the Developer (HO-CT-12 / 13 / 15 / 16) and every gate waits on the Developer's signature. This batch records a PROVISIONAL baseline; judge whether each verdict is honest and whether the lock records are correct and complete.

## 1. What to audit
Author's verdicts: `docs/reviews/contract-design/batch11b-lock.json`. New in this batch: RTM `contract_items` on all 304 rows (docs/requirements/dk_bond_tracker_global_rtm_20261130.json), status accounting in contracts/locks/contract-baseline.json (pending_changes, history), 4 glossary terms (docs/planning/glossary.csv), catalog EX-9 review. Run `python3 -B contracts/locks/check_contract_lock.py --check` and `python3 tools/versioning/check_versions.py --base origin/feat`.
Look hardest at: 3.1 (sample RTM contract_items against design/backend/coverage/coverage.csv and design/db/coverage/business-rules.csv; is any requirement that needs an interface marked presentation-only?); 3.3 honest split (breaking changes approved but CI gate not yet); 3.5 threat-model coverage of every outside boundary; 3.6 no TBD; 4.2 back-end consistency; 4.7 status accounting accuracy (pending_changes matched by name — over- or under-matched?).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 16). 5. Last line exactly: `TAG: CT-CHECKLIST-B11B <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B11B-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
