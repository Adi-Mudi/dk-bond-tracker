# Checklist audit · Test Plan batch 1 — outline (groups 1 to 6, 27 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.1. The app: Flutter Android app with an embedded Python engine, one owner, one phone, no server, no export. `docs/planning/test-plan.md` is new. It is written in two passes: pass 1 (this batch: scope, objectives, risks, test levels) is audited and locked before pass 2 (coverage, test types, data, environments, defects, release gate) is written. The plan in `legacy/` belongs to the retired app. 25 answers of the Developer on the front-end gaps report are still open. Checklist: `tools/checklists/requirements/07_test-plan.json` (md5 `fc440fa5d5069b878f261ae53b82d56d`). Approvals are PROVISIONAL.

## 1. What to audit
Checkpoints 1.1 to 6.4. Author's verdicts and evidence: `docs/reviews/test-plan/batch01-outline.json`.
Look hardest at: is anything in scope of version 1 missing, or out of scope without a good reason (compare with the PRD phases, the contract, OD-3 and OD-AR-1)?; are the risk scores consistent with design/architecture/risk-register.json and design/security/risks.json, and is a serious risk missing?; do the six levels fit the levels L1 to L4 of design/nfr (5_verification_matrix), design/backend/api/api-detail.json (test levels) and design/backend/output-gate/verification-trace.csv?; are the numbers right (308 requirements, 334 criteria, 34 quality records, 50 operations, 15 minutes)?; does the outline contradict any locked design?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a tester or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 27). 5. Last line exactly: `TAG: TP-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: TP-CHECKLIST-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `batch01-outline.json` › `round_1`. Check the changed parts of `docs/planning/test-plan.md`: §1 (291 of 308), §2.1 and §2.2 (lists), §3.1 (levels), §4.2 to §4.4 (new risks, scores, depth of security areas), §5 and §5.2, and anything they could break. After both auditors pass, pass 1 is locked and pass 2 is written.
