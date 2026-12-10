# Checklist audit · Batch 1 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch01_brief.md` still applies: the same 120 checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round
- **First-round reports:** `design/db/checklist_audit/reports/batch01_agy.txt` and `batch01_opencode.txt`.
- **Fix commit:** `9e23dc76`. New or changed files, all under `design/db/` unless a path says otherwise:

| File | Content |
|---|---|
| `inputs/inputs_baseline.md` | **the signed Path B inputs baseline v1.0**: path choice and fallback, stakeholders and data roles, input register, quality screen, priority, scope, change control, workload and access-pattern matrix, volume, compliance, DPIA, risks, RPO/RTO/SLO, open questions, review, risk acceptance, sign-off |
| `docs/requirements/db_claude_core_rules_psrs_20261209.json` | v1.6, **approved**, with `approval_record` |
| `coverage/coverage_tracker.csv`, `coverage/field_register.csv`, `coverage/README.md` | coverage tracker (70 inputs), field register (188 contract fields), coverage % |
| `dictionary.md` | data dictionary, 205 columns |
| `conventions.md` | house rules in one file, including the DB browse tool and file naming |
| `adr/0001…0006` | decision records |
| `governance/` | classification.csv, access-roles, retention-and-erasure, quality-rules, control-map |
| `operations/` | topology, backup-and-restore, runbooks, readiness-checklist |
| `verification/` | evidence-pack, schema-diff-20261210, access-baseline.csv |
| `schema-plan.md`, `migration-plan.md`, `seed-data-plan.md`, `standards_register.md` | plans and the standards register mapping |
| `erd/*.svg`, `erd/README.md` | SVG pictures generated from the DrawDB JSON (`tools/gen_docs.py`, `--check` keeps them current) |
| `DESIGN_JOURNEY.md` Part 4 | stage-review schedule |
| `physical/P5_storage_security.md` §6 | RPO / RTO numbers |

- Read-only checks you may run:
  - `python3 -B design/db/tools/gen_docs.py --check` → `stale: none`;
  - plus the commands in batch 1 §2 and P7.

## Developer rulings to apply (they override the checklist wording)
1. **File naming (ADR-0005):** one changeset file per change.
   - Server stores: `YYYYMMDDHHMMSS-FEAT-NNN-[feature-name]-[description].sql`.
   - **On-device store (this project): named by schema version, for example `v002/010_tables.sql`.**
   - Judge S1-2.2 by this rule.
2. **SVG pictures** are generated from the DrawDB JSON (ADR-0006); this counts as the SVG export.
3. **Sign-off:** the developer approved requirements v1.6 and inputs baseline v1.0 on 2026-12-10 (inputs §20).

## Items recorded as open by phase (judge them, but they cannot be done before the build)
- S1-1.7 on-device GO run: build step 8 (inputs §17 O6).
- S1-4.1 Schema Lock record: batch 11.
- D15 migration linter "To check": `standards_register.md`.

If you consider such an item correctly recorded with an owner and a due point, say so in the finding.

## Reply
Use exactly the format of batch 1 §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B1-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B1-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
