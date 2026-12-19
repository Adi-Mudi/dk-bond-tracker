# Requirements audit · non-functional checklist batch 5 (step 4.2 batch 23) — groups 18–20, 18 checks (the last)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/03_non-functional.json`, groups 18 (NFR lock), 19 (common errors — pass = the error is not present) and 20 (exit). `docs/planning/non-functional-requirements.md` 0.2.0 adds §16 "Approval and baseline"; the whole document (§1–§16) is locked by `docs/planning/locks/non-functional-requirements-v0.2.0.json` (PROVISIONAL, under the Developer's delegation). Record: `docs/reviews/requirements/non-functional-batch05.json`.

## 1. What to audit
- For each of the 18 rows: is the verdict right and the evidence real? For group 19, check the whole document for each error (adjectives, averages, missing conditions, lab-only, missing categories, blank numbers, 100 % targets, copied vendor numbers, no reference device, detail before the outline lock).
- The whole-document lock: right path, range, SHA-256 (`check_locks.py`), open items complete against §11, §14, §15 and the NFR design handoffs, approver and rules? Is §16 true?
- Is anything out of date against other locked designs or rulings?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_nfr_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, `check_user_docs.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 18. Last line exactly: `TAG: RQ-NFR-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-NFR-B5-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 findings are fixed (record › `round_1` › dispositions): the whole-document lock's open_items now list every open handoff of the NFR design (HO-NFR-01…09) and every open item of the NFR lock record, with owner and due; row 19.6 and the audit line corrected. OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Check the open items are complete, and re-run the checks. Never run rm.
