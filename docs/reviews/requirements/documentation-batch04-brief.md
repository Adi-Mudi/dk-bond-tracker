# Checklist audit · Requirements (step 4.2) — documentation batch 4 (Feature Inventory groups 4 to 7, 17 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Batch 3 (Feature Inventory groups 1–3) is closed (`documentation-batch03.json`, 10 pass, 12 partial). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Feature Inventory**, groups 4–7 (checkpoints 4.1–7.2). The front-end design is locked and never edited.

Changed: `docs/reviews/requirements/gen_handoff_files.py` 1.1.3 (a Retired row needs a date and reason in the column Checked); `docs/planning/handoff-record.md` 0.4.0 §8 (retirement rule). No inventory row changed.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch04.json` (8 pass, 9 partial). Look hardest at:
- **Passes:** 4.1 (are all background jobs there; any import or admin task missed?), 4.2 (is a pass honest: consent rows, export forbidden by FE-D-02 / ST-X2, no account, delete flows — check each cited FEAT and ruling), 4.4, 5.2, 5.3 (does the validation do what the row says?), 5.4 (rule and check), 6.2, 6.3.
- **Partials:** is each reason true (4.3 privacy statement page FEAT-227 / FE-S-19, accessibility note HO-NFR-07 (1); 5.5 one role; 6.4 build order without priority)?
- **Side effects:** every check (`gen_handoff_files.py --check`, `tools/versioning/check_locks.py`, `check_versions.py --base origin/feat`, back-end `gen_coverage.py --check` and `gen_plans.py --check`, back-end `check_locks.py --check`, database checks, contract lock).

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 17). 5. Last line exactly: `TAG: RQ-DOC-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B4-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes (`documentation-batch04.json` › `round_1`; now 7 pass, 10 partial): row 4.2 is partial — the e-mail alert switch, Drive connect and auto-fetch consent are listed, the Gmail connect / address / disconnect flow is not (FE-S-19, not drawn); finding D4-F-01: FEAT-167's sentence in `feature-inventory.csv` is rewritten from ST-X2 and FE-D-02 (the old colour sentence kept in Checked); row 7.1 counts 12 + 8. Check these, that no other inventory cell changed, and re-run every check (the back-end tools read the HTML).
