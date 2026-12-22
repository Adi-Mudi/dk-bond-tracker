# Requirements audit · security checklist batch 2 (step 4.2 batch 32) — groups 5–7, 24 checks

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted in the repository; no git command that moves HEAD. Clone with `git clone --shared --quiet . /tmp/audit_agy` (OpenCode: `/tmp/audit_oc`) and check out the commit. **Never run rm** (also not on your own clone): Claude deletes `/tmp/audit_*` before each dispatch. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Checklist: `tools/checklists/requirements/06_security.json`, groups 5 (pass 1 lock), 6 (authentication) and 7 (sessions). The pass 1 lock `docs/planning/locks/security-requirements-pass1-v0.1.0.json` (§1–§3 and §7) is commit 18ef75bb; after it, `docs/planning/security-requirements.md` gains §9 (authentication and sessions, quoted from `design/security/security-design.json` › identity_access_2026_12), and CR-SEC-02 corrects the app-lock timeout values in the design's session policy. Record: `docs/reviews/requirements/security-batch02.json` (7 n/a: no passwords, accounts, JWT or web app).

## 1. What to audit
- For each of the 24 rows: is the verdict right and the evidence real? Every n/a needs a true reason.
- §9: is each quote in its named source and does it answer the checkpoint? Check against the back-end auth design (`design/backend/auth-security/`) too.
- CR-SEC-02: are the new timeout values true (PRD ST-P3, `design/db/schema.sql` ck_app_settings_lock_timeout, `contracts/schemas/prefs.json`)? Wording only? Lock record updated?
- Pass 1 lock: two ranges, SHA-256 (`check_locks.py`), lock commit before the §9 commit (`git log`)?
- Is 6.13 (crypto-bound biometric) fairly a partial with an open question?
- Run: `check_versions.py --base origin/feat` (fetch the real `origin feat` first), `check_locks.py`, `gen_security_requirements.py --check`, `gen_traceability.py --check`, `gen_glossary.py --check`, the structure check.

## 2. Reply format — at most 6000 characters
1. Audited commit. 2. Disagreed rows: `id | your verdict | why`. 3. Findings: `# | REAL/MINOR | what | evidence | suggested fix (file)`. 4. Counts: agreed / disagreed of 24. Last line exactly: `TAG: RQ-SEC-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-SEC-B2-OC <…>` (OpenCode). Send to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1: AGY PASS-WITH-MINORS (the D32-F-02 reference), OpenCode PASS. The only change is the D32-F-02 fix text in the record. Check it, that nothing else changed (`git diff 836bd382 <commit>`), and re-run the checks. Never run rm.
