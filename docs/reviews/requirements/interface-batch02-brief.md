# Requirements audit · interface checklist batch 2 (step 4.2 batch 25) — groups 7–10, 29 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/04_interface.json`, groups 7–10 (7.1–10.11). `docs/planning/interface-requirements.md` §1–§7 is locked by `docs/planning/locks/interface-requirements-pass1-v0.1.0.json` (commit bd407b90); after that commit the document gains §9 (counterpart facts, GENERATED), §10 (interface statements), §11 (data that crosses, GENERATED) and §12 (data rules per interface). Generator: `docs/reviews/requirements/gen_interface_sections.py`. Record: `docs/reviews/requirements/interface-batch02.json`.

## 1. What to audit
- For each of the 29 rows: is the verdict right and the evidence real?
- §10: is each sentence true and testable against its sources (contract, third-party contract, integration and backend designs, NFR limits register, security design)? Is each proof real or honestly marked as missing?
- §9 and §11: faithful to their sources (`--check` in your clone)? §12: are the limits, delivery guarantees and minimum-data rules true?
- Pass 1 lock: right range and SHA-256 (`check_locks.py`), lock commit before the detail commit (`git log`)?
- Does the document follow the rulings (FE-S-06 no export or share, SEC-P7 Drive held, OD-AR-1 no pop-ups, ADR-OBS-0001 no W3C traceparent)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_interface_requirements.py`, `gen_interface_sections.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 29. Last line exactly: `TAG: RQ-IF-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-IF-B2-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Both auditors passed round 1 with one minor each (record › `round_1` › dispositions): §10 IR-003 and §12 say public lookup values (ISIN or public issuer / company name; none for bulk and RSS feeds), row 10.8 follows; §10 IR-002 proof says Spectral and oasdiff run in CI and Schemathesis is planned, row 9.4 follows. Check these, that nothing else changed (`git diff 285668ce <commit>`), and re-run the checks. Never run rm.
