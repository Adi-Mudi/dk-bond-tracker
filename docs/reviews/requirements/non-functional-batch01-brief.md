# Requirements audit · non-functional checklist batch 1 (step 4.2 batch 19) — groups 1–6, 25 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/03_non-functional.json`, groups 1–6 (1.1–6.3). The NFR design (`design/nfr/nfr-design.json`, register v1.0.6) was audited and locked in stage 3.5. This batch adds the requirements-level document the checklist asks for, `docs/planning/non-functional-requirements.md`, GENERATED from that register by `docs/reviews/requirements/gen_nfr_requirements.py` (one source). It also fixes one inconsistency found in the locked design with CR-NFR-01 (wording only). Record: `docs/reviews/requirements/non-functional-batch01.json`.

## 1. What to audit
- For each of the 25 rows: is the verdict right and the evidence real? A pass needs the thing to exist now; partial = written but incomplete or not yet usable; give your verdict where you disagree.
- Is the generated document faithful to the register (every record, every not-a-concern decision, owners, open items), and is its own text true (usage estimates, platforms, the Android-level open point, the coverage note)? Run the generator with `--check` in your clone.
- CR-NFR-01: are `legal_obligations` and `store_policy` now true against ADR-0007 (`design/architecture/adr/0007-hosting-on-the-owners-phone.md`) and `design/deployment/deployment-design.json`? Did any target, threshold or ID change? Is the NFR lock record (1.0.3, checksums, changes entry) right?
- Run: `tools/versioning/check_versions.py --base origin/feat` (fetch the real `origin feat` into the clone first), `check_locks.py`, `gen_nfr_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, `check_user_docs.py`, and the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 25. Last line exactly: `TAG: RQ-NFR-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-NFR-B1-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 findings are fixed (record › `round_1` › dispositions): open versus signed sign-off items (NFR-P4 signed 2026-12-05), the new §8 "Current status of the register" from `current_alignment_2026_12`, the §1 out-of-scope note, row 4.2 and the section numbers in the rows. OpenCode: if your round 1 reply is not sent yet, audit this commit instead and include round 1 items. Check the document against the register once more (`--check` in your clone) and re-run the checks. Never run rm.

## Round 3
AGY's round 2 findings are fixed (record › `round_2` › dispositions): A8 is rendered from its own fields, the header names §9 for owners, row 6.1 cites the Test Plan §8.1. Check that every alignment note A1–A8 prints its text (no "—"), compare the whole document with the register once more, and re-run the checks. Never run rm.
