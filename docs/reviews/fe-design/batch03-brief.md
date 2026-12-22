# Checklist audit · Front-end design batch 3 — IA & Flows (S3, 39 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a clone under /tmp when you need to run something. Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
The app: Flutter Android app + embedded Python engine, one owner, one phone, no server, no export. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is LOCKED by the Developer and is good; it was never checked against its checklist. This audit reads it and changes nothing in it. A point that would change a screen goes to the Developer, so be sure before you raise one: quote the file and say what the owner would see. Checklist: `tools/checklists/design/03_front-end.json`, 13 batches; print this one with `python3 -B docs/reviews/fe-design/show_batch.py 3` (md5 `7bca8ed4afbd6d4d7f46f2f476cee701`). Verdict `gap` = missing. Approvals are PROVISIONAL; the Developer signs once at the end.
New in this batch, all outside the locked folders: `docs/planning/app-navigation.yaml` (one source) and `app-navigation.html` (made by `make_navigation.py`), now with the seven main tasks and their fail / cancel / offline paths; points FE-S-08, FE-D-10, FE-B-03 and a corrected FE-D-05 and FE-D-04 in `developer-list.json`. Batches 1 and 2 are closed or closing.

## 1. What to audit
All 39 checkpoints S3-L1-1.1 … S3-L4-8.2. Author's verdicts and evidence: `docs/reviews/fe-design/batch03-ia-flows.json`.
Look hardest at: does every screen, way and flow in the YAML match the locked screens and the requirements, is any missing or invented?; are the fail, cancel and offline answers true (requirements, contract, back-end design)?; are the 9 "n/a" verdicts really not applicable to a one-owner phone app without accounts, analytics and outside links?; are FE-S-08, FE-D-10 and FE-B-03 true, fair and clearly worded?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PASS/PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 39). 5. Last line exactly: `TAG: FE-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch03-ia-flows.json` › `round_1`. Check these changes and anything they could break: `state` on six screens, the NSDL list, the "takes too long" column, the goal menu under Goal detail, Add Bond as a sheet (the mismatch in FE-D-04 is withdrawn), FE-S-07 wording, the new points FE-S-09 and FE-S-10, and the n/a rows that depend on FE-D-10.
