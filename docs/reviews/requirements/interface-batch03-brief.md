# Requirements audit · interface checklist batch 3 (step 4.2 batch 26) — groups 11–16, 29 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/04_interface.json`, groups 11–16 (11.1–16.6). `docs/planning/interface-requirements.md` gains §13 (imports and exports, channels, device and platform, scope and change, screens, verification and monitoring). `gen_traceability.py` 1.3.0 adds a row per interface requirement IR-001…011 to `docs/planning/traceability-matrix.csv` (614 rows); the handoff record counts follow. Record: `docs/reviews/requirements/interface-batch03.json` (11 n/a, each with its reason).

## 1. What to audit
- For each of the 29 rows: is the verdict right and the evidence real? Every n/a needs a true reason (no import or export by ruling FE-S-06; no SMS; no push by OD-AR-1; no foreground service; no password; no web; no public API).
- §13: true against the sources (security design permissions, ADR-BE-0008, integration detail S8-L2-3.16, S8-L6-14.1–14.3, third-party contract change watch and exit plans, NFR design interop and usability, the feature-component map)?
- The new IR rows in the traceability matrix: one per IR, faithful to §4 and §10; evidence columns kept for the old rows (`gen_traceability.py --check`)?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `check_interface_requirements.py`, `gen_interface_sections.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, `gen_handoff_files.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 29. Last line exactly: `TAG: RQ-IF-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-IF-B3-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
