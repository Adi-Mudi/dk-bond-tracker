# Overview checklists (step 5.1) — one batch, 112 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklists: `tools/checklists/overview/01_overall-flow.json` (only its "Adding a Library or Framework" subtab has checkpoints — 75, row ids LIB-…) and `tools/checklists/overview/02_app-architecture.json` (37, row ids AA-…). Bigger batches from 2026-12-19: both in one batch. The record `docs/reviews/overview/batch01-overview.json` (82 pass, 30 partial) points to existing designs and rules (security adoption rule CR-SEC-03, runtime design S10, ADRs, AGENTS.md, DC rows); nothing else changes.

## 1. What to audit
- For each of the 112 rows: is the verdict right and the evidence real? Are the partials honest? Is anything passed that should be partial (for example the scored evaluation, the spike, the 180-day review, the APK size budget, the worker process)?
- Are the "not applicable as written" answers (Android only, no package proxy, one process) fair?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 112. Last line exactly: `TAG: OV-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: OV-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
