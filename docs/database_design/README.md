# Database Design — official sequence

```
overview → inputs → select → conceptual (DrawDB) → logical → physical → Liquibase scripts → apply → verify
```

| # | Step | Category | Status | Entry file |
|---|------|----------|--------|------------|
| 1 | overview | DESIGN | DONE | `design_overview.json` |
| 2 | inputs | DESIGN | DONE | `input_pack.json` · `access_patterns.json` · `business_rules.json` |
| 3 | select | DESIGN | DONE | `select.json` |
| 4 | conceptual (DrawDB) | DESIGN | DONE | `conceptual_erd.json` · `drawdb/mcp_export_live.json` |
| 5 | logical | DESIGN | DONE | `logical_schema.json` |
| 6 | physical | DESIGN | DONE | `physical_design.json` · `schema.sql` |
| 7 | Liquibase scripts | DESIGN | DONE | `liquibase/db.changelog-master.yaml` |
| 8 | apply | IMPLEMENTATION | NOT STARTED | see `liquibase/README.md` |
| 9 | verify | IMPLEMENTATION | design checks only | `validation_report.json` · `sign_off.json` |

**STATUS: DESIGN COMPLETE 2026-12-07** — single `bonds` + `watch_state` + `payment_ledger` (WATCH dual-audit). Next: backend/API.

SSOT: `schema.sql` (structure). DrawDB = visual. Liquibase = migration vehicle for step 8.

DEC-Q1 money ≥ 0 · DEC-Q2 ISIN uppercase.

## Path & naming mapping (SCHLOCK-STD 2026-12-05)
| Standard literal | This project | Why |
|---|---|---|
| `docs/db/er.mmd` | `conceptual_erd.json` + `drawdb/*.json` (DrawDB MCP) | DrawDB-only rule; mermaid not used |
| `docs/db/dictionary.md` | `logical_schema.json` → `data_dictionary` (93 rows) | born-JSON SSOT (Rule 17) |
| `db/migrate/V001__description.sql` | `migrations/0001_init.sql` + `liquibase/0001_init.yaml` | Flyway rejected; Liquibase chosen (`select.json`) |
| one DrawDB JSON | 1 canonical `mcp_export_live.json` (+ sql/dbml) | MCP-only replace-only copies (same canonical hash) |

Browse tool: **DBeaver** (live inspect). Migration tool: **Liquibase** only. Diagram tool: **DrawDB** only.
