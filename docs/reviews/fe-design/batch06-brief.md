# Checklist audit · Front-end design batch 6 — Components (S6, 68 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 6` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: `docs/reviews/fe-design/shared-components.proposed.json` (one list instead of three, closes CMP-P1 after approval), `check_components.py`, points FE-D-11 and FE-B-06 in `developer-list.json`. Batch 5 round 2: both wordings are corrected.

## 1. What to audit
All 68 checkpoints S6-L1-1.1 … S6-L4-18.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch06-components.json` (file names without a folder are in `design/frontend/stitch/confirmed/`).
Look hardest at: the proposed list — is each part really drawn on the pages named in `used_on`, is a part missing that two pages share, is anything in `not_shared` still needed in version 1, are the 10 first parts sensible?; rows marked `pass` as "a rule for code that does not exist yet" — does the rule really exist in the cited text?; FE-D-11 and FE-B-06: true, fair, clearly worded?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 68). 5. Last line exactly: `TAG: FE-CHECKLIST-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B6-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch06-components.json` › `round_1`. Check `shared-components.proposed.json` (page use, SettingRow, ActionStack, ToTopButton, checkbox), rows 8.3, 12.1, 17.1 and the wording of FE-D-11 and FE-B-06.
