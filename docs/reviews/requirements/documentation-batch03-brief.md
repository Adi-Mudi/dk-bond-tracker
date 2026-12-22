# Checklist audit · Requirements (step 4.2) — documentation batch 3 (Feature Inventory groups 1 to 3, 22 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
The Handoff part is closed (batches 1–2). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Feature Inventory**, groups 1–3 (checkpoints 1.1–3.11; the ids repeat across sub-tabs, use the Feature Inventory ones). The front-end design is locked and never edited.

Changed: `docs/planning/feature-inventory.csv` is now the one living file (21 columns; 226 screen features plus 9 engine features FEAT-231..239 from the back-end job catalog; Status in the fixed list, the old "audited (…)" notes moved to the column Checked); `feature-inventory.html` is a generated view of the screen features; `docs/reviews/requirements/gen_handoff_files.py` 1.1.0 (derived columns, validation, view); `docs/planning/handoff-record.md` 0.3.0 (§3, §4, new §8 with the column rules); `docs/planning/open-questions.md` 0.2.0 (OQ-12, OQ-13).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch03.json` (10 pass, 12 partial). Look hardest at:
- **The migration:** for the 226 screen features, are ID, name, description, page and Depends On unchanged from the parent commit, and is Checked the old Status text? Are the derived columns right (Offline from the gateways of `design/backend/inputs/coverage.csv`, Risk class by the rule in handoff-record §8 and `RISK` in the tool, Requirement links = contract operations, Source per page)? Spot-check at least 15 rows, including High and Low ones.
- **The engine features:** does each FEAT-231..239 sentence match its job in `design/backend/async-jobs/async-catalog.json` and the rules it cites (DBC-14, DBC-36, DS-05, DBC-H2, DBC-H3)? Anything invented? Is Deferred right for 238 and 239?
- **Side effects:** the back-end tools read `feature-inventory.html` (`tools/be-design/gen_coverage.py`, `gen_plans.py`): are they still fresh, and do the back-end locks still match? Every other check too (`tools/versioning/check_locks.py`, `check_versions.py --base origin/feat`, `gen_handoff_files.py --check`, database checks, contract lock).
- **Verdicts:** is any pass really a partial (2.1, 2.2, 2.4, 2.5, 3.7, 3.9, 3.10), or any partial a pass?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 22). 5. Last line exactly: `TAG: RQ-DOC-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B3-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes (`documentation-batch03.json` › `round_1`), verdicts unchanged (10 pass, 12 partial): in `gen_handoff_files.py` 1.1.1 the risk rule counts any C/U/D letter in the coverage tables and any outside call as Normal (High 25, Normal 62, Low 148); Offline has three values (188 / 43 / 4), FEAT-163 and FEAT-231 need the network for the outside call; FEAT-237 cites `service-layer-plan.json` (SyncService.trigger_sync) and `crud-matrix.csv` (SYS-FETCH-MERGE); `feature-inventory.csv` gives Depends On for FEAT-231..239 (236 none) and new sentences for FEAT-231 (revoke retry, day-change steps) and FEAT-235 (5 tries, backoff, no Gmail grant = no try); `handoff-record.md` 0.3.1 §8. Check each against its source, re-check rows 3.7, 3.9, 3.10, confirm the 226 screen rows' ID, name, description, page and Depends On are still unchanged from 07afe17f~1, and re-run every check (the back-end tools still read the HTML).

## Round 3
AGY's round 2 minor is fixed: the third Offline value now reads "needs the network (a background job; while offline its outside call does not happen — retry rule per job in design/backend/async-jobs/async-catalog.json)" (`gen_handoff_files.py` 1.1.2, the four rows FEAT-233, 234, 235, 238 in `feature-inventory.csv`), and `handoff-record.md` 0.3.2 §8 says each job has its own retry rule and FEAT-233 is sent at most once. Check that only this wording changed and re-run every check.
