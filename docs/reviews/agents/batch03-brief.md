# Agents lock (step 5.3) — batch C of 4: reviewing AI output, agents per phase (104 checks)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklists `tools/checklists/agents/06_reviewing-ai-output.json` (70) and `08_agents-per-phase.json` (34) — row ids 06-…, 08-…. Bigger batches from 2026-12-19: the 507 agents checks go in 4 batches. Record: `docs/reviews/agents/batch03-review-phases.json` (26 pass, 78 partial). It answers against what exists — `AGENTS.md`, `docs/ai/`, `.github/workflows/`, the security and database designs. Code-review rows are partial because no code exists yet and the AI code-review plan is not written; the document-phase rules (requirements, design, release) are in force; they are listed for the Developer. Nothing else changes.

## 1. What to audit
- For each of the 104 rows: is the verdict right and the evidence real? Is anything passed that should be partial (check AGENTS.md for each claimed rule)?
- Is the "for the Developer" list complete?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 104. Last line exactly: `TAG: AG-C <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: AG-C-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
