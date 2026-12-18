# Checklist audit · Requirements (step 4.2) — documentation batch 7 (Feature–Component Map groups 1 to 3, 18 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
The Handoff, Feature Inventory and Component Inventory parts are closed. This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Feature-Comp Map**, groups 1–3 (checkpoints 1.1–3.6; ids repeat across sub-tabs, use the Feature-Comp Map ones). The front-end design is locked and never edited.

Changed: `docs/planning/feature-component-map.csv` — FEAT-194 loses the unknown component "AA" (finding D7-F-01); six derived columns after the ten checklist columns (Vendor, Processors (personal data), Roles allowed, Feature flag, NFR / security IDs, Analytics events). `docs/reviews/requirements/gen_handoff_files.py` 1.3.0 — the map columns and `validate_map()` (blank cells, IDs in the inventories, operations in `contracts/openapi.yaml`, tables in `design/db/schema.sql`).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch07.json` (13 pass, 5 partial). Look hardest at:
- **D7-F-01:** is "AA" really the rating text drawn by E13 (Search board, `search_design_notes.md` "rating chips", FEAT-199 uses E13)? Is removing it right?
- **The new columns:** Vendor from the back-end coverage gateways (plus FEAT-163 Drive), Processors from `design/integration/integration-design.json` ("only Google touches personal data"), roles and flag from the Feature Inventory. Are they true? Is FEAT-118 carrying Google right (the back end links it to every operation)?
- **The check:** does `validate_map()` do what 3.6 asks; does it read the right schema and contract? Are the ten checklist columns and every other cell unchanged except as stated?
- **Verdicts:** 2.6 (no message channel), 2.9 (CODEOWNERS), 3.2 (E7 orphan deprecated = pass?), 3.5; partials 1.2, 2.8, 2.10, 3.1 (engine features not in the map because of the database CRUD matrix).
- **Side effects:** database `gen_coverage`, `gen_docs`, `gen_locks` (they read the map), back-end checks, locks, versions.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 18). 5. Last line exactly: `TAG: RQ-DOC-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B7-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
