# Liquibase changelog (official sequence step 7 — DESIGN)

## Files
| File | Role |
|------|------|
| `db.changelog-master.yaml` | Master entry — includes 0001_init |
| `0001_init.yaml` | **Apply path**: sqlFile → `../schema.sql` + set `user_version=1` |
| `0001_init_structured_ref.yaml` | Review aid: createTable per table (does not replace sqlFile CHECKs) |

## Why sqlFile for apply
`schema.sql` holds all CHECKs (DEC-Q1 money≥0, DEC-Q2 ISIN upper, enums).
Liquibase structured types alone would drop SQLite CHECK clauses.

## Step 8 apply (IMPLEMENTATION — not run yet)
```bash
cd docs/database_design/liquibase
liquibase --url=jdbc:sqlite:../../../data/bonds_design_check.db update   --changeLogFile=db.changelog-master.yaml
```
Run only after developer verifies official sequence steps 1-7.

## Step 9 verify (IMPLEMENTATION — after step 8)
`liquibase status` + sqlite `integrity_check` + AGY.

## LOCK.2 empty-database apply test (2026-12-05)
- Command: `liquibase --url=jdbc:sqlite:<empty-file> --changeLogFile=db.changelog-master.yaml update` with sqlite-jdbc classpath
- Result: SUCCESS — 2 changesets, 8 app tables, 12 indexes, integrity ok, bad ISIN rejected
- Evidence: `empty_db_apply_test.json`
- This is the **design-check** empty DB only. Production/app `data/bonds.db` apply remains **step 8 gated on developer GO**.
