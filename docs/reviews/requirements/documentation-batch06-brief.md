# Checklist audit · Requirements (step 4.2) — documentation batch 6 (Component Inventory groups 4 to 6, 19 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Batch 5 (Component Inventory groups 1–3) is closed (9 pass, 6 partial). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Component Inventory**, groups 4–6 (checkpoints 4.1–6.2). The front-end design is locked and never edited.

Changed: `docs/planning/handoff-record.md` 0.6.0, new §10 "Rules for every component" (text scale and direction, theme, reduced motion, platform, touch and spoken name, tests, long lists). No inventory row changed.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch06.json` (5 pass, 13 partial, 1 n/a). Look hardest at:
- **Passes written once for all components** (4.2, 4.9, 4.11): is a single app-wide rule with "no row differs" an honest pass, and is each rule really in its source (`app_essentials.html` text scaling, Test Plan 9.5, HO-FE-04, FE-D-03 / ST-X8, HO-NFR-07 (2))? Also 5.1 and 5.4.
- **Truth of §10:** every fact against its source (48 dp, spoken labels, the capacity limits in `design/nfr/nfr-design.json`, the Load More rule, widget + golden tests at L2). Anything invented?
- **Partials:** is each reason true (for example 45 rows without error or empty state, CI-5 page-specific wording, the form components named in 4.10)?
- **Side effects:** every check (`gen_handoff_files.py --check`, `check_components.py`, back-end and database checks, locks, versions).

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 19). 5. Last line exactly: `TAG: RQ-DOC-B6 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B6-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
OpenCode's round 1 finding is fixed: `handoff-record.md` 0.6.1 §10 "Long lists" now says lists show all rows with scroll-to-top at today's sizes (14–50 bonds) and switch to a Load More button beyond 100 rows (`app_essentials.html` §16), the ledger rule WL-H4 says never infinite scroll, and no page uses infinite scroll; row 4.12's note follows (verdict unchanged). Check this against `app_essentials.html` §16 and WL-H4, that nothing else changed, and re-run every check.
