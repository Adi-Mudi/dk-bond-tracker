# Requirements audit · feature-spec checklist batch 5 (step 4.2 batch 42) — Requirement Rules subtab, 51 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 3 Requirement Rules (groups 1–13). Once per project: rules in the template and lint, shown in the pilot. This commit adds the header field Reviewer (README, scaffold, lint); README §5 rule 2 (the FR table: one behaviour, priority, source, derived with parent, rationale, status flow, verification, criteria), rule 9 (classification tests) and rule 10 (business rules live in the global catalog); lint 1.4.0 (FR table shape, not all Must, every FR realised by an existing criterion, every criterion names existing FRs, an approved spec names a reviewer); the pilot `docs/specs/FEAT-009.md` 0.6.0 with the FR table (FR-001 … FR-009; FR-008 and FR-009 split out), §4 business rules (dependencies follow with Impact & Launch) and §9 (open questions, assumptions, decision log). Record: `docs/reviews/requirements/feature-spec-batch05.json` (50 pass, 1 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 51 rows: is the verdict right and the evidence real? Is the 1 partial (9.4) honest; is 2.5's adaptation (DBC-nn instead of BR-n) fair?
- FEAT-009 §2 FR table: one behaviour per FR? Sources real (PRD WL-C2, C3, C5, C7, X1; SEC-18; DS-05; contract authRequired client action)? Derived marks right? Priorities sensible? Every FR ↔ criterion link true?
- FEAT-009 §4 and §9: are the rules (DBC-12, DBC-28 / B10, DS-05 in `design/backend/inputs/inputs.json`) and assumptions (A6 in `docs/planning/assumptions.md`) quoted rightly?
- The lint: does it enforce what README §5 rules 2, 9, 10 and the Reviewer field claim? Does the banned-word exemption for the priority word "Should" stay narrow (table cell only)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 51. Last line exactly: `TAG: RQ-FS-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B5-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY PASS-WITH-MINORS (stale "FR-001 to FR-006" line; FR-006 dropped the "no lookup during the wait" behaviour that AC-7 (2) asserts; the lint accepted an empty or owner reviewer), OpenCode PASS. Fixes (9e546f35): FEAT-009 0.6.1 — FR-010 "While a source's wait time is running, the app shall send no lookup" (Should, derived from SEC-18 and DS-05), AC-7 names FR-006 and FR-010, the range line says FR-001 to FR-010; lint 1.4.1 fails an approved spec whose reviewer is empty, pending or the owner. Check each fix, that nothing else changed (`git diff 0f7ac8fc <commit>`), and re-run the checks. Never run rm.
