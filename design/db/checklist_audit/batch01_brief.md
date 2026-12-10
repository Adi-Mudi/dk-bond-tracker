# Checklist audit · Batch 1 of 11 — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Worktree (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard-db-claude` · branch `db-claude` · audited commit: the HEAD of `db-claude` when you start (report the hash). The design is frozen at tag `v0.5.1-db-claude-physical`.

## 1. What this audit is
The whole database design (conceptual → logical → physical, SQLite on Android) is finished. It is now checked, **batch by batch**, against the project's database design checklist:
`/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/checklists/design/05_database.json` (v1.0.0, 1,001 checkpoints, md5 `4f0782a2b151baa4eca38dfb07e98e70`).

**This batch = 120 checkpoints: S1 Overview (28) + S3 Inputs · Path B (92).** S2 Inputs · Path A is not audited, because this design took Path B (the requirements phase ran first). Audit only this batch; later batches come separately.

Print the batch (read-only):
`python3 -B design/db/checklist_audit/show_batch.py 1`
Each checkpoint is printed as `S<subtab>-<id>` (for example `S3-2.4`). Use exactly these ids.

## 2. Where the evidence is (all paths relative to the worktree)
- Design records:
  - `design/db/DESIGN_JOURNEY.md` (overview of every stage);
  - `design/db/conceptual/` (conceptual_design.md, glossary.json);
  - `design/db/logical/` (L0 entry gate = the inputs record; L3, L4, L5; L6 audit);
  - `design/db/physical/` (P0–P7 records, SQL sources, tools, tests, P7 audit).
- Diagrams (DrawDB JSON): `design/db/erd/conceptual_erd.json`, `logical_erd.json`, `physical_erd.json`.
- Schema and migrations: `design/db/schema.sql`, `db/` (Liquibase changelog + phone runner `db/tools/migrate.py`, `db/README.md`).
- Requirements:
  - `docs/requirements/db_claude_core_rules_psrs_20261209.json` (database requirements DBC-01..44, H1..H4; its `supersedes_items`, `contract_flags` and `front_end_design_needed` list known, accepted items);
  - the global PRD and RTM, `docs/requirements/dk_bond_tracker_global_prd_20261130.json` and `dk_bond_tracker_global_rtm_20261130.json`;
  - the page requirements in `docs/requirements/*_psrs_*.json`.
- Contract: `contracts/openapi.yaml`, `contracts/schemas/*.json`, `contracts/shared-conventions.json`, other `contracts/*.json`.
- Locked front end: `frontend/confirmed/`. Project rules: `AGENTS.md` in the main worktree.

Product context: a single-user Android app. A local Python engine owns one SQLite file on the phone; there is no server, no multi-tenancy and no other database user. Personal financial data (bond holdings, payments) of one person.

## 3. How to judge each checkpoint
- **PASS**: the evidence exists and meets the condition. Cite one file (and section if useful).
- **PARTIAL**: some of it exists; say exactly what is missing.
- **FAIL**: missing or wrong.
- **N/A**: genuinely does not apply to a single-user, on-device SQLite app. Give the reason. Do **not** use N/A just because something is missing, because missing means FAIL. Where the checklist names a specific file or folder (for example `design/db/dictionary`, `design/db/conventions`), the same content in another clearly named file counts as PASS, provided you cite it.

## 4. Reply format (in chat only, no files). Keep it compact.
1. **Audited commit:** `<hash>`
2. **Verdict lines.** Every one of the 120 ids appears exactly once, grouped:
   - `PASS: S1-1.1, S1-1.2, …`
   - `N/A: S1-2.6 (reason), …`
3. **Findings table** for every PARTIAL and FAIL, most important first. Columns: `# | id | PARTIAL/FAIL | what is missing or wrong | evidence looked at | suggested fix (which file to add or change)`.
4. **Counts:** PASS / PARTIAL / FAIL / N/A (they must total 120).
5. **Last line exactly:** `TAG: DB-CHECKLIST-B1 <PASS|PASS-WITH-MINORS|FAIL>` for AGY, or `TAG: DB-CHECKLIST-B1-OC <PASS|PASS-WITH-MINORS|FAIL>` for OpenCode.
