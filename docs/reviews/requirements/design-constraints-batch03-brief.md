# Requirements audit · design-constraints checklist batch 3 (step 4.2 batch 30) — groups 9–13, 25 checks (the last)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/05_design-constraints.json`, groups 9 (flow), 10 (lifecycle), 11 (constraint lock), 12 (common errors — pass = the error is not present) and 13 (exit). `docs/planning/design-constraints.md` gains §7b flow and lifecycle and §8 approval, and its sections are put in order (the difference section is now §9); the registry is locked by `docs/planning/locks/design-constraints-v0.1.0.json`; `gen_traceability.py` 1.4.0 adds a row per DC (641 rows); the pull-request template gains "no design constraint broken". Record: `docs/reviews/requirements/design-constraints-batch03.json`.

## 1. What to audit
- For each of the 25 rows: is the verdict right and the evidence real? For group 12, check the whole registry for each error.
- §7b: true against the CI workflows and tools named (what runs today versus with the app build)? §8 and the lock: range, SHA-256 (`check_locks.py`), open items complete against the registry and §7?
- The DC rows in the traceability matrix: one per DC, faithful to §3; old rows keep their evidence (`gen_traceability.py --check`)?
- The section reorder changed no content (compare the text of each section with the previous commit).
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_design_constraints.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, `gen_handoff_files.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 25. Last line exactly: `TAG: RQ-DC-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DC-B3-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 finding is fixed (record › `round_1` › dispositions): §7b and row 9.4 now say the registry check runs locally before every merge and is not yet a workflow step (a workflow change needs the Developer's approval); the lock checksum is re-taken. OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Check that no other CI claim in §7b is untrue, and re-run the checks. Never run rm.
