# DrawDB — how to open (clean layout)

## Files kept (canonical only)
| File | Role |
|------|------|
| `mcp_export_live.json` | **Canonical diagram export** (import into DrawDB) |
| `mcp_export_sql.txt` | SQL export |
| `mcp_export_dbml.txt` | DBML export |
| `mcp_export_manifest.json` | Export metadata / pre-shutdown check |
| `diagram_physical_{light,dark}.{svg,png}` | Physical ERD views |
| `diagram_conceptual_{light,dark}.{svg,png}` | Conceptual ERD views |
| `schema_drawdb_import.sql` | Optional SQL import for drawdb.app (SQLite dialect) |
| `README.md` | This file |

**Removed (2026-12-07 cleanup):** duplicate JSON snapshots (`dk_bond_tracker_drawdb.json`, `drawdb_app_import.json`, `mcp_diagram_pure.json`, `mcp_export_backup.json`) and legacy `gui_screenshot*.png`. One live export only — no legacy copies.

## Open in DrawDB
1. Start MCP: `cd ~/tools/drawdb-mcp && node apps/backend/dist/main-http.js --port 3000 &`
2. GUI: `pnpm gui:dev` → http://localhost:5173
3. If canvas empty → Import → `mcp_export_live.json`

## SQL import (optional)
Upload `schema_drawdb_import.sql` (not schema.sql) · dialect SQLite · see prior AGY notes on quoted keywords.

## MCP-only rule (unchanged)
Edit only in DrawDB MCP/GUI → `export_diagram` → replace **`mcp_export_live.json`** (+ sql/dbml/manifest) → commit. Never hand-edit JSON as design.

## Title + legend
TITLE: `dk_bond_tracker · physical · 93c11i` · scrape notes: TEMP RAM 02:00 wipe · PERM bond_master+bonds · SC-PSRS.
