# Checklist audit · Batch 8 of 11 — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Worktree (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard-db-claude` · branch `db-claude` · audited commit: the HEAD of `db-claude` when you start (report the hash). Design frozen at tag `v0.5.1-db-claude-physical`; the checklist was updated, so every batch is audited again against the new version; earlier fixes stay in place.

## 1. This batch
**65 checkpoints: S10 Operations & Resilience (65).** Audit only these; other batches come separately.
Print them (read-only): `python3 -B design/db/checklist_audit/show_batch.py 8`. Use the printed ids `S<subtab>-<id>` exactly.
Checklist: `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/checklists/design/05_database.json` (v1.0.0, UPDATED by the developer 2026-12-10, 1,222 checkpoints, md5 `ed9d563434500b234a6a371fb305190b`).

## 2. Where the evidence is (paths relative to the worktree)
- Start here: `design/db/DESIGN_JOURNEY.md` (every stage, gates, reviews) and `design/db/inputs/inputs_baseline.md` (signed inputs: register, roles, workload, volume, compliance, risks, RPO/RTO, open items §17).
- House rules: `design/db/conventions.md`, decisions `design/db/adr/`, standards mapping `design/db/standards_register.md`.
- Model levels: `design/db/conceptual/` · `design/db/logical/` (L0–L6) · `design/db/physical/` (P0–P7, SQL sources, tools, tests, audits).
- Diagrams: `design/db/erd/*_erd.json` (DrawDB) + generated `*_erd.svg`; data dictionary `design/db/dictionary.md`.
- Coverage: `design/db/coverage/` (coverage_tracker.csv, field_register.csv, README.md with %).
- Governance / operations / verification: `design/db/governance/`, `design/db/operations/`, `design/db/verification/`; plans `design/db/schema-plan.md`, `migration-plan.md`, `seed-data-plan.md`.
- Schema + migrations: `design/db/schema.sql`, `db/` (Liquibase changelog, phone runner `tools/db-changelog/migrate.py`, `db/README.md`).
- Requirements: `docs/planning/db_claude_core_rules_psrs_20261209.json` (v1.6 approved; its `supersedes_items`, `contract_flags`, `front_end_design_needed` are known, accepted items), global PRD/RTM and page PSRS in `docs/planning/`. Contract: `contracts/`. Locked front end: `design/frontend/stitch/confirmed/`.
- Read-only checks you may run from the worktree root: `python3 -B -m unittest discover -s design/db/physical/tests -p "test_*.py"` (73 OK) · `python3 -B tools/db-changelog/build_changelog.py --check` (drift: none) · `python3 -B design/db/tools/gen_docs.py --check` (stale: none) · checker `python3 -B /mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/drawdb/check_levels.py physical design/db/erd/physical_erd.json --against design/db/erd/logical_erd.json --technical created_at,updated_at` (errors 0).

Product context: single-user Android app; a local Python engine owns one SQLite file on the phone; no server, no tenants, no other database user.
Developer rulings that override checklist wording: on-device changelog files are named by schema version, e.g. `v002/010_tables.sql` (server stores use `YYYYMMDDHHMMSS-FEAT-NNN-…`) — ADR-0005; ERD SVGs are generated from the DrawDB JSON — ADR-0006.

## 3. How to judge each checkpoint
- **PASS** — evidence exists and meets the condition (cite one file, section if useful).
- **PARTIAL** — some of it exists; say exactly what is missing.
- **FAIL** — missing or wrong.
- **N/A** — genuinely does not apply to a single-user, on-device SQLite app; give the reason. Missing ≠ N/A. The same content in a clearly named other file counts (cite it).
- Items that can only happen later (on-device GO run at build, Schema Lock at batch 11) may be PARTIAL "open by phase" — say whether an owner and due point are recorded.

- **Pass 1 locks and sign-offs (state at dispatch):** the 9 pass 1 lock records in `design/db/locks/` are **signed by the developer (2026-12-10)** and the retrospective waiver of "pass 2 after the lock" is **approved** (`design/db/locks/README.md`); later changes to locked files go through `gen_locks.py --change-request` (a bumped record waits for the developer's approval — judge such a record as PARTIAL "waiting for developer"). Other gate sign-offs may still be pending: mark them PARTIAL "waiting for developer", not FAIL. The checker rule B15 on the 5 System-area tables is a known conflict with Logical 2.16 / Conceptual 11.3 waiting for the developer's ruling. Earlier dispositions: `design/db/checklist_audit/batch0[1-5]_dispositions.md`.

## 4. Reply format (in chat only, no files) — compact
1. **Audited commit:** `<hash>`
2. **Verdict lines** — every id of this batch exactly once: `PASS: …` · `PARTIAL: …` · `FAIL: …` · `N/A: id (reason), …`
3. **Findings table** for every PARTIAL and FAIL, most important first: `# | id | PARTIAL/FAIL | what is missing or wrong | evidence looked at | suggested fix (which file)`.
4. **Counts:** PASS / PARTIAL / FAIL / N/A (total 65).
5. **Last line exactly:** `TAG: DB-CHECKLIST-B8 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: DB-CHECKLIST-B8-OC <PASS|PASS-WITH-MINORS|FAIL>` (OpenCode).
6. **Delivery:** send the complete reply to my terminal through herdr (`hc send t256 "$(cat <<'REPORT' … REPORT)"`), then stop. Do not wait for me to read your screen.
