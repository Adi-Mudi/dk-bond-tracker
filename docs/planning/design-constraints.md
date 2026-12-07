# Design Constraints (loader)

**SSOT:** root [`AGENTS.md`](../../AGENTS.md) + [`../design/governance.md`](../design/governance.md) + locked decisions in `docs/contracts/` and `docs/database_design/`.

| Constraint | Source |
|------------|--------|
| Stitch-only frontend design | AGENTS D17 |
| DrawDB MCP-only + single JSON export | AGENTS DrawDB rule |
| CSR layers + import-linter | internal_api_selection + .importlinter.ini |
| No export/share surfaces | SEC-P8 |
| Single schema lock / new NNNN migration | schema_lock.json |
| Born-JSON SSOT (Rule 17) | global rules |
