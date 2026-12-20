# P7 audit brief — DK Bond Tracker PHYSICAL database design (SQLite), db-claude lane

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file (no `__pycache__`, no `.db` files inside the worktree — if you run tests, run them exactly as given below, they use in-memory or temp databases), do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Worktree (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard-db-claude` · branch `db-claude` · audited commit: the HEAD of `db-claude` when you start (report the hash).

## 1. What is being audited
The database for an Android bond-tracking app. A local Python engine (Python 3.13, built-in `sqlite3`) owns one SQLite file `bonds.db` on the phone; single user; the engine calculates derived values. Conceptual and logical stages are frozen and already audited (tags `v0.2.3-db-claude-conceptual`, `v0.5.0-db-claude-logical`) — do **not** re-audit them, only check the physical design is faithful to them. Physical stages P0–P6 are done; this is the P7 gate before freeze.

| # | Artifact | Path (relative to worktree) |
|---|---|---|
| 1 | Physical ERD v0.5.0 (DrawDB JSON: 17 tables, 205 columns, CHECKs, 24 indexes) | `design/db/erd/physical_erd.json` |
| 2 | Stage records P0–P6 (decisions) | `design/db/physical/P0_entry_gate.md` … `P6_migrations_tests.md` |
| 3 | Rules (56 triggers B1–B16), views, pragmas | `design/db/physical/P2_triggers.sql`, `P4_views.sql`, `P5_pragmas.sql` |
| 4 | Full generated schema (readable snapshot) | `design/db/schema.sql` |
| 5 | Generators | `design/db/physical/tools/gen_ddl.py`, `gen_triggers.py`, `p3_workload.py` |
| 6 | Delivery: Liquibase changelog v001 + phone migration runner | `db/README.md`, `db/on-device/**`, `tools/db-changelog/build_changelog.py`, `tools/db-changelog/migrate.py` |
| 7 | Tests (56) | `design/db/physical/tests/test_p*.py` |
| 8 | Requirements (DBC-01..44, H1..H4) | `docs/planning/db_claude_core_rules_psrs_20261209.json` |

Reference inputs (truth; do not audit them): `design/db/erd/logical_erd.json`, `design/db/logical/L4_integrity_rules.md` (rules B1–B16), `contracts/openapi.yaml`, `contracts/schemas/*.json`, `contracts/shared-conventions.json`, `design/frontend/stitch/confirmed/`.

Developer rulings in the DBC requirements override older page requirements; `supersedes_items` and `contract_flags` list known, accepted differences — do not re-report those. Known open items, do not report: (a) a Liquibase CLI run needs the sqlite-jdbc driver, not yet downloaded (the phone path does not use Liquibase); (b) backup-key recovery on a new phone belongs to the backup feature, not the schema; (c) the `app_settings` and `update_check` rows are created by the engine on first start (they need a per-install `install_key`), not seeded.

## 2. Check these (cite file + table/column/trigger/line or requirement id for every finding)
1. **Logical → physical fidelity.** Every logical table/column/key/FK exists with the right SQLite STRICT type per P0 §3 (no REAL; money INTEGER paise; percent INTEGER ×10,000; dates TEXT `YYYY-MM-DD`; instants INTEGER epoch-ms UTC; booleans INTEGER 0/1). FK delete rules match the logical design.
2. **Rules (B1–B16).** Each L4 rule is enforced (CHECK, UNIQUE, FK or trigger) and the trigger logic is correct — look for rules that can be bypassed (UPDATE path missing, NULL slipping through a CHECK, wrong `OLD`/`NEW`, `IS` vs `=`), or rules that block valid data.
3. **Indexes (P3).** Every FK and hot query is served; no redundant index; the partial index is usable by its query.
4. **Views and derived data (P4).** `v_bond_position`, `v_payment` compute what the contract needs; no stored value that should be derived (DBC-31); the "today" rule (views never call `'now'`) holds.
5. **Storage and security (P5).** Pragmas correct and placed right (on-create vs every connection), WAL/secure_delete/trusted_schema/foreign_keys, file privacy, backup exclusion.
6. **Migrations (P6).** `migrate.py` is atomic per version, refuses foreign/newer/damaged files, keeps `user_version` correct; the changelog matches the design (`--check`); a v002 can be added safely.
7. **Tests.** Do the 56 tests really prove the rules (no false passes)? Name important untested rules.
8. **Industry standard.** Anything against common practice for a single-user local SQLite app (SQLite docs, Connolly & Begg physical steps 3–8, DAMA-DMBOK2).

Read-only commands you may run from the worktree root (expected results in brackets):
- `python3 -B -m unittest discover -s design/db/physical/tests -p "test_*.py"` [56 tests OK]
- `python3 -B tools/db-changelog/build_changelog.py --check` [drift: none]
- `python3 -B /mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/drawdb/check_levels.py physical design/db/erd/physical_erd.json --against design/db/erd/logical_erd.json --technical created_at,updated_at` [errors 0]

## 3. Reply format (in chat only, no files)
- **Audited commit:** `<hash>`
- **Findings table**, at most 25 rows, most severe first. Columns: `# | severity (BLOCKER / MAJOR / MINOR) | artifact + location | finding | evidence | suggested fix`.
  - BLOCKER = the database cannot be built or would lose/corrupt data.
  - MAJOR = a wrong or missing rule, type, index or migration step that would cause a bug.
  - MINOR = wording, naming, or a documentation gap.
- **What is correct:** 3–5 bullets.
- **Last line exactly:** `TAG: DB-CLAUDE-P7-AUDIT <PASS|PASS-WITH-MINORS|FAIL>` for AGY, or `TAG: DB-CLAUDE-P7-AUDIT-OC <PASS|PASS-WITH-MINORS|FAIL>` for OpenCode.
