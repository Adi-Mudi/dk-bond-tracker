# Requirements audit · security checklist batch 1 (step 4.2 batch 31) — groups 1–4, 29 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/06_security.json`, groups 1–4 (1.1–4.11). The security design (`design/security/`) was audited and locked in stage 3.3. New: `docs/planning/security-requirements.md`, GENERATED from it by `docs/reviews/requirements/gen_security_requirements.py` — baseline line, entry inputs, level rule, ASVS 5.0 and MASVS 2.1 tailoring, bug bar, exception rule, SEC-01…20 with attributes and a Current reading column (the alignment notes A5–A14 that replace parts of the baseline text), compliance matrix, threat-model feed, areas. Record: `docs/reviews/requirements/security-batch01.json` (finding D31-F-01: the baseline SEC texts still carry solution wording and ASVS 4.x numbers — kept partial, a change request is planned for batch 2).

## 1. What to audit
- For each of the 29 rows: is the verdict right and the evidence real?
- Is the generated document faithful to its sources (`--check` in your clone; follow each section to its file)? Is the Current reading column right — does each listed alignment note really replace part of that SEC?
- Is anything in the document out of date against the locked designs or the Developer's rulings (FE-S-06 no export, SEC-P7 Drive held, ADR-0007 no Play, OD-AR-1)?
- Is D31-F-01 a fair description, and is any security requirement or area missing?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_security_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 29. Last line exactly: `TAG: RQ-SEC-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-SEC-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Fixed (record › `round_1` › dispositions): CR-SEC-01 on the security design (alignment note A16: SEC-01…20 restated as guarantees with ASVS 5.0 / MASVS 2.1 sources; BondMaster removed outside the baseline history; security lock record 1.0.1), the generated document now uses A16 and a Notes column built from every alignment-note field, three formatting fixes, and the traceability generator reads the SEC rows from A16. OpenCode: you were told to hold on dcfd66ce — audit this commit as round 1 + 2. Check that A16 keeps the meaning of every baseline requirement (compare each pair), that the glossary check passes, and re-run every check. Never run rm.
