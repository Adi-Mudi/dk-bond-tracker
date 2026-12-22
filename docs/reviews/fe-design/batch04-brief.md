# Checklist audit · Front-end design batch 4 — Foundations (S4, 45 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 4` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: `docs/reviews/fe-design/tokens.proposed.json` (proposal for FE-D-01, DTCG 2025.10), `check_tokens.py`, `measure_styles.py` (what the boards really use; needs Chrome, takes about a minute), points FE-S-11, FE-B-04 and reworded FE-D-01 and FE-S-05 in `developer-list.json`.

## 1. What to audit
All 45 checkpoints S4-L1-1.1 … S4-L4-7.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch04-foundations.json`.
Look hardest at: is every value in the proposal taken from DESIGN.md, app_essentials or the drawn boards, and is anything invented (text styles, line heights, the second shadow)?; is the file valid DTCG 2025.10?; would the proposal change how a screen looks anywhere beyond FE-S-11?; are the measured numbers right (63 % below 12, 11 % below 10; the count includes notes drawn on the boards)?; is FE-S-11 fair to a design the Developer verified, and is the statement about Google and Apple (smallest text 11) correct? Sources: developer.android.com/develop/ui/compose/designsystems/material3 (labelSmall 11/16) and developer.apple.com/design/human-interface-guidelines/typography (iOS minimum 11 pt); the 7 "n/a" verdicts.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 45). 5. Last line exactly: `TAG: FE-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch04-foundations.json` › `round_1`. Check the changed token values against `measure_styles.py` (new: lineheight, tracking, control, cardpad), `check_tokens.py` (edges), rows 2.1, 2.4, 3.5, 2.10, and the wording of FE-D-01, FE-S-12 and FE-B-04.
