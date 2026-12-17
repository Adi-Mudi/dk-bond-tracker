# Checklist audit · Test Plan batch 4 — runs, data, environments, entry, faults (groups 11 to 15, 31 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.1. Pass 1 of `docs/planning/test-plan.md` (chapters 1–6) was locked on 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.1.0.json`, commit edc8b139, released as 2.0.48). This commit adds pass 2, chapters 7–15, and `docs/adr/0003-test-tools.md`. The 100 remaining checkpoints are audited in four batches; batches 2 and 3 (groups 7–10) are closed by both auditors. This is batch 4. Batch 5 is self-audited in `batch05-*.json`; do not audit it now. `tools/versioning/check_locks.py` was changed in this commit so a chapter also ends at a top-level `# ` heading (pass 2 starts with `# Pass 2 — details`); its self-test covers this. Checklist: `tools/checklists/requirements/07_test-plan.json` (md5 `fc440fa5d5069b878f261ae53b82d56d`). Approvals are PROVISIONAL.

## 1. What to audit
Checkpoints 11.1 to 15.6 = `docs/planning/test-plan.md` chapters 10 (what runs when), 11 (test data, environments) and 12 (entry, roles, faults). The author's verdicts and evidence are in `docs/reviews/test-plan/batch04-runs-data-environments-faults.json` (29 pass, 1 partial, 1 n/a).
Look hardest at:
- **Fit with the locked designs:** time limits (NFR-MNT-004), environments and the staging app (`design/deployment/deployment-design.json`: environments, data — a masked copy on staging only with written approval — release channel, Actions secrets), fixtures (`design/integration/fixtures/`, `design/db/seed-data-plan.md`, `design/db/physical/P8_measured_baseline.md`), the coming-soon switches (DBC-12, ST-D2).
- **Deviations:** no Google Play tracks (11.7 n/a), no synthetic production checks (11.8), no queue for environments (13.2), no scaling (13.7). Is each reason true?
- **Open items shown as open:** the reference phone (HO-NFR-04, row 13.3 partial), the Google test account.
- **Faults:** are the severity definitions, deadlines and the stop rule concrete, and consistent with the release gate in chapter 14?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a tester or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 31). 5. Last line exactly: `TAG: TP-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: TP-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch04-runs-data-environments-faults.json` › `round_1`. Check §10 (switches), §11.1 (data rule kept as locked in §2.3; data sets) and §11.1 (negative amounts cite the contract) and §11.2 (CI today vs later, staging parity, Google keys and the open test account, fake engine), rows 13.4–13.6 now partial, and that chapters 1–6 are unchanged (check_locks 0 problems).
