# DrawDB — how to open

## Q1 — folder looks empty?
This folder is **not empty** on disk. It contains:
1. `dk_bond_tracker_drawdb.json` (diagram import)
2. `schema_drawdb_import.sql` (SQL import, DrawDB-safe)
3. `README.md` (this file)

**Exact path:**
`docs/database_design/drawdb/`

If the file manager shows empty: press **F5 / refresh**, or reopen the folder.
Do **not** open drawdb.app's own empty project folder.

## Q2 — Import from SQL error (`PRAGMA` at Ln 4)
`schema.sql` starts with `PRAGMA foreign_keys = ON;` — DrawDB's SQL parser rejects PRAGMA.

**Use this file for SQL import instead:**
`schema_drawdb_import.sql` (PRAGMA removed, ASCII comments only)

### Steps (SQL import)
1. Open https://drawdb.app
2. Menu → **Import from SQL**
3. Tab **Upload file** → select `schema_drawdb_import.sql`
4. Optional: check **Overwrite existing diagram**
5. Click **Import**

### Steps (JSON import — preferred)
1. Open https://drawdb.app
2. Menu → **Import diagram**
3. Select `dk_bond_tracker_drawdb.json`
4. 8 tables + 2 relationships should appear

## Notes
- Structure SSOT remains `../schema.sql` (with PRAGMA for real SQLite).
- `schema_drawdb_import.sql` is only for DrawDB canvas import.
- Do not re-export DrawDB SQL as a new schema source.
