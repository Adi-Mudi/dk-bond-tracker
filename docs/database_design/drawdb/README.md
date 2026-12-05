# DrawDB design (official sequence step 4 conceptual — DESIGN)

## Open
1. Go to https://drawdb.app
2. **Import diagram** → `dk_bond_tracker_drawdb.json`
3. Or **Import SQL** → paste `../schema.sql`

## Source of truth
- Structural SSOT: `../schema.sql`
- This JSON is the DrawDB canvas import (same 8 tables / FKs).

## After visual check
- Export PNG/SVG from DrawDB for review board (optional).
- Do **not** treat DrawDB export as a new schema source — schema.sql + logical_schema remain SSOT.
