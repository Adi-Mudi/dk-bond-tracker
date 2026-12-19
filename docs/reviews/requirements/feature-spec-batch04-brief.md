# Requirements audit · feature-spec checklist batch 4 (step 4.2 batch 41) — Functional subtab groups 11–18, 52 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/08_feature-spec.json`, subtab 2 Functional, groups 11 (coverage and process), 12 (linking), 13 (traceability), 14 (quality and automation), 15 (format and content), 16 (process), 17 (common functional errors) and 18 (exit). Once per project: rules in the template and lint, shown in the pilot. This commit adds README §10 (test cases), lint 1.3.0 (each case names one existing criterion; every AC and non-"none" XC has a case; every AC has a negative case; kind, level and tags vocabulary; coverage, results and charter parts), `gen_traceability.py` 1.5.0 (a feature row names its spec's cases), and the pilot `docs/specs/FEAT-009.md` 0.5.0: §8 with 35 cases (37 after round 1), coverage and results tables; new AC-8 (engine restarted, the 401 resend); XC-8 outcome (3) the app side of a 400; AC-1 uses the fixture ISIN INE002Z08143. Record: `docs/reviews/requirements/feature-spec-batch04.json` (51 pass, 1 partial). Locked front-end design and contract are read-only.

## 1. What to audit
- For each of the 52 rows: is the verdict right and the evidence real? Is the 1 partial (18.2: §4 belongs to the Impact & Launch subtab) honest?
- FEAT-009 §8: does each case verify exactly the criterion it names, with one scenario, numbered atomic steps and an exact expected result? Is every AC covered positive / negative / boundary (or "not applicable" with reason)? Are the security criteria covered by negative cases? Is the fixture real (`design/integration/fixtures/nsdl/nsdl_web_api_ine002z08143.json`)? Are levels and tags sensible?
- FEAT-009 AC-8 and XC-8 (3): true to the contract client actions (`contracts/shared-conventions.json` ErrorCode x-catalog) and consistent with §3 row 12, §5 and §7?
- The traceability matrix: does the FEAT-009 row name TC-1 … TC-35 (TC-37 after round 1), and do other features still read "— (written with the feature spec)"?
- The lint: does it enforce README §10 as claimed?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_feature_spec.py --check`, `check_feature_specs.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 52. Last line exactly: `TAG: RQ-FS-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-FS-B4-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: XC-7 outcome (1), the read-only field, had no case; TC-30 missed the first-fact focus; TC-32 had Retry without the Offline state. MINOR: XC-1, XC-2, XC-4 had no negative case; the lint checked negatives only on ACs), OpenCode PASS. Fixes (1bbe6733): FEAT-009 0.5.1 — TC-36 (widget: the Coupon field stays read-only), TC-37 (static: a planted import-boundary violation is caught), TC-23 and TC-25 are negative cases, the coverage table lists each security criterion's negative case, TC-30 step 3 checks focus on the first fact, TC-32 starts from Offline; lint 1.3.1 fails a security criterion without a negative case; the matrix names TC-1 … TC-37. Check each fix, that nothing else changed (`git diff 2db35975 <commit>`), and re-run the checks. Never run rm.
