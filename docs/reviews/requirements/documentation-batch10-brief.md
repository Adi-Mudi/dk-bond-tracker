# Checklist audit · Requirements (step 4.2) — documentation batch 10 (Domain Model groups 6 to 8, 23 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: no file created, edited, moved or deleted here; no git command that moves HEAD. Work in a full clone under /tmp when you need to run something, and delete it afterwards. Read files with `git show <commit>:<path>` — at the commit, never the working tree.**

Repository: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the commit named in the dispatch message.

## 0. Background
Batch 9 (Domain Model groups 1–5, pass 1) is closed and pass 1 is locked: `docs/planning/locks/domain-model-pass1-v0.1.0.json` (PROVISIONAL). This batch: `tools/checklists/requirements/02_documentation.json` (md5 `451d5b8bb89b150725ab0ef5be1529bf`), sub-tab **Domain Model**, groups 6–8 (checkpoints 6.1–8.12): the pass 1 lock, and pass 2 for entities and attributes.

Changed: `docs/planning/domain-model.md` 0.2.0 — new §7 (entity details: lifecycle states, volumes, history, optimistic locking, reference data owner, identifier and spec rules) and §8 (attributes: the shared type list and the attribute rules, pointing to the data dictionary); `docs/reviews/requirements/gen_domain_model.py` (pass 2). §1–§6 are unchanged.

## 1. What to audit
The author's verdicts are in `docs/reviews/requirements/documentation-batch10.json` (21 pass, 1 partial, 1 n/a). Look hardest at:
- **Group 6:** does the lock record meet 6.2 (sub-tab, pass, version, SHA-256, approver)? Does `tools/versioning/check_locks.py` still match §1–§6? Is the pass 2 commit after the lock commit (6.3)?
- **§7 against its sources:** lifecycle states (conceptual §12.2, `design/db/coverage/state-models.md`), volumes and history (`design/db/coverage/entities.csv`), row_version on exactly the 14 edited tables (`design/db/dictionary.md`, ADR-0008), ULID claim (ADR-0002, security design).
- **§8 against its sources:** the type list (`design/db/conventions.md`, INR only, DBC-17 rounding), the counts (232 attributes, 136 required, 31 of 32 texts limited, 123 code values, 82 derived), personal data (`design/db/governance/classification.csv`) and the features named for minimisation, ADR-0007 audit columns.
- **Verdicts:** is any pass really a partial (7.2 with no spec yet, 7.7, 8.3's partial vs pass, 8.7's deviation, 8.12)?
- **Side effects:** `gen_domain_model.py --check`, the lock check, every other check.

## 2. How to judge
PASS = the verdict is right and the evidence says what the row claims. PARTIAL = something missing or wrong. FAIL = verdict wrong. REAL = would mislead a builder or the Developer; MINOR = wording / count.

## 3. Reply format — at most 6000 characters
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 23). 5. Last line exactly: `TAG: RQ-DOC-B10 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: RQ-DOC-B10-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
