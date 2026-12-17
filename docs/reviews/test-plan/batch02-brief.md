# Checklist audit · Test Plan batch 2 — lock, tools, coverage (groups 7 to 9, 17 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.1. Pass 1 of `docs/planning/test-plan.md` (chapters 1–6) was locked on 2026-12-18 (`docs/planning/locks/test-plan-pass1-v0.1.0.json`, commit edc8b139, released as 2.0.48). This commit adds pass 2, chapters 7–15, and `docs/adr/0003-test-tools.md`. The 100 remaining checkpoints are audited in four batches; this is batch 2. Batches 3–5 are already self-audited in `docs/reviews/test-plan/batch03…05-*.json`; do not audit them now. `tools/versioning/check_locks.py` was changed in this commit so a chapter also ends at a top-level `# ` heading (pass 2 starts with `# Pass 2 — details`); its self-test covers this. Checklist: `tools/checklists/requirements/07_test-plan.json` (md5 `fc440fa5d5069b878f261ae53b82d56d`). Approvals are PROVISIONAL.

## 1. What to audit
Checkpoints 7.1 to 9.8. The author's verdicts and evidence are in `docs/reviews/test-plan/batch02-lock-tools-coverage.json`.
Look hardest at:
- **Lock (7.x):** chapters 1–6 must be unchanged since the lock. Run `python3 -B tools/versioning/check_locks.py` (expect 0 problems) and compare `git diff edc8b139 <commit> -- docs/planning/test-plan.md`: is any change above `# Pass 2` other than the header table? Is the checker change correct, and could it hide a real change?
- **Fit with the locked designs:** do the tools (ADR-0003), test shares (§7.2), Pact decision (§8.4) and numbers match `design/backend/api/api-detail.json` S4-L5-7.3 / 7.10 / 7.11 / 7.12, the nfr design and the security design?
- **Examples:** are the three examples in §8.3 true to DBC-05, PF-E3 and DBC-29?
- **Targets:** are the coverage targets (§8.1), the mutmut threshold (§8.5) and the generated-request counts (§8.6) concrete and testable? Is anything invented that contradicts a design?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a tester or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 17). 5. Last line exactly: `TAG: TP-CHECKLIST-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: TP-CHECKLIST-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch02-lock-tools-coverage.json` › `round_1` (OpenCode passed round 1; AGY found HO-CT-16). Check: §8.4 and ADR-0003 (mock server open in HO-CT-16, tool lists), §7.4 (one planted fault per tool), §9.2 (scans as in the security design), row 9.5 now partial, and that chapters 1–6 are still unchanged (check_locks 0 problems).
