# Checklist audit · Requirements (step 4.2) — documentation batch 5 (Component Inventory groups 1 to 3, 15 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
The Handoff and Feature Inventory parts are closed. This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Component Inventory**, groups 1–3 (checkpoints 1.1–3.8; ids repeat across sub-tabs, use the Component Inventory ones). The front-end design is locked and never edited.

Changed: `docs/planning/component-inventory.csv` is now the one living file (14 columns; Component ID split from the name; new Status, Replaced by, Flutter widget, Design link, Used by features, Owner); `component-inventory.html` is a generated view (first six columns in the same order, because `docs/reviews/fe-design/check_components.py` reads cells 0, 2, 3); new `docs/planning/asset-inventory.csv`; `docs/reviews/requirements/gen_handoff_files.py` 1.2.0; `docs/planning/handoff-record.md` 0.5.0 (§3, new §9).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch05.json` (9 pass, 6 partial). Look hardest at:
- **The migration:** for all 108 rows, are ID + name, size, sharing, variants, states and new-or-reused unchanged from the parent commit's CSV / HTML? Are Status (proposed / stable / deprecated) and the E7 deprecation honest (is E7 really unused, is "tracked automatically, FEAT-071" true)? Are the design links and "Used by features" right (spot-check 15)?
- **Passes:** 2.3 (is keeping the existing codes instead of CMP-NNN acceptable?), 2.5 (are the licences right; any other asset on the boards?), 3.5, 3.8.
- **Partials:** is each reason true (FE-D-11, FE-S-01, CI-3, CI-5, the "AA" token in the map)?
- **Side effects:** `check_components.py`, `gen_handoff_files.py --check`, back-end `gen_coverage.py --check` and `gen_plans.py --check`, every lock and version check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 15). 5. Last line exactly: `TAG: RQ-DOC-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B5-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
