# Checklist audit · Requirements (step 4.2) — documentation batch 15 (Glossary groups 4 to 7, 19 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. When you need to run something, clone with `git clone --shared . /tmp/<name>` (/tmp is small) and put any planting script inside that clone; delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Glossary groups 1–3 are closed (batch 14). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Glossary**, groups 4–7 (checkpoints 4.1–7.2) — the last Glossary batch.

Changed: `docs/planning/glossary.csv` ('Reference bucket (Q13)' removed as used nowhere; 'Legacy ID' deprecated → FEAT-NNN; 209 terms); `docs/reviews/requirements/gen_glossary.py` 1.2.0 (refuses a deprecated code-style name such as BondMaster in the living planning documents — the traceability matrix is skipped because it copies requirement texts from their sources; rules for renames and a 90-day sweep in glossary.md); `AGENTS.md` (new Glossary section). Open finding D15-F-01: BondMaster / PaymentLedgerEntry still appear in the PRD (DS-03, DS-04, DS-06), the security design (SEC-05, SEC-16) and two contract schemas — scheduled for change requests in the next checklists.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch15.json` (7 pass, 11 partial, 1 n/a). Look hardest at:
- **4.1:** re-run the usage search for every term (living documents, AGENTS.md, front-end design, boards); is any other term unused, and is the removal / deprecation right?
- **4.8:** plant a deprecated code-style name in a planning document in your clone — does the check fire? Is skipping the traceability matrix acceptable, and is D15-F-01 complete (any other place with a deprecated name)?
- **4.9:** the AGENTS.md section; does adding it change any lock?
- **Verdicts:** passes 4.3, 4.4, 4.6, 5.3, 6.1; partials and n/a — is each reason true?
- **Side effects:** every check, including `gen_glossary.py --check`.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 19). 5. Last line exactly: `TAG: RQ-DOC-B15 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B15-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
Both auditors' round 1 point is fixed (`documentation-batch15.json` › `round_1`): finding D15-F-01 and row 4.2 now list every file that still uses BondMaster / PaymentLedgerEntry / AppPrefs / AlertPrefs, from a search of the whole repository except legacy/, review records and the changelog — sources to change by change request (PRD, security design, two contract schemas, design/backend/auth-security/auth-detail.json, backend_design_overview.html and .drawio), generated copies (back-end coverage.csv, database requirement-extraction.csv, RTM, traceability matrix) and the early domain model kept as recorded input. Re-run your own search and confirm the list is complete; nothing else changed.
