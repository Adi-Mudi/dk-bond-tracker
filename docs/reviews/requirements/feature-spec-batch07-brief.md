# Requirements audit · feature-spec checklist batch 7 (step 4.2 batch 44) — Review & Approval subtab, 71 checks (the last part)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 5 Review & Approval (groups 1–10). Once per project: rules in the template, scaffold and lint, shown in the pilot. This commit adds README §12 (the review checklist: reviewers by role, time limit, gate, review items, automatic blockers, record fields, version and hash, change after approval, unknowns, boundaries, living document, Definition of Ready, measures) and the statuses In review and Verified; lint 1.6.0; the pilot `docs/specs/FEAT-009.md` 0.8.0 (status Approved, PROVISIONAL, with conditions) with §9 assumptions in full, unknowns and boundaries, §10 review record and items, §13 approval and readiness; and the lock record `docs/planning/locks/FEAT-009-v0.8.0.json` (SHA-256 of §1–§12). Record: `docs/reviews/requirements/feature-spec-batch07.json` (67 pass, 4 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 71 rows: is the verdict right and the evidence real? Are the 4 partials (7.1, 7.6, 7.7, 10.2) honest, and is 5.4's adaptation (decision log in §9) fair?
- FEAT-009 §10: are the review items and the record true to what the audits of batches 1–6 found? Is "approved with conditions" the right outcome, and are the conditions and deadlines right?
- FEAT-009 §9 and §13: are the assumptions, boundaries, readiness and version history true? Does the lock record cover §1–§12 with the right hash (`check_locks.py`)?
- The lint: does it catch a NEEDS CLARIFICATION marker in an approved spec, a STALE marker without date and owner, a missing §10 field, and an approved spec without readiness or lock record?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 71. Last line exactly: `TAG: RQ-FS-B7 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B7-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY PASS-WITH-MINORS (two assumption lists in §9; no "who" in the decision log; the 5.4 note claimed a header pointer; the lint missed the §10 "Where" field), OpenCode PASS. Fixes (6299ef97): FEAT-009 0.8.1 (wording only) — one assumptions list in the "We assume … because … If not …" form, the decision log has a Who column; new lock record `docs/planning/locks/FEAT-009-v0.8.1.json` (supersedes v0.8.0); the 5.4 note corrected; lint 1.6.1 checks "Where". Also in the range: ff8f5530 updates only the planning pages (the order actually followed). Check each fix, that nothing else changed (`git diff fe4be18d <commit>`), and re-run the checks. Never run rm.
