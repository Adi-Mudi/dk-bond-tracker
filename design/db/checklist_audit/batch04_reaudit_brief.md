# Checklist audit · Batch 4 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch04_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round
- **First-round reports:** `design/db/checklist_audit/reports/batch04_agy.txt` (and `batch04_opencode.txt` when present).
- **Fix commit:** the HEAD commit named "checklist batch 4 fixes".
- **`design/db/conceptual/conceptual_design.md` v0.2.6:**
  - §2 Issuer Company in area A; §4 row R11; §8 deferred items tagged Logical / Physical;
  - **§12 (new):** subject-area definitions; entity definition table (purpose "This stores …", kind main/junction/lookup, data category, identity, states, sources, owner); relationship detail R1–R11 + M:N with min..max on both ends, both reading sentences and time-variant flags; fan- and chasm-trap checks; EER semantics; aggregates; BR sources and owners; privacy tiers; sample-row check; Q1–Q12 walk-through on the conceptual relationships; layer and feature order; conceptual gate record.
- **Conceptual ERD v0.2.4** (DrawDB MCP import → export): the Bond Position identity label now reads "one per save"; legend title v0.2.4 (batch 3 added the colour and line key).
- **Glossary:** `design/db/conceptual/glossary.json` v0.2.6 adds Issuer Company, lifecycle state terms and the relationship verbs. `docs/planning/glossary.csv` gains the 8 missing entity terms (draft; Requirements approves).
- **Records:** `docs/build/feature-order.md`; `design/db/coverage/hoberman-scorecard.md` (CDM, six categories); crud-matrix, state-models and gap-log exist since batch 2.
- **CI:** `.github/workflows/db-migrate.yml` is rewritten for the new design:
  - drift / generated-records / tests (including the linter);
  - ERD level checks when the checker is present;
  - Liquibase validate + update + update-sql, compared with the phone runner.
  - The old retired-schema smoke and the rollback step are removed (forward-only, ADR-0005). It is not yet run on GitHub (nothing pushed).
- **Gate sign-off by the product owner / tech lead is PENDING** until this re-audit returns.

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B4-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B4-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
