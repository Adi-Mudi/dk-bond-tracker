# Design overview checklist (step 3.2) — one batch, 30 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/design/01_overview.json` (one subtab, groups 1–6). From 2026-12-19 the Developer asked for bigger batches: this whole checklist is one batch. The record `docs/reviews/design-overview/batch01-overview.json` (21 pass, 9 partial) points to the existing locks and records; nothing else changes.

## 1. What to audit
- For each of the 30 rows: is the verdict right and the evidence real (the lock records under `design/*/`, `contracts/locks/`, `observability/`, `docs/planning/locks/`, `design/db/locks/`)? Are the partials honest and their reasons true?
- Is anything passed that should be partial (for example 4.7 diagrams, 5.3 open numbers)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 30. Last line exactly: `TAG: DO-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DO-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: 3.2 passed while the stage 6 component contract is blocked; REAL: 5.2 "avoided" while cross-design handoffs are open; minors on 5.3, 4.7, 3.9, 4.6, 6.3, 1.1), OpenCode PASS. Fixes: 3.2 and 5.2 partial with the open items named; the notes and evidence corrected (19 pass, 11 partial). Check each fix and that nothing else changed (`git diff eb8b0a67 <commit> -- docs/reviews/design-overview/`). Never run rm.
