# Checklist audit · Requirements (step 4.2) — documentation batch 12 (Traceability groups 1 to 3, 18 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
The Handoff, Feature Inventory, Component Inventory, Feature-Comp Map and Domain Model parts are closed. This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Traceability**, groups 1–3 (checkpoints 1.1–3.8).

Changed: `docs/planning/traceability-matrix.csv` rebuilt by the new `docs/reviews/requirements/gen_traceability.py` — one row per feature (235, from `feature-inventory.csv` and the map) and per requirement of every kind: the RTM's 308 (attributes from the PRD and the core data rules), 34 NFR (`design/nfr/nfr-design.json`), 20 security (`design/security/security-design.json`), 4 outside interfaces (`design/integration/catalog.json`); 16 columns; the evidence columns are kept by ID (finding D12-F-01). `docs/planning/handoff-record.md` 0.8.0 §11 traceability rules.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch12.json` (10 pass, 7 partial, 1 n/a). Look hardest at:
- **The matrix against its sources:** spot-check at least 20 rows across all five kinds (ID, description, source, design element, verification method, test case, status mapping accepted → Draft, on_hold → Deferred, superseded → Retired); are any NFR or SEC IDs missing (all ids in the registers vs the matrix)? Are the 25 High-risk features the ones with two methods? Were the old feature rows' evidence columns kept?
- **§11 rules:** true and complete for 2.5, 3.5, 3.7; the regulation statement against the security design's regulation check (3.6 n/a).
- **Verdicts:** is any pass a partial (2.1, 2.3, 2.5, 3.2, 3.5, 3.7), or a partial a pass?
- **Side effects:** no tool read the old matrix (check); `gen_traceability.py --check`, every other check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 18). 5. Last line exactly: `TAG: RQ-DOC-B12 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B12-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
