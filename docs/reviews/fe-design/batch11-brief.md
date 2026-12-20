# Checklist audit · Front-end design batch 11 — Performance & Quality (S11, 36 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 11` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch: point FE-B-10 in `developer-list.json`.

## 1. What to audit
All 36 checkpoints of S11. Author's verdicts and evidence: `docs/reviews/fe-design/batch11-performance.json` (files without a folder are in `design/frontend/stitch/confirmed/`).
Look hardest at: rows taken from design/nfr (do they cover the Flutter side?); FE-B-10 — is each of its four rules really unwritten (check design/nfr, design/backend/data-access, contracts)?; the 3.5 s start target against the 2 s of the checklist; the 5 "n/a" verdicts.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 36). 5. Last line exactly: `TAG: FE-CHECKLIST-B11 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B11-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch11-performance.json` › `round_1`. Check rows 1.4, 2.1, 2.2, 2.6, 2.7, 3.5, 4.2, 5.2 and points FE-B-09 and FE-B-10. Also new: S4-L5-7.17 assumes no sync time on About and Search, but the decided global top bar (FE-S-16) shows it and the bell number everywhere; is the solution in FE-B-10 (asked once, shared) right?
