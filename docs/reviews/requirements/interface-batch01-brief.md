# Requirements audit · interface checklist batch 1 (step 4.2 batch 24) — groups 1–6, 27 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/04_interface.json`, groups 1–6 (1.1–6.4). New: `docs/planning/interface-requirements.md` (inventory of every boundary the app crosses, IR-001…011, with a context diagram and an N² matrix) and its checker `docs/reviews/requirements/check_interface_requirements.py`. Sources: the architecture context (actors, externals, data flows, classes), the integration catalog (IF-EXT seams), the contract, the security design, the locked boards. Record: `docs/reviews/requirements/interface-batch01.json`.

## 1. What to audit
- For each of the 27 rows: is the verdict right and the evidence real?
- Is the inventory complete — is any boundary missing (a hidden interface), or any row not a real boundary? Check against the architecture context and containers, the integration catalog and design, the contract, the security design (permissions, Keystore), the observability design, and the PRD (for example Gmail alerts, feedback, update check, OAuth callback, notifications — OD-AR-1).
- Are direction, criticality (with the journey that stops), data class (with fields), status and design home true for each row? Is the N² matrix consistent with the rows?
- Does the document follow the owner rulings (nothing is ever exported or shared — FE-S-06; Drive held by SEC-P7; no pop-ups in version 1 — OD-AR-1)?
- Try the checker on a broken scratch copy inside your clone. Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_interface_requirements.py`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 27. Last line exactly: `TAG: RQ-IF-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-IF-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 findings are fixed (record › `round_1` › dispositions): the N² matrix has assistive technology and the checker requires every IR id in it; IR-010 (class, direction, health), IR-006 (classes and fields), IR-005 (both mailboxes). OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Re-check every row's direction and class against §3 and §5 and the sources, and re-run the checks. Never run rm.
