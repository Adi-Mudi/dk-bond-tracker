# Database Design — official sequence

```
overview → inputs → select → conceptual (DrawDB) → logical → physical → Liquibase scripts → apply → verify
```

| # | Step | Category | Status | Entry file |
|---|------|----------|--------|------------|
| 1 | overview | DESIGN | DONE | `design_overview.json` |
| 2 | inputs | DESIGN | DONE | `input_pack.json` · `access_patterns.json` · `business_rules.json` |
| 3 | select | DESIGN | DONE | `select.json` |
| 4 | conceptual (DrawDB) | DESIGN | DONE | `conceptual_erd.json` · `drawdb/dk_bond_tracker_drawdb.json` |
| 5 | logical | DESIGN | DONE | `logical_schema.json` |
| 6 | physical | DESIGN | DONE | `physical_design.json` · `schema.sql` |
| 7 | Liquibase scripts | DESIGN | DONE | `liquibase/db.changelog-master.yaml` |
| 8 | apply | IMPLEMENTATION | NOT STARTED | see `liquibase/README.md` |
| 9 | verify | IMPLEMENTATION | design checks only | `validation_report.json` · `sign_off.json` |

SSOT: `schema.sql` (structure). DrawDB = visual. Liquibase = migration vehicle for step 8.

DEC-Q1 money ≥ 0 · DEC-Q2 ISIN uppercase.
