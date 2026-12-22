# Checklist audit · Front-end design batch 5 — Content & Localisation (S5, 35 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 5` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: `docs/reviews/fe-design/screen-texts.proposed.json` (texts that are not true, unclear texts, word list, one message per error code) and points FE-S-13, FE-S-14, FE-B-05 in `developer-list.json`.

## 1. What to audit
All 35 checkpoints S5-L1-1.1 … S5-L3-7.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch05-content.json`.
Look hardest at: is each of the 14 "not_true" texts really on the board and really untrue (requirements, security, contract, DBC-01, OD-AR-1, SEC-P7), and is the proposed text true in version 1?; is any other untrue text on a board missing from the list?; do the error messages cover every code and situation of the contract, correctly and without blame or codes?; does the word list contradict the requirements, the glossary or the locked labels?; the 8 "n/a" verdicts (one owner, English only).

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 35). 5. Last line exactly: `TAG: FE-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch05-content.json` › `round_1`. Check the changed entries of `screen-texts.proposed.json` (backup, brokers, CAS, Sync / Fetch, all conflict and fetchFailed situations against contracts/openapi.yaml), rows 3.4 and 6.3, and the wording of FE-S-13, FE-S-14, FE-B-05.
