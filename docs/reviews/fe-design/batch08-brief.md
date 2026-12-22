# Checklist audit · Front-end design batch 8 — Pages (S8, 30 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 8` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: `docs/reviews/fe-design/requirement-screen-check.json` (all 260 requirements compared with the boards), points FE-S-16 to FE-S-21 and FE-B-08, a final FE-S-01, a corrected FE-D-08 (the About page shows a DK mark), two more texts, five small pages on the navigation map, and WL-A1, PF-A1, AL-A1, SE-A1, AB-A1 aligned to the global top bar (PRD, RTM and the generated lists).

## 1. What to audit
All 30 checkpoints S8-L1-1.1 … S8-L3-10.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch08-pages.json`.
Look hardest at: the 260 rows — render the boards (headless Chrome, window 2000 wide) and check the result of every row, above all the ones marked `drawn`; FE-S-18 (is it true that no other version 1 path links a bond to a goal? check updateBond, moveBond, createGoal, the boards and the phases); FE-S-20 (is the difference between Danger / Delayed and Matured / Settled defined anywhere?); is any undrawn target of a button missing in FE-S-19?; are all points fair to a design the Developer verified?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 30). 5. Last line exactly: `TAG: FE-CHECKLIST-B8 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B8-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch08-pages.json` › `round_1`. Check the ten corrected rows of `requirement-screen-check.json`, FE-S-19, FE-S-16, FE-B-08, the new ways on the map, and rows 1.4, 3.2, 8.1.
