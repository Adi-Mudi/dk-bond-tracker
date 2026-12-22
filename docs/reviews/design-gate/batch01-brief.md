# Design Gate (step 6.1) — one batch, 70 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist `tools/checklists/design/12_design-gate.json`. Record `docs/reviews/design-gate/batch01-gate.json` (54 pass, 16 partial) with a proposed Conditional Go and six conditions with owners and deadlines. Every claim points to an existing lock record, audit record or design file.

## 1. What to audit
- For each of the 70 rows: is the verdict right and the evidence real? Is anything passed that should be partial (be strict: a claimed lock, check or rule must exist where named)?
- Are the conditions complete (compare with the open items of the earlier records: design overview, front-end lock, handoff, overview, folder lock, agents batches)? Is "Conditional Go" a fair proposal?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 70. Last line exactly: `TAG: DG-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DG-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
