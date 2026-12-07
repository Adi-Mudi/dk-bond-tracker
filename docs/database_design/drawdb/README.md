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


## WHICH IS CORRECT (sync truth)

| Surface | Role | Sync |
|---------|------|------|
| **`mcp_export_live.json`** | **CANONICAL** — only source of truth in git | Replace-only after MCP export |
| **http://localhost:5173** (drawdb-mcp GUI) | Synced **view** of local MCP `:3000` | Live with MCP while both run; hard-refresh if stale |
| **http://127.0.0.1:3000** MCP API | Authoritative **runtime** store (RAM) | Import/export here |
| **https://drawdb.app** (official cloud) | **SEPARATE product** — not linked to this repo | **No auto-sync** with local MCP or git |

**Why drawdb.app differs:** different account/canvas; may have been filled via SQL import (physical FKs only — **missing** logical `rel_bonds_master_isin`) or an older paste. Field sets can drift from `schema.sql`.

**Why localhost may show 2 rels instead of 3:** GUI must reconnect after MCP re-import — Ctrl+Shift+R, or canvas empty → Import `mcp_export_live.json`.

**Naming (frontend language):**
- `bonds` = **your list** (Watchlist `watching` + Portfolio `holding`) — canvas and schema both use `bonds`
- `bond_master` = **web scraping facts** per ISIN — canvas and schema both use `bond_master`
- Physical SQL names stay as in `schema.sql` (SSOT); comments/notes carry UI titles.

## Names synchronized (2026-12-07)
Conceptual + physical canvas + schema.sql all use the same 8 table names: bonds, payment_ledger, bond_master, financial_goals, notifications, alert_prefs, feedback_outbox, app_meta. Frontend meaning lives in table comments (watching/holding, web scraping).
