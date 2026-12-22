# Checklist audit · Requirements (step 4.2) — overview batch 3 (groups 9 to 13, 34 checkpoints — the last overview batch)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.2 audits the requirements against 7 checklists (1,307 checkpoints) in batches. Batches 1 and 2 (overview groups 1–8) are closed by both auditors. This is batch 3: `tools/checklists/requirements/01_overview.json` (md5 `1e703ec52a168421747d0c15635f2ef6`), groups 9–13. The app: Flutter Android app with an embedded Python engine, one owner who is also the only user, one phone, no server, no web app, no export. The front-end design is locked and must not change; requirements follow it. The Test Plan (step 4.1) is complete. Approvals are PROVISIONAL.

Changed in this commit: `docs/planning/requirements-plan.md` §9 says what is true about approval: each requirement carries status accepted, but the PRD document is still `draft`; the owner approves the set at the baseline (the earlier text said "all 308 were approved by the owner"). Many rows here are "not yet": the baseline, its tag, record and signatures belong to step 4.3.

## 1. What to audit
Checkpoints 9.1 to 13.4. The author's verdicts and evidence are in `docs/reviews/requirements/overview-batch03.json` (18 pass, 15 partial, 1 n/a).
Look hardest at:
- **Files that must exist (11.x):** check `docs/planning/`, `design/`, `contracts/` yourself. Is any verdict too kind or too strict?
- **Locks (10.10, 11.9):** which two-pass tabs really have a signed pass 1 lock, and where?
- **Anti-patterns (12.x):** search the requirements yourself, for example two IDs for the same requirement (12.8), requirements naming a layout or table (12.1), and missing error, empty, offline or permission-denied behaviour (12.3).
- **Approval (9.3):** is the PRD's status `draft` while the requirements say accepted correctly reported, and does it affect row 7.8 of batch 2 (see `note_on_batch_2`)?
- **13.1:** are all 93 overview checks covered across the three batch records, each with a reason when not a pass?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 34). 5. Last line exactly: `TAG: RQ-OVERVIEW-B3 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-OVERVIEW-B3-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `overview-batch03.json` › `round_1`. Check: `requirements-plan.md` §4 "Old IDs still cited" (BR-S23, AF-nn, PV-nn, LIQ-nn, ILF-nn → current IDs); rows 10.6 and 12.8 now partial; notes of 11.5, 10.10, 11.9; and the new finding **RQ-F-01** (`findings`): is it true that the back-end watchlist expiry job contradicts DBC-11, and is the proposed fix (a separate change batch: back-end CR, contract wording CR, no database change) right and complete?
