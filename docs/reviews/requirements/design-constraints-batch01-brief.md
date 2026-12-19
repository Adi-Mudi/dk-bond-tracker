# Requirements audit · design-constraints checklist batch 1 (step 4.2 batch 28) — groups 1–4, 28 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/05_design-constraints.json`, groups 1–4 (1.1–4.18). New: `docs/planning/design-constraints.md` (registry DC-001…021 with source, impact, owner, verification, review date, status; the source checklist for the external forces; source copies) and its checker `docs/reviews/requirements/check_design_constraints.py`; `docs/planning/assumptions.md` now points its old constraints table to the registry. Record: `docs/reviews/requirements/design-constraints-batch01.json`.

## 1. What to audit
- For each of the 28 rows: is the verdict right and the evidence real? n/a needs a true reason.
- Is every row a real constraint (no free choice, a named source) and not a decision or an assumption? Is any constraint missing — check the architecture inputs.constraints and constraints, the NFR, security, deployment and integration designs, the ADRs, AGENTS.md and the Developer's rulings (FE-S-06, DBC-11, ST-D1, OD-3, front-end lock)?
- Are the sources, impacts, verifications, review dates and statuses true (for example DC-002 open, DC-007 open, DC-010 open)?
- Is the source checklist (§4) right for each category, and are the "none" reasons true?
- Try the checker on a broken scratch copy in your clone. Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_design_constraints.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 28. Last line exactly: `TAG: RQ-DC-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DC-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
