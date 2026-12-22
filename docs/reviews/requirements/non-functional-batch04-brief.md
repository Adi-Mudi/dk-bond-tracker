# Requirements audit · non-functional checklist batch 4 (step 4.2 batch 22) — groups 14–17, 18 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/03_non-functional.json`, groups 14–17 (14.1–17.4). `docs/planning/non-functional-requirements.md` gains §15 "How the requirements are written, verified and kept", quoted from the register rules (NFR.1–NFR.14) and the locked NFR design, plus two lines the generator counts (rationales; traceability rows). Record: `docs/reviews/requirements/non-functional-batch04.json`.

## 1. What to audit
- For each of the 18 rows: is the verdict right and the evidence real? n/a needs a true reason (16.6, 17.4 rest on the no-telemetry and no-Play decisions).
- §15: is each quoted line in its named source, does it answer the checkpoint, and are the two counted lines true (34 rationales; 34 nfr rows in the traceability matrix)? Is the 14.6 note (three records name part of the solution) accurate against the register?
- Is anything out of date against other locked designs or rulings?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_nfr_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, `check_user_docs.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 18. Last line exactly: `TAG: RQ-NFR-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-NFR-B4-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 findings are fixed (record › `round_1` › dispositions): §15 14.6 now lists every record whose statement names the solution and quotes HO-NFR-09, which CR-NFR-04 extends (NFR design 0.8.4, lock record 1.0.6, handoff wording only); §15 16.2 reworded. OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Check the 14.6 list against all 34 statements, that CR-NFR-04 touched only the handoff text, and re-run the checks. Never run rm.

## Round 3
AGY's round 2 minor is fixed (record › not_changed: only the HO-NFR-09 handoff wording and the version changed in the NFR design). OpenCode: audit this commit and include the round 2 items (the six-record 14.6 list, HO-NFR-09 via CR-NFR-04, the 16.2 wording). Re-run the checks. Never run rm.
