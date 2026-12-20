# Requirements handoff checklist (step 4.3) — one batch, 76 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/09_handoff-checklist.json` 1.0.0 (groups 1–10). Bigger batches from 2026-12-19: the whole checklist is one batch. The checklist runs per feature; once per project it is adopted (README §12 rule 13) and run on the pilot `docs/specs/FEAT-009.md` — the filled copy is its §13 (spec 0.9.0; §1–§12 unchanged; lock record `docs/planning/locks/FEAT-009-v0.9.0.json` with the same hash as v0.8.1). Record: `docs/reviews/requirements/handoff-batch01.json` (62 pass, 14 partial).

## 1. What to audit
- For each of the 76 rows: is the result right and the evidence real? Are the partials honest (OQ-13, OQ-12, FE-S-01, FE-D-01, HO-CT-16, the builder walkthrough, the issue at build time)?
- Does the §13 table of FEAT-009 match the record line for line? Is §1–§12 really unchanged since 0.8.1 (`git diff` and `check_locks.py`)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_feature_specs.py`, `gen_feature_spec.py --check`, `gen_traceability.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 76. Last line exactly: `TAG: HO-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: HO-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: 2.4 passed while the project gates the build, not the Approved status; minors: rules for 2.8, 8.6, 9.6 missing from README §12 rule 14, the readiness line contradicted 10.2, 8.3 and 8.4 notes, short evidence labels), OpenCode PASS. Fixes (71c5568f): 2.4 partial; README rule 14 extended; FEAT-009 0.9.1 readiness names every open handoff line (§13 only; lock v0.9.1 keeps the §1–§12 hash); notes and paths corrected (61 pass, 15 partial). Check each fix and that nothing else changed (`git diff 54e15378 <commit>`). Never run rm.
