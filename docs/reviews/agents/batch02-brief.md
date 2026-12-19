# Agents lock (step 5.3) — batch B of 4: permissions and sandbox, prompting and context (114 checks)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklists `tools/checklists/agents/04_permissions-sandbox.json` (52) and `05_prompting-context.json` (62) — row ids 04-…, 05-…. Bigger batches from 2026-12-19: the 507 agents checks go in 4 batches. Record: `docs/reviews/agents/batch02-permissions-prompting.json` (35 pass, 79 partial). It answers against what exists — `AGENTS.md`, `docs/ai/`, `.github/workflows/`, the security and database designs. Many rows are partial because agent permissions are per CLI on the developer's machine and the build task template does not exist yet; the audit briefs show the prompting rules in use; they are listed for the Developer. Nothing else changes.

## 1. What to audit
- For each of the 114 rows: is the verdict right and the evidence real? Is anything passed that should be partial (check AGENTS.md for each claimed rule)?
- Is the "for the Developer" list complete?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 114. Last line exactly: `TAG: AG-B <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: AG-B-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
