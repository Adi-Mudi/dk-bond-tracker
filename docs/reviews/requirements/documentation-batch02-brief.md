# Checklist audit · Requirements (step 4.2) — documentation batch 2 (Handoff groups 4 to 6, 18 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Batch 1 (Handoff 1.1–3.11) is closed (`documentation-batch01.json`, 12 pass, 13 partial, 1 n/a). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Handoff**, groups 4–6 (checkpoints 4.1–6.2). The formal handoff runs after the Design Gate (6.1), which is not done, so "held", "signed" and "complete" stay partial. The front-end design is locked and never edited.

Changed: `docs/planning/handoff-record.md` 0.2.0 — §3 now says the outputs carry no version or baseline yet; new §7 (change control, risks, build order). Sections 1–6 keep their numbers.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch02.json` (7 pass, 11 partial). Look hardest at:
- **Passes:** 4.3 (is the change path real — gaps report, developer list, CRs?), 4.7 (is a pass right when the handoff has not run, and are the ARCH-R risks really owned and treated?), 5.3, 5.4 (any commit to `design/frontend/stitch/confirmed/` or `design/frontend/` after 2026-12-08?), 5.5.
- **Partials:** is each reason true (4.1 undrawn screens FE-S-09 / FE-S-19, 4.4 what is and is not carried, 4.6 build order and OQ-02, 5.1, 6.1 count 24)?
- **Truth of §3 and §7** of the handoff record.
- **Side effects:** every check (`tools/versioning/check_locks.py`, `check_versions.py --base origin/feat`, `gen_handoff_files.py --check`, back-end and database checks).

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 18). 5. Last line exactly: `TAG: RQ-DOC-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B2-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 minors are fixed (`documentation-batch02.json` › `round_1`): build order "1 to 9" in handoff-record.md §7 and row 4.6; row 6.1 says 22 partial rows in groups 1–5 (13 + 9) plus 2 in group 6 = 24; row 4.1 describes FE-S-19 as the sub-screens and flows behind rows of Settings, About, Portfolio, Dashboard and Goals, including the filter and sort sheets. Check these three and that nothing else changed; re-run every check.
