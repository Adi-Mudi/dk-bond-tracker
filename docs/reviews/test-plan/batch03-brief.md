# Checklist audit · Test Plan batch 3 — test types (group 10, 21 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.1. Pass 1 of `docs/planning/test-plan.md` (chapters 1–6) was locked on 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.1.0.json`, commit edc8b139, released as 2.0.48). This commit adds pass 2, chapters 7–15, and `docs/adr/0003-test-tools.md`. The 100 remaining checkpoints are audited in four batches; batch 2 (groups 7–9) is closed by both auditors. This is batch 3. Batches 4–5 are self-audited in `batch04…05-*.json`; do not audit them now. `tools/versioning/check_locks.py` was changed in this commit so a chapter also ends at a top-level `# ` heading (pass 2 starts with `# Pass 2 — details`); its self-test covers this. Checklist: `tools/checklists/requirements/07_test-plan.json` (md5 `fc440fa5d5069b878f261ae53b82d56d`). Approvals are PROVISIONAL.

## 1. What to audit
Checkpoints 10.1 to 10.21 = `docs/planning/test-plan.md` chapter 9 (rows 9.1 to 9.21). The author's verdicts and evidence are in `docs/reviews/test-plan/batch03-test-types.json` (17 pass, 1 partial, 3 n/a).
Look hardest at:
- **Numbers:** do the pass values match the locked designs (nfr NFR-PERF/REL/CAP/UX/OBS/CMP records, back-end latency budget, api-detail S4-L5-7.11 load run, runtime-detail 150 MB, security design sast_and_sca, observability alerts)? Is any number invented?
- **Deviations:** stress test not done, usability with one owner instead of ≥ 5 users, no usability score, n/a for web vitals and AI, no failover. Is each reason true, and is any n/a really needed in version 1?
- **Missing test types:** for example the app lock, hidden amounts, email alerts, the Google connection, notifications coming soon. Is anything of version 1 without a test type?
- **Honesty:** are open items (backup SEC-P7, budgets HO-NFR-05, reference phone HO-NFR-04, minimum Android HO-NFR-01) shown as open and not as done?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a tester or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 21). 5. Last line exactly: `TAG: TP-CHECKLIST-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: TP-CHECKLIST-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch03-test-types.json` › `round_1`. Check the changed rows of chapter 9: 9.1, 9.2, 9.10, 9.11, 9.14, 9.15, 9.16, 9.20 against the security design (dast, SEC-02, SEC-14, SEC-15, erasure, external_check), NFR-CAP-001 to 003, the latency budget and OD-OBS-1; and that chapters 1–6 are unchanged (check_locks 0 problems).
