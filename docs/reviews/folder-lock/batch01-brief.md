# Folder lock (step 5.2) — one batch, 18 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
The folder lock is the "Folders — Folder Lock" tab of `tools/structure/structure.json` (18 checkpoints); the other 367 structure checkpoints are folder rules tested by `tools/structure/check_structure.py`. Record: `docs/reviews/folder-lock/batch01-lock.json` (13 pass, 5 partial).

## 1. What to audit
- For each of the 18 rows: is the verdict right and the evidence real (ADR-0001, CODEOWNERS, `.github/workflows/structure-check.yml`, `ci.yml`, `apps/backend/.importlinter.ini`, `docs/README.md`, `docs/restructure/`)? Are the partials honest?
- Run the structure check on your clean clone for all stages (`python3 tools/structure/check_structure.py --root <clone> --exclude legacy`): do you get 0 errors (the two local untracked items are absent in a clone)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 18. Last line exactly: `TAG: FL-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FL-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
