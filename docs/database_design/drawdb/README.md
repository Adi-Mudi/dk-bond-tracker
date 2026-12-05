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

### Steps (JSON — preferred)
1. Import diagram → `dk_bond_tracker_drawdb.json`
2. 8 tables + 2 relationships

## Notes
- JSON preferred for fidelity.
- SQL file is visual convenience only.
- SSOT: `../schema.sql`.
