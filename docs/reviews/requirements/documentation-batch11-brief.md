# Checklist audit · Requirements (step 4.2) — documentation batch 11 (Domain Model groups 9 to 14, 26 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Domain Model groups 1–8 are closed (pass 1 locked). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Domain Model**, groups 9–14 (checkpoints 9.1–14.3) — the last Domain Model batch.

Changed: `docs/planning/domain-model.md` 0.3.0 — new §9 invariants (the 38 business rules with owner, layer, database object, tests, source), §10 domain events (after-commit callbacks, the outbox, the 8 jobs with trigger, payload, consumer, version), §11 boundaries, §12 retention and delete style, §13 change log; `docs/reviews/requirements/gen_domain_model.py` (those sections; rule owners derived from the database objects, wildcards expanded against `design/db/schema.sql`, a fixed list for rules that name no table; the contract citation count computed). §1–§6 unchanged.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch11.json` (19 pass, 6 partial, 1 n/a). Look hardest at:
- **§9:** is every rule's "Belongs to" right — check the derived ones against the schema objects and the fixed ones (`RULE_OWNER`) against conceptual §12.6 and the rule text? Are the layer counts (10 both, 23 database, 5 engine) and the contract count (12 of 50) right? Is 10.1 a fair pass (short statements, every rule names its tests)?
- **§10:** do the 8 rows match `design/backend/async-jobs/async-catalog.json`, and the after-commit and outbox text `design/backend/layers/layers-detail.json` S3-L2-4.12 / 4.13? Is 12.6's partial right?
- **§12:** match `design/db/coverage/entities.csv`; the personal-data erasure sentence against the erasure rules.
- **Verdicts:** 12.2, 12.3, 13.1 (row_version as ETag), 13.4; partials 10.3, 10.4, 12.6, 14.x.
- **Side effects:** `gen_domain_model.py --check`, the pass 1 lock still matching, every other check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 26). 5. Last line exactly: `TAG: RQ-DOC-B11 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B11-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.

## Round 2
AGY's round 1 finding is fixed (`documentation-batch11.json` › `round_1`): `domain-model.md` 0.3.1 §12 now says, from `design/db/governance/retention-and-erasure.md`, that the e-mail address is kept until the owner clears it or uninstalls the app, and that switching e-mail alerts off only stops the sending (consent withdrawn) without deleting the address; the change log has a 0.3.1 entry; row 12.4's note and source follow (verdict pass). Check the sentence against `retention-and-erasure.md` (retention table and "Consent and withdrawal"), `PATCH /prefs` in `contracts/openapi.yaml` (emailAddress null clears) and `entities.csv`; confirm nothing else changed and re-run every check.
