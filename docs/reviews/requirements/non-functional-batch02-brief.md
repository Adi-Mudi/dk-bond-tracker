# Requirements audit · non-functional checklist batch 2 (step 4.2 batch 20) — groups 7–10, 28 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/03_non-functional.json`, groups 7–10 (7.1–10.12). Batch 1 created `docs/planning/non-functional-requirements.md`, GENERATED from the locked NFR register by `docs/reviews/requirements/gen_nfr_requirements.py`. This batch adds (1) the §3 category registry and the pass 1 lock `docs/planning/locks/non-functional-pass1-v0.1.0.json` (commit 78bbc943), then (2) §14 "Targets by checklist topic", which quotes for each topic of groups 7 and 10 what the locked designs set, with its source path. Record: `docs/reviews/requirements/non-functional-batch02.json`.

## 1. What to audit
- For each of the 28 rows: is the verdict right and the evidence real? n/a needs a true reason.
- §14: is every quoted line really in its named source (follow the path), and does each topic answer its checkpoint condition? Is anything quoted out of date against other locked designs (for example the release channel, Drive held by SEC-P7)?
- Pass 1 lock: does the record name subtab, pass, version, the SHA-256 of §1–§7 (verify with `tools/versioning/check_locks.py`), approver and date? Is the lock commit before the §14 commit (`git log`)? Is deviation DV-NFR-1 true and honestly stated?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_nfr_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, `check_user_docs.py`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 28. Last line exactly: `TAG: RQ-NFR-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-NFR-B2-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 findings are fixed (record › `round_1` › dispositions): CR-NFR-02 in the NFR design (no "once on Play" left; watchlist expiry OFF note; lock record 1.0.4), §14 7.4 consent quotes, SEC-P7 notes in §14 7.1 and 7.4, the per-model note in §14 10.3, rows 7.4, 10.3, 10.8. OpenCode: if your round 1 reply is not sent, audit this commit and include round 1 items. Check CR-NFR-02 changed wording only (no target), and re-run the checks. Never run rm.

## Round 3
AGY's round 2 minor is fixed: the limits register job-deadline line in `design/nfr/nfr-design.json` says the watchlist expiry job is OFF in version 1 (CR-NFR-02, lock record 1.0.4-dev.2). Check that no unqualified watchlist-expiry mention is left, that §14 10.11 follows, and re-run the checks. Never run rm.
