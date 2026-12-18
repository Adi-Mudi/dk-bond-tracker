# Checklist audit · Requirements (step 4.2) — overview batch 1 (groups 1 to 4, 32 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.2 audits the requirements against 7 checklists (1,307 checkpoints) in batches. This is the first batch: `tools/checklists/requirements/01_overview.json` (md5 `1e703ec52a168421747d0c15635f2ef6`), groups 1–4. The app: Flutter Android app with an embedded Python engine, one owner who is also the only user, one phone, no server, no web app, no export. The front-end design is locked and must not change; requirements follow it. The Test Plan (step 4.1) is complete. Approvals are PROVISIONAL.

New in this commit: `docs/planning/problem.md`, `stakeholders.md`, `requirements-plan.md`, `assumptions.md`, `open-questions.md`, `docs/adr/0004-requirements-tool.md`. Changed: every requirement of the PRD (1.2.1 → 1.3.0) and of the core data rules (1.7.0 → 1.8.0) now carries priority, owner, source, rationale or rationale_status, verification_method and changed (rules in `attribute_rules` of both files; no statement changed); the PRD `area_index` now lists IDs (the old ranges missed 9 requirements); a database change report; back-end lock decision BE-GO-14 (the requirement screen stores the PRD checksum).

## 1. What to audit
Checkpoints 1.1 to 4.9. The author's verdicts and evidence are in `docs/reviews/requirements/overview-batch01.json` (22 pass, 10 partial).
Look hardest at:
- **Truth of the new pages:** is every fact in problem, stakeholders, plan, assumptions and open questions backed by the cited design (architecture inputs, back-end inputs, database inputs baseline §2 and §9, security regulation_check, nfr legal, deployment platform scope)? Is anything invented?
- **The attributes:** are priority (from the RTM phase and status), source, rationale (only where the board result is "drawn" in `docs/reviews/fe-design/requirement-screen-check.json`, or an owner ruling exists), verification method and changed date set correctly? Spot-check at least 15 requirements, including WL-C4, WL-X7, ST-X5, WL-C13, ST-X7, DBC-04, DBC-H1, AF-A12. Did any requirement text change?
- **Differences from the checklist:** ID format, Must cap, order of the work, web dropped. Is each reason true, and is any "pass" really a "partial"?
- **Side effects:** do all generators and lock checks still pass (`tools/versioning/check_locks.py`, `design/backend/tools/check_locks.py --check`, `design/db/tools/gen_coverage.py --check`)?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 32). 5. Last line exactly: `TAG: RQ-OVERVIEW-B1 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-OVERVIEW-B1-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `overview-batch01.json` › `round_1`. Check: §2, §4, §7 and §10 of `requirements-plan.md` (order, ID table, 308 test cases, priority of superseded rows, AI marking stated as not yet done); PRD and core data rules (WL-C4, WL-X7, ST-X5 superseded, WL-C4 → DBC-01; DBC-04, DBC-07 split; rationale of DBC-18 and DBC-32 to DBC-38; changed dates of DS-01 to DS-06; 0 status or phase differences from the RTM); the database change report; **CR-BE-C-01**: `design/backend/tools/gen_coverage.py` and `gen_verification_trace.py` gain the status `superseded` (no operation, the replacing rule carries the trace), with BE-GO-15 in `design/backend/be-lock.json`. Is the tool change correct, and does it hide anything? Run the checks (`check_locks.py`, back-end `check_locks.py --check`, `gen_coverage.py --check`, `screen_requirements.py`, `gen_verification_trace.py --check`).
