# Requirements audit · interface checklist batch 4 (step 4.2 batch 27) — groups 17–20, 20 checks (the last)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/04_interface.json`, groups 17 (lifecycle), 18 (interface lock), 19 (common errors — pass = the error is not present) and 20 (exit). `docs/planning/interface-requirements.md` 0.2.0 adds §14 lifecycle and §15 approval and baseline; §10 and §12 are reworded so timeouts and retry caps stay in the designs (finding D27-F-01, error 19.2); the whole document is locked by `docs/planning/locks/interface-requirements-v0.2.0.json` (PROVISIONAL). Record: `docs/reviews/requirements/interface-batch04.json`.

## 1. What to audit
- For each of the 20 rows: is the verdict right and the evidence real? For group 19, check the whole document for each error (hidden interface, design in requirements, ambiguous formats, no denied-permission path, personal data without agreement, formula injection, permission at launch, unbudgeted paid API, detail before the outline lock).
- Did the 19.2 rewording keep every requirement true and testable, and is anything design-like left in §10 / §12?
- The whole-document lock: range, SHA-256 (`check_locks.py`), open items complete against the document, approver and rules? Is §15 true?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_interface_requirements.py`, `gen_interface_sections.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 20. Last line exactly: `TAG: RQ-IF-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-IF-B4-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 minors are fixed (record › `round_1` › dispositions): the lock's open_items list every open id the document cites, and the checker now enforces it; §10 IR-007 timing reworded; lock checksum re-taken. OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Re-run the checks. Never run rm.
