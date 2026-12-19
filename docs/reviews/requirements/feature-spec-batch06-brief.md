# Requirements audit · feature-spec checklist batch 6 (step 4.2 batch 43) — Impact & Launch subtab, 70 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 4 Impact & Launch (groups 1–10). Once per project: rules in the template, scaffold and lint, shown in the pilot. This commit adds README §11 (§4 business rules and dependencies; §12 six parts: breaking-change test, parallel window, data migration, downstream impact, additive changes, launch records), the scaffold function `dependencies()` (operation → features from the back-end coverage, table → other operations, a two-level feature grid from the feature–component map), lint 1.5.0 (the §4 dependency lines must match the sources; §12 parts), and the pilot `docs/specs/FEAT-009.md` 0.7.0 with §4 dependencies and §12. Record: `docs/reviews/requirements/feature-spec-batch06.json` (65 pass, 5 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 70 rows: is the verdict right and the evidence real? Are the 5 partials (1.2, 8.2, 8.4, 9.3, 10.2) honest? Is "not applicable for this feature, rule written in the template" a fair verdict for the migration (group 5), parallel window (4) and rollout rows?
- FEAT-009 §4: are the derived lines true against `design/backend/coverage/coverage.csv` and `docs/planning/feature-component-map.csv`? Is the "what crosses each link" text right? Is the client list complete (assumption A5, contract EX-8)?
- FEAT-009 §12: is each breaking-change answer, impact decision and launch record true (contract 0.4.3, schema, threat model TB3, NFR-CAP-001, NFR-REL-003, NFR-OBS-002, DC-004, DC-016, DC-020, ADR-0007, ADR-OBS-0001, user docs plan)?
- The scaffold and lint: does `dependencies()` derive correctly for other features (try one or two codes), and does the lint catch a drifted §4 line and a missing §12 part?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 70. Last line exactly: `TAG: RQ-FS-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B6-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY PASS-WITH-MINORS (FEAT-198 link direction; DS-05 row without FR-010; how-to title), OpenCode PASS-WITH-MINORS (the same how-to title). Fixes (3d542a39): FEAT-009 0.7.1 — FEAT-198 named as FEAT-200's other prerequisite; the DS-05 row names FR-006 and FR-010; §12 names "How to Fetch the facts of one ISIN" from `docs/planning/user-docs-plan.md`. Check each fix, that nothing else changed (`git diff 71b416a9 <commit>`), and re-run the checks. Never run rm.
