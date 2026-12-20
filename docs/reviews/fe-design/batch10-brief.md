# Checklist audit · Front-end design batch 10 — Accessibility & Inclusion (S10, 40 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 10` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: point FE-S-22, a corrected FE-B-07 (the quality targets already name the keyboard per field), one more text, and two corrected rows (3.9 of batch 7, 6.3 of batch 8).

## 1. What to audit
All 40 checkpoints S10-L1-1.1 … S10-L4-8.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch10-accessibility.json` (`app_essentials.html` is in `design/frontend/stitch/confirmed/essentials/`).
Look hardest at: FE-S-22 — run `scan_screens.py` (Chrome) and judge the 16 low-contrast texts yourself: is only one kind a real app text?; rows marked `pass` from the quality targets (design/nfr) — do they really say it?; the sentences on Switch Access, bold text and higher contrast; the 6 "n/a" verdicts; the two corrected rows.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 40). 5. Last line exactly: `TAG: FE-CHECKLIST-B10 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B10-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch10-accessibility.json` › `round_1`. Check rows 3.4, 3.6, 3.7, 4.2, 4.4, 4.5, 4.6, 5.4, 6.1, 8.2, the new point FE-B-11 and FE-S-19.
