# Front-end design checklist · batch 13 — Front End Lock (S13), 26 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/design/03_front-end.json`, the last subtab "Front End Lock" (groups 1–6). Batches 1–12 are closed (`docs/reviews/fe-design/batch01…batch12`). The front-end design (`design/frontend/stitch/confirmed/`, `design/frontend/`) is locked and read-only. This commit adds the lock record `docs/planning/locks/front-end-design-v1.0.0.json` (101 files with SHA-256, baseline items, tag rule, waivers, open risks, change control, signers PROVISIONAL) and the record `docs/reviews/fe-design/batch13-lock.json` (21 pass, 5 partial).

## 1. What to audit
- For each of the 26 rows: is the verdict right and the evidence real? Are the 5 partials (1.5, 1.6, 2.3, 3.5, 6.2) honest?
- The lock record: does it list every file under `design/frontend/stitch/confirmed/` and `design/frontend/` (git-tracked), with the right hashes (`check_locks.py`)? Are the baseline items, waivers (owner, reason, expiry), open risks, change control and signers complete and true (`docs/planning/front-end-gaps-report.html`, `design/frontend/stitch/confirmed/STITCH_LOCK_REGISTRY.json`)?
- 1.4: does the front-end design agree with the contract, security, non-functional, observability and architecture designs as claimed?
- 3.3: is the token list really measured from the boards (`docs/reviews/fe-design/measure_styles.py`, `check_tokens.py`)?
- Nothing under `design/frontend/stitch/confirmed/` or `design/frontend/` changed (`git diff origin/feat -- design/frontend/stitch/confirmed design/frontend` empty).
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `docs/reviews/fe-design/check_tokens.py`, `check_components.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 26. Last line exactly: `TAG: FE-B13 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: FE-B13-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY FAIL (REAL: the waivers left out FE-S-08, FE-S-09, FE-D-06, on-hold FE-S-07 and FE-B-01, and builder notes FE-B-03 … FE-B-11; REAL: 3.3 token parity passed while the tokens are an unapproved proposal with two values drawn nowhere; MINOR: one auditor for copy and token changes), OpenCode PASS. Fixes (4036a076): lock record 1.0.0-dev.2 — waivers for all those items with owner, reason and expiry, a token-proposal waiver, both auditors for every change class; record — 3.3 partial, notes of 1.5, 3.4, 4.2, 6.2 updated (20 pass, 6 partial). OpenCode: please re-check 3.3 and 3.4 against the new waivers. Check each fix, that nothing else changed (`git diff a09c814d <commit>`), and re-run the checks. Never run rm.
