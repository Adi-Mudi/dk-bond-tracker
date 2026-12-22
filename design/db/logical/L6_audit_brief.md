# L6 audit brief — DK Bond Tracker database design (conceptual + logical), db-claude lane

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Worktree (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard-db-claude` · branch `db-claude` · audited commit: the HEAD of `db-claude` when you start (report the hash).

## 1. What is being audited
The database design is being rebuilt from scratch for an Android bond-tracking app. The local Python engine stores data in SQLite; the engine calculates derived values. The design is at the end of the LOGICAL stage. Physical (SQLite DDL) has NOT started, so do not report missing DDL, indexes or SQL types.

| # | Artifact | Path (relative to worktree) |
|---|---|---|
| 1 | Conceptual ERD (DrawDB JSON) | `design/db/erd/conceptual_erd.json` |
| 2 | Conceptual design + glossary | `design/db/conceptual/conceptual_design.md`, `design/db/conceptual/glossary.json` |
| 3 | Logical ERD v0.4.0 (DrawDB JSON, 17 tables, 175 columns) | `design/db/erd/logical_erd.json` |
| 4 | Logical stage records | `design/db/logical/L0_entry_gate.md`, `L3_normalisation.md`, `L4_integrity_rules.md`, `L5_validation.md` |
| 5 | Requirements (DBC-01..38, H1..H4) | `docs/planning/db_claude_core_rules_psrs_20261209.json` |

Reference inputs (the truth to check against; do not audit these themselves):
- the signed API contract: `contracts/openapi.yaml`, `contracts/schemas/*.json`, `contracts/shared-conventions.json`;
- the page requirements in `docs/planning/` (watchlist_, portfolio_, dashboard_, goals_, alerts_, settings_, about_, isin_autofetch_);
- the locked front-end in `design/frontend/stitch/confirmed/`.

Developer rulings in the DBC requirements override older page requirements. Their `supersedes_items` and `contract_flags` list the known, accepted differences, so do not re-report those.

## 2. Check these (cite file + table/column or requirement id for every finding)
1. **Traceability.** Every conceptual entity has a logical table, and every logical column traces to a contract field or a DBC requirement. Nothing the contract or a locked screen needs is missing.
2. **Normalisation.** 1NF/2NF/3NF/BCNF. Look for repeated groups, partial or transitive dependencies, and stored values that should be calculated (see DBC-31). Also look for the opposite: values that are calculated but cannot be derived from stored data.
3. **Keys and relationships.** Primary keys, business keys (UNIQUE), foreign keys, cardinality and optionality, the supertype/subtype pattern (bond_position → watchlist_entry / holding), and delete rules (Restrict / Cascade).
4. **Integrity rules (L4 B1–B16).** Is each rule complete, consistent with the requirements, and enforceable from the stored columns? Look for contradictions between rules, requirements and the ERD notes.
5. **Contract coverage (L5).** Is the 50-operation coverage and the CRUD matrix correct? Is any operation field unaccounted for?
6. **Conventions.** Money is stored as integer paise (`_minor`), percents as exact decimals with 4 places, ULID ids, dates as YYYY-MM-DD, snake_case names, singular tables, `<table>_id` foreign keys, `is_`/`has_` booleans. Every field comment starts with a domain, and every table comment starts with a kind.
7. **Industry standard.** Is anything against common practice for a single-user local SQLite app (DAMA-DMBOK2, Connolly & Begg, Elmasri & Navathe)?

You may run the project checker, which is read-only:
`python3 /mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/drawdb/check_levels.py logical design/db/erd/logical_erd.json --against design/db/erd/conceptual_erd.json` (expected: 0 errors).

## 3. Reply format (in chat only, no files)
- **Audited commit:** `<hash>`
- **Findings table**, at most 25 rows, most severe first. Columns: `# | severity (BLOCKER / MAJOR / MINOR) | artifact + location | finding | evidence | suggested fix`.
  - BLOCKER = the physical design cannot start correctly.
  - MAJOR = a wrong or missing rule or column that would cause a bug.
  - MINOR = wording, naming, or a documentation gap.
- **What is correct:** 3–5 bullets.
- **Last line exactly:** `TAG: DB-CLAUDE-L6-AUDIT <PASS|PASS-WITH-MINORS|FAIL>` for AGY, or `TAG: DB-CLAUDE-L6-AUDIT-OC <PASS|PASS-WITH-MINORS|FAIL>` for OpenCode.
