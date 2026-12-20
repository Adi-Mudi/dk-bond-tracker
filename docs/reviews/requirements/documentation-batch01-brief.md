# Checklist audit · Requirements (step 4.2) — documentation batch 1 (Handoff groups 1 to 3, 26 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Step 4.2 audits the requirements against 7 checklists. The overview checklist is closed (93 of 93). This is the first batch of `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`, 368 checkpoints): sub-tab **Handoff**, groups 1–3 (checkpoints 1.1–3.11). The checklist runs the handoff after the Design Gate; here the Design Gate (6.1) is not done yet, so entry ticks and "marked complete" stay partial. The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is locked and is never edited.

New: `docs/planning/handoff-record.md`; `docs/planning/feature-inventory.csv` and `component-inventory.csv` (generated from the two HTML living documents, with Source, Approved by, Drafted by); generator `docs/reviews/requirements/gen_handoff_files.py`. Changed: `docs/planning/feature-component-map.csv`, columns "API Endpoint" and "DB Table(s)" only, now generated from the locked back-end coverage `design/backend/coverage/coverage.csv` (finding D1-F-01).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch01.json` (15 pass, 10 partial, 1 n/a). Look hardest at:
- **D1-F-01:** is the old map really wrong (95 "none" rows with operations, 5 other operations, 200 retired table names)? Are the new columns equal to the back-end coverage for every feature, and is every other column of the map unchanged (`git diff <parent> <commit> -- docs/planning/feature-component-map.csv`)? Do the database tools still pass (`design/db/tools/gen_coverage.py --check`, `gen_docs.py --check`, `gen_locks.py --check`)?
- **Truth of handoff-record.md:** page purposes against the features of each page, feature counts per page (total 226), sensitive flags and protections (SEC-12, SEC-13, ST-X2, Q1), motion rules (app_essentials §8, HO-NFR-07), the analytics n/a (ADR-OBS-0001), entry states. Anything invented?
- **The generator:** does `--check` pass, are the CSVs exactly the HTML tables plus the three added columns, are the page → source mappings right (each file exists)?
- **Verdicts:** is any pass really a partial (for example 1.5, 3.3, 3.11), or any partial a pass?
- **Side effects:** every check (`tools/versioning/check_locks.py`, `check_versions.py --base origin/feat`, back-end `check_locks.py --check`, `gen_coverage.py --check`, contract lock).

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 26). 5. Last line exactly: `TAG: RQ-DOC-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B1-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `documentation-batch01.json` › `round_1` (now 12 pass, 13 partial, 1 n/a). Check `docs/planning/handoff-record.md` 0.1.1 §4: the protection paragraph cites FE-S-02 and FE-D-02 (not Q1 / Q3) and lists FE-S-23 and the Search / Goals masking fixes as open; About is sensitive (feedback message); the motion paragraph has the 150 / 300 / 400 ms scale of `app_essentials.html` §8; the gesture paragraph follows §13 (tap, scroll, sheet drag-down keeps entries, remove = type the ISIN + hold 2 s, banned gestures, system edge swipe) with the hold-2 s feedback gap, FE-B-11 and HO-NFR-07 (2) open. Rows 3.3, 3.9 and 3.11 are now partial with those reasons. Is anything still untrue or missing, and is any other verdict wrong? Re-run every check.
