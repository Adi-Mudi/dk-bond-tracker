# Liquibase (sole migration tool — step 7)

Policy: see `../migrations/README.md` **v1.1.1** (2026-12-06).

## Files
| File | Role |
|------|------|
| `db.changelog-master.yaml` | Master — includes 0001_init.yaml |
| `0001_init.yaml` | **sqlFile → ../migrations/0001_init.sql (FROZEN)** + user_version=1 + busy_timeout + tag (F-MIG2-02) |
| `0001_init_structured_ref.yaml` | Review aid only (not apply path) |
| `liquibase.properties` | Tool config (F-MIG-01) |
| `lib/sqlite-jdbc-3.47.1.0.jar` | Pinned driver |
| `empty_db_apply_test.json` | LOCK.2 / scratch evidence (re-run on HEAD) |

## Immutability (F-MIG-02)
- Applied changesets are **never edited**.
- `schema.sql` is design authoring SSOT; **next change** = new `migrations/0002_*.sql` + include in master + update schema.sql in the **same PR** (plus DrawDB MCP re-export — F-MIG2-04/05).
- Editing `migrations/0001_init.sql` after apply → Liquibase checksum fail (intended).
- New changeset **ids** may be appended (busy_timeout, tag); existing ids stay frozen.

## New-changeset policy (F-MIG2-02, from 0002)
- `<preConditions onFail="HALT">` when the changeset assumes state.
- `context:` = `design-check` or `app-db`; `label:` = release (`v1`, `phase-c`).
- `tagDatabase` after each successful promote.
- `runInTransaction=false` only for steps SQLite cannot nest (none at v1).

## DATABASECHANGELOGLOCK runbook (F-MIG2-02)
See `../migrations/README.md` § DATABASECHANGELOGLOCK recovery — never `release-locks` while an apply is live.

## Commands
```bash
cd docs/database_design/liquibase
# validate
liquibase --changeLogFile=db.changelog-master.yaml --classpath=lib/sqlite-jdbc-3.47.1.0.jar validate
# empty scratch apply
liquibase --url=jdbc:sqlite:/tmp/scratch.db --changeLogFile=db.changelog-master.yaml \
  --classpath=lib/sqlite-jdbc-3.47.1.0.jar update
# dry-run SQL (CI + pre-prod review)
liquibase --url=jdbc:sqlite:/tmp/scratch.db --changeLogFile=db.changelog-master.yaml \
  --classpath=lib/sqlite-jdbc-3.47.1.0.jar update-sql
# status + integrity after apply
liquibase --url=jdbc:sqlite:/tmp/scratch.db --changeLogFile=db.changelog-master.yaml \
  --classpath=lib/sqlite-jdbc-3.47.1.0.jar status
# design-check rollback round-trip (not prod undo)
liquibase --url=jdbc:sqlite:/tmp/scratch.db --changeLogFile=db.changelog-master.yaml \
  --classpath=lib/sqlite-jdbc-3.47.1.0.jar rollbackCount 1
```

## Existing-install baseline (F-MIG-03)
See `../migrations/README.md` § Baseline bridge. Step 8 app-DB apply = developer GO only.

## CI
`.github/workflows/db-migrate.yml` runs validate + empty update + **update-sql** + **update→rollback→update** + constraint smoke + **migrations/*.sql lint** (F-MIG2-03).

## Step 9 verify (after any apply)
`liquibase status` + `PRAGMA integrity_check` + row counts + AGY.

## Version policy (F-OCDBD-02, 2026-12-06)
- Local/design-check: Liquibase CLI **5.0.4** (`/usr/bin/liquibase`)
- CI `db-migrate.yml`: Liquibase **4.29.2** zip pin (stable release asset)
- Both apply the same changelog format; **no functional drift** — changelog YAML is version-stable
- Prefer upgrading CI pin to 5.x when release asset is pinned in workflow; until then this dual pin is **intentional and documented**
