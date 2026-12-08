# DrawDB — how to open

## Q1 — folder empty?
Path: `docs/database_design/drawdb/`
Files: `dk_bond_tracker_drawdb.json`, `schema_drawdb_import.sql`, `README.md`.
If file manager shows empty: refresh (F5). Do not open drawdb.app project folder.

## Q2 — Import from SQL errors

### Why it failed
1. `schema.sql` line 4 `PRAGMA` — DrawDB parser rejects PRAGMA.
2. `schema_drawdb_import.sql` line 92 — unquoted keyword `read` in `CHECK (read IN …)` breaks node-sql-parser (AGY DBD-SR).

### Fix applied (AGY-approved)
`schema_drawdb_import.sql` now:
- No PRAGMA
- Reserved identifiers double-quoted (`"read"`, `"key"`, `"value"`, …)
- No executable CHECK — constraints kept as `-- CHECK:` comments (DrawDB does not model CHECK on canvas)
- PK / NOT NULL / DEFAULT / UNIQUE / FOREIGN KEY kept
- CREATE INDEX without `IF NOT EXISTS`
- **Use SQLite dialect** in DrawDB import dialog if asked

`schema.sql` remains structural SSOT (full CHECKs for Liquibase/SQLite).

### Steps (SQL)
1. https://drawdb.app → Import from SQL
2. Upload **`schema_drawdb_import.sql`** (not schema.sql)
3. Dialect: **SQLite**
4. Overwrite optional → Import

### Steps (MCP-ONLY — developer rule 2026-12-05)
1. Design changes ONLY in DrawDB MCP (`:3000` / canvas `:5173`) — never hand-edit these JSON files.
2. Verify with `get_diagram` / `export_diagram`.
3. REMOVE old local JSON snapshots in this folder, then REPLACE with a fresh pure `export_diagram` payload.
4. 8 tables + 3 relationships expected:
   - fk_bonds_goal: bonds.goal_id -> financial_goals.id
   - fk_ledger_bond: payment_ledger.bond_id -> bonds.id
   - rel_bonds_master_isin: bonds.isin -> bond_master.isin (LOGICAL join R-02/BR-S20 — not a SQL FK)
5. Local `*.json` here are replace-only snapshots of MCP — not an authoring surface.
6. SQL import (`schema_drawdb_import.sql`) still shows only physical FKs — BondMaster edge comes from MCP/JSON.

## Exports (F-VER2-05 / 1.12 / 5.18)
| File | Theme |
|------|-------|
| `diagram_physical_light.svg` / `.png` | light |
| `diagram_physical_dark.svg` / `.png` | dark |
| `mcp_export_live.json` (+ backup/pure/app-import copies) | pure MCP export |
| `mcp_export_sql.txt` / `mcp_export_dbml.txt` | SQL / DBML |

Title + legend live in DrawDB note **Legend + version**: `dk_bond_tracker · physical · 93c11i · 2026-12-06`. Pair viewed for WCAG 1.4.11 line/label visibility.

## Notes
- JSON preferred for fidelity.
- SQL file is visual convenience only.
- SSOT: `../schema.sql`.

## Re-entry loop (ERD8 standard, 2026-12-05)
- Feature 2 with **same** house rules → back to **Step 3** (Conceptual/DrawDB) only — not Step 2.
- Rules or scope change → back to **Step 1** (nouns + house rules).

## Diagram title + version + legend (Select 6.7, 2026-12-06)
Title: `dk_bond_tracker · physical · 93c11i · 2026-12-06`. Legend note in DrawDB notes. Contrast target WCAG 3:1/4.5:1 Nordic Mist.
