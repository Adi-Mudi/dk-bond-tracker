# Checklist audit · Front-end design batch 7 — Patterns & Interaction (S7, 71 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 7` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: points FE-S-15 and FE-B-07, a corrected suggestion for FE-S-07 in `developer-list.json`, and the part `questions` in `screen-texts.proposed.json`.

## 1. What to audit
All 71 checkpoints S7-L1-1.1 … S7-L4-8.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch07-patterns.json` (file names without a folder are in `design/frontend/stitch/confirmed/`, mostly `essentials/`).
Look hardest at: FE-S-15 — is it true in the database (trigger B7), the contract (updatePayment, moveBond, updateBond) and DBC-24 that a saved payment or move can never be corrected, and is the suggestion sound?; is the corrected FE-S-07 possible with updateBond?; is anything called "not written" in FE-B-07 written somewhere after all?; does each cited section really contain the rule of a `pass` row?; the 8 "n/a" verdicts.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 71). 5. Last line exactly: `TAG: FE-CHECKLIST-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B7-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch07-patterns.json` › `round_1`. Check rows 1.5, 1.6, 5.6, 5.7, 6.13 and the wording of FE-B-07 and FE-B-03.
