# Checklist audit · Requirements (step 4.2) — overview batch 2 (groups 5 to 8, 27 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD (checkout, switch, reset, stash). Work in a full clone under /tmp (no --depth) when you need to run something, and delete it afterwards. Report in your reply only.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message; read files with `git show <commit>:<path>`.

## 0. Background
Pre-implementation step 4.2 audits the requirements against 7 checklists (1,307 checkpoints) in batches. Batch 1 (overview groups 1–4) is closed by both auditors. This is batch 2: `tools/checklists/requirements/01_overview.json` (md5 `1e703ec52a168421747d0c15635f2ef6`), groups 5–8. The app: Flutter Android app with an embedded Python engine, one owner who is also the only user, one phone, no server, no web app, no export. The front-end design is locked and must not change; requirements follow it. The Test Plan (step 4.1) is complete. Approvals are PROVISIONAL.

Changed in this commit: `docs/planning/requirements-plan.md` gains §10 "Who does what" (writes / reviews / approves / informed per kind, the conflict rule, the baseline signer; later sections renumbered, references updated in open-questions.md and ADR-0004); ES-1, ES-2 (PRD 1.3.1), DBC-20 (core data rules 1.8.1) and their RTM rows (RTM 1.3.2) name the full lists instead of "etc." (meaning unchanged, `drafted_by: Claude`); db-changes report addendum; back-end BE-GO-16.

## 1. What to audit
Checkpoints 5.1 to 8.10. The author's verdicts and evidence are in `docs/reviews/requirements/overview-batch02.json` (20 pass, 7 partial), with measurements over all 308 requirements.
Look hardest at:
- **Quality of the 308 statements (7.x, 8.x):** re-measure yourself: statements with more than one SHALL, without SHALL, vague words (the back-end screen's VAGUE list), missing criteria, TBD; state coverage (loading, empty, error, offline). Are the counts right, and is any pass really partial?
- **The three text changes:** is the meaning unchanged, do the named files really hold the full lists (E1–E22, the 40 types, the contract enums), and do PRD, core data rules and RTM carry the same text?
- **Roles and conflicts (5.x, 6.x):** are the who-does-what table and the reviews by area backed by real evidence, or only claimed?
- **8.7:** are ASVS and MASVS named as the security design says?

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 27). 5. Last line exactly: `TAG: RQ-OVERVIEW-B2 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-OVERVIEW-B2-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Round 1 fixes are in `overview-batch02.json` › `round_1`. Check: `requirements-plan.md` §10 (features, components, outside interfaces; reviews by area, no support desk); rows 5.3, 5.4, 7.3 now partial and 8.1 with the DBC-09 fix; the DBC-09 criterion in the core data rules (1.8.1) and the regenerated `design/db/coverage/requirement-extraction.csv`; the database change report (rows 5 and 6); the state counts (occurrences and requirements). Re-run the checks.
