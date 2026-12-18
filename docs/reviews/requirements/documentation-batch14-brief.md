# Checklist audit · Requirements (step 4.2) — documentation batch 14 (Glossary groups 1 to 3, 10 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. When you need to run something, clone with `git clone --shared . /tmp/<name>` (/tmp is small) and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Six documentation parts are closed (Handoff, Feature Inventory, Component Inventory, Feature-Comp Map, Domain Model, Traceability). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Glossary**, groups 1–3 (checkpoints 1.1–3.5).

Changed: `docs/planning/glossary.csv` — columns Term, Definition (was Meaning), Aliases, Abbreviation, Example, Source, Status, Audience, Code name, Replaced by; statuses draft / approved / deprecated (old "active" → approved); 7 retired-app terms deprecated with replacements; Holding, TDS, Broker corrected from `design/db/conceptual/glossary.json`; 15 circular definitions reworded; Data class shortened; 12 abbreviation terms added (210 terms) — finding D14-F-01. New `docs/planning/glossary.md` (generated, alphabetical) and `docs/reviews/requirements/gen_glossary.py` (derived Abbreviation / Audience / Code name, sorting, checks).

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch14.json` (8 pass, 2 partial). Look hardest at:
- **D14-F-01:** are the 7 deprecations right and their replacements the locked database names? Are Holding, TDS, Broker now true? Do the 15 rewordings keep the meaning (compare with the parent commit)? Are the 12 new abbreviation expansions true (NSDL, CDSL, ULID …)?
- **Derived columns:** is Audience (term shown on a locked board) and Code name (snake_case match in the data dictionary) right on a spot check of 15 terms? Any obviously wrong user-facing / internal mark?
- **The checks:** do they refuse a duplicate term, a wrong status, a deprecated term without a known replacement, a circular definition (and not code tokens like `.staging`)?
- **Verdicts:** 2.1 (CSV source + generated Markdown), 3.1, 3.3; partials 2.4, 3.4.
- **Side effects:** no tool reads the glossary's content (check); every other check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 10). 5. Last line exactly: `TAG: RQ-DOC-B14 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B14-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 points are fixed (`documentation-batch14.json` › `round_1`; verdicts 8 pass, 2 partial): Audience is now kept by hand in `glossary.csv` (36 words the owner reads on the screens; the board-text rule is removed from `gen_glossary.py` 1.1.0, which now only checks the value); the 8 abbreviation terms DB, DKBT, FAB, NCD, PKCE, PSRS, SLI, SLO carry full forms and the check refuses an all-capitals term without one (REAL and MINOR excepted: they are words, not abbreviations); Watch state no longer claims a watch_state column; Hold is deprecated with the new term Move to Portfolio; FeedbackOutbox is deprecated → Feedback Outbox; AppMeta is removed (used in no document; check with git grep). Check the 36 user-facing terms against the screens, the new definitions, and re-run every check.
