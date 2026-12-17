# Checklist audit · Test Plan batch 5 — reports, release gate, estimates, approval, anti-patterns, completeness (groups 16 to 21, 31 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.1. Pass 1 of `docs/planning/test-plan.md` (chapters 1–6) was locked on 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.1.0.json`, commit edc8b139, released as 2.0.48). This commit adds pass 2, chapters 7–15, and `docs/adr/0003-test-tools.md`. The 100 remaining checkpoints are audited in four batches; batches 2 to 4 (groups 7–15) are closed by both auditors. This is batch 5, the last one. `tools/versioning/check_locks.py` was changed in this commit so a chapter also ends at a top-level `# ` heading (pass 2 starts with `# Pass 2 — details`); its self-test covers this. Checklist: `tools/checklists/requirements/07_test-plan.json` (md5 `fc440fa5d5069b878f261ae53b82d56d`). Approvals are PROVISIONAL.

## 1. What to audit
Checkpoints 16.1 to 21.2 = `docs/planning/test-plan.md` chapters 13 (results and reports), 14 (release gate), 15 (estimates, schedule, approval), the header table, and the whole plan for the anti-patterns of group 20. The author's verdicts and evidence are in `docs/reviews/test-plan/batch05-reports-gate-approval.json` (28 pass, 3 partial).
Look hardest at:
- **Release gate (17.x):** does chapter 14 match the locked deployment design (security gates with the time-limited waiver, rollback = roll-forward, rollback_proven condition), the old approved exit rules and the fault levels of chapter 12? Is any gate item not measurable?
- **Anti-patterns (20.x):** search the whole plan, chapters 1–15. Is any of them present, for example a test verified only against a fake, testing on a red build, or a coverage number with tests without assertions?
- **Approval (19.x, 21.x):** is it honest that the approval is PROVISIONAL and that baselining happens at step 4.3? Are all groups 1–20 ticked or N/A with a reason across the five batch records?
- **Estimates (18.x):** is the method written and checkable? Are costs complete?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a tester or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 31). 5. Last line exactly: `TAG: TP-CHECKLIST-B5 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: TP-CHECKLIST-B5-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch05-reports-gate-approval.json` › `round_1`. Check §14 (items 7, 9 including the first-release case, 11 against the deployment design: acceptance, no_way_back, restore_drill, rollback_proven; security patch_sla), §15.3 (costs; R-05), rows 17.2, 17.3, 18.3 now partial, and that chapters 1–6 are unchanged (check_locks 0 problems).
