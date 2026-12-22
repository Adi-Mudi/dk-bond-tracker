# Checklist audit · Requirements (step 4.2) — documentation batch 8 (Feature–Component Map groups 4 to 8, 22 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Batch 7 (map groups 1–3) is closed. This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Feature-Comp Map**, groups 4–8 (checkpoints 4.1–8.2). The front-end design is locked and never edited. **This batch touches the database design (generated coverage only); its separate report is `docs/reviews/db-changes/2026-12-18-build-order.md`.**

Changed: `docs/planning/feature-component-map.csv` (Build Order FEAT-181 9 → 10, FEAT-182 9 → 11 — finding D8-F-01; new derived column Needed by; Status now taken from the Feature Inventory — D8-F-02); `design/db/coverage/crud-matrix.csv` regenerated and database lock 02 v0.5.0 + CR-014; `docs/reviews/requirements/gen_handoff_files.py` 1.4.0 (Needed by, Status, cycle and build-order checks); `docs/planning/handoff-record.md` 0.7.0 §7 (build order 1 to 11, critical path).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch08.json` (15 pass, 7 partial). Look hardest at:
- **D8-F-01 and CR-014:** were FEAT-180 → 181 → 182 really in one wave? Did only the two `build_order` cells of `crud-matrix.csv` change? Is CR-014 recorded right in `design/db/locks/02_requirements-coverage_pass1_lock.md`, and is the report true? Is there any other dependency that breaks the order or forms a cycle (re-run your own graph check)? Is the critical path in §7 right?
- **D8-F-02:** is deriving the map's Status from the Feature Inventory right; does any tool read the map's Status?
- **Needed by:** is it the exact reverse of Depends On?
- **Verdicts:** 4.3, 4.5, 4.6, 6.1–6.6 (page overview as a filter of the CSVs), 7.1–7.4; partials 4.2, 4.4, 4.7, 5.1, 6.7.
- **Side effects:** database `gen_coverage`, `gen_docs`, `gen_locks`; back-end `gen_coverage`, `gen_plans`; every lock and version check; `gen_handoff_files.py --check`.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 22). 5. Last line exactly: `TAG: RQ-DOC-B8 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B8-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
