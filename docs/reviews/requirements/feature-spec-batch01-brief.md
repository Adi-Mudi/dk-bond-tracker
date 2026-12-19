# Requirements audit · feature-spec checklist batch 1 (step 4.2 batch 38) — Overview subtab, 53 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 1 Overview (groups 1–9). Its work order says the checklist runs **once per project**; its output is the spec system, and the per-feature specs are written in the feature loop after the Design Gate (`docs/planning/requirements-plan.md`). This commit adds:
- `docs/specs/README.md` — template 1.0.0: rules, the 19-field header, the 13 sections, how the scaffold derives the header and §11.
- `docs/reviews/requirements/gen_feature_spec.py` — the scaffold; `--check` proves every one of the 235 registry features derives (map row, components, contract operations, schema tables, domain entities).
- `docs/reviews/requirements/check_feature_specs.py` — the lint.
- `docs/specs/FEAT-009.md` — the pilot spec (pass 1; outline approved PROVISIONAL).
Record: `docs/reviews/requirements/feature-spec-batch01.json` (47 pass, 6 partial). Locked front-end design is read-only.

## 1. What to audit
- For each of the 53 rows: is the verdict right and the evidence real? Are the 6 partials honest?
- Is the "once per project" reading of the checklist correct (the workOrder in the checklist JSON), and is it a fair way to tick the per-spec checks (template rule + lint + pilot)?
- The pilot: is every header and §11 value true against its source (feature inventory, feature-component map, component inventory, coverage, contract, schema, classification, entities, glossary)? Is §1 a fair problem, goal and non-goals (check the named FEAT codes, DBC-12, DBC-28)? Are the derived SEC / NFR / IR / DC IDs sensible for this feature, and are the rules in the scaffold sound?
- The lint: does it catch what it claims (try mentally: a wrong heading, a stale hash, a banned word, a drifted §11 line, pass 2 text before approval)? Does its banned-word list wrongly hit legitimate text?
- 6.7: x-feature-ids were not completed because `design/backend/tools/gen_plans.py` derives table ownership from them (completing them made gen_plans fail with ownership problems). Is the partial with the coverage as the trace a fair answer?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 53. Last line exactly: `TAG: RQ-FS-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: the lint scanned the derived §11 for banned words, so the FEAT-153 / FEAT-155 scaffolds failed; MINOR: no request shape in the §11 contract line; MINOR: 6.7 count 74 not 77), OpenCode PASS-WITH-MINORS (five abbreviated check titles). Fixes: the banned-word scan covers only authored text; `gen_feature_spec.py --check` now lints all 235 rendered scaffolds; the §11 contract line carries the request shape (parameters with place, body fields, * = required) read from the contract; FEAT-009 regenerated; 6.7 says 74; titles copied from the checklist; brief count 6. Check each fix, that nothing else changed (`git diff 55a065c2 <commit>`), and re-run the checks. Never run rm.
