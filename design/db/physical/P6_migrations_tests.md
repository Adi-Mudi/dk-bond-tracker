# P6 — Migrations, seed data and tests (db-claude lane)

- Date: 2026-12-10 · Status: **COMPLETE except one dev-tool step (§6)**
- Method: evolutionary database design (versioned, forward-only migrations, as in Liquibase / Flyway practice) · Connolly & Begg Step 8 preparation (test the implementation).
- Result:
  - `db/` now **creates the real `bonds.db`**;
  - **56 tests pass**: `python3 -m unittest discover -s design/db/physical/tests -p "test_*.py"`;
  - the drift check is clean: `python3 tools/db-changelog/build_changelog.py --check`.

> **Where this belongs (checklist S8-8.6):** P6 was written while the physical layer was built, so it records the migration runner and changelog here. The Migrations subtab owns them now: the procedure is in `design/db/migration-plan.md`, `db/README.md` and ADR-0005, and is audited in checklist batch 9. This file stays as the build record; nothing in it is a second source.

## 1. One source, two ways to apply it
```
design sources (DrawDB physical_erd.json · P4_views.sql · gen_triggers.py · P5_pragmas.sql · seed list)
        │  tools/db-changelog/build_changelog.py  (generates; --check fails on any drift)
        ▼
db/on-device/  (Liquibase formatted SQL, version folders v001, v002 …)  ──►  design/db/schema.sql (readable snapshot)
        │                                         │
        ▼ phone                                   ▼ dev / CI
tools/db-changelog/migrate.py (PRAGMA user_version)     liquibase update (needs sqlite-jdbc, §6)
```
- The changelog is **generated, never hand-edited**. A test fails if it ever differs from what the design generates.
- **Liquibase is Java and does not run on Android**, so the phone runs the same SQL files through `migrate.py`. Liquibase is the tool for dev and CI; both apply identical statements.

## 2. Version 1 (`db/on-device/v001/`)

| File | Changesets | Content |
|---|---|---|
| `000_on_create_notx.sql` | 2 | `auto_vacuum = INCREMENTAL`, `application_id = 'DKBT'`; outside a transaction, brand-new file only |
| `010_tables.sql` | 41 | 17 STRICT tables + 24 indexes |
| `020_views.sql` | 2 | `v_bond_position`, `v_payment` |
| `030_triggers.sql` | 56 | all rule triggers (each its own changeset, `splitStatements:false`, because a trigger body contains `;`) |
| `040_seed_reference.sql` | 11 | the data websites |
| `090_version.sql` | 1 | `PRAGMA user_version = 1` |
| `connection_pragmas.sql` | — | the every-connection settings from P5 (run by the engine, not a migration) |

**Seed: the 11 data websites**, from the contract vendor table. Priority follows AF-06 (NSDL → RBI → NSE → BSE), then:

| Rank | Code | Website |
|---|---|---|
| 1 | nsdl | nsdl.com |
| 2 | rbi | rbi.org.in |
| 3 | nse | nseindia.com |
| 4 | bse | bseindia.com |
| 5 | cdsl | cdslindia.com |
| 6 | crisil | crisilratings.com |
| 7 | icra | icra.in |
| 8 | care | careratings.com |
| 9 | indiaRatings | indiaratings.co.in |
| 10 | acuite | connect.acuite.in |
| 11 | sebi | sebi.gov.in |

The ids are fixed, valid 26-character ULID-style values, so every install has the same reference rows.

**Not seeded on purpose:** the `app_settings` and `update_check` rows. Their `install_key` must be a fresh ULID **per install**, so the engine creates them on first start, and the P1 defaults fill in every setting.

## 3. Phone runner rules (`tools/db-changelog/migrate.py`, standard library only)
1. Refuse SQLite older than 3.37 (P0).
2. A brand-new empty file gets the on-create settings first.
3. Refuse a file whose `application_id` is not 'DKBT' ("not a DK Bond Tracker database").
4. Refuse a file whose `user_version` is newer than the app ("update the app"). It never downgrades.
5. Apply each pending version in **one transaction** (`BEGIN IMMEDIATE … COMMIT`). Any error rolls the whole version back, and the file stays at its previous version.
6. Then apply the every-connection settings and run the startup checks (`quick_check`, `foreign_key_check`).
7. A refused or failed file is always closed. A test found it was being left open, and that is fixed.
8. No Liquibase tables are created on the phone.

**How future changes work:** a released version folder is never edited. A schema change adds `v002/`, then `v003/`, and so on. Phones upgrade in order on the next start, and each step is atomic.

## 4. Tests (56, all pass, zero warnings)
Every test file now builds its database **through the real migration**, so the tests check exactly what the phone gets.

| File | Tests | Covers |
|---|---|---|
| `test_p2_rules.py` | 33 | every L4 rule, good and bad data |
| `test_p3_indexes.py` | 5 | the screens' query plans use the intended indexes |
| `test_p4_views.py` | 8 | lifecycle state, payment math (front-end numbers), read-only, no `now` |
| `test_p5_storage.py` | 5 | real file: settings, hardened schema, no-trace Remove, backup hash, refused restores |
| `test_p6_migrations.py` | 5 | fresh install (17 / 2 / 24 / 56, 11 sources, all settings), reopen is idempotent, foreign and newer files refused, **a failed upgrade rolls back**, changelog = design (drift guard) |

## 5. Files added in P6
- `db/README.md`
- `db/on-device/db.changelog-master.yaml`
- `db/on-device/connection_pragmas.sql`
- `db/on-device/v001/` (6 SQL files)
- `tools/db-changelog/build_changelog.py`
- `tools/db-changelog/migrate.py`
- `design/db/schema.sql` (generated snapshot)
- `design/db/physical/tests/test_p6_migrations.py`

## 6. Remaining dev-tool step
**Run Liquibase itself once against a test file.** Liquibase 5.0.4 is installed, but it has no SQLite driver. The `sqlite-jdbc` jar (open source, Apache-2.0, from Maven Central) has to be downloaded. P0 recorded that I would ask before downloading anything. With the jar, the check is:

```
liquibase update --changelog-file=db/on-device/db.changelog-master.yaml --url=jdbc:sqlite:/tmp/lb_test.db
```

Then compare the resulting schema with the one `migrate.py` creates. The phone path does not depend on this step.

## 7. P7 update (dual audit)
- **v002 path fixed.**
  - As soon as a `v002/` folder exists, v001 is frozen (never regenerated).
  - The master lists every version folder.
  - `--check` now also proves that all versions, migrated, give exactly the schema the design builds.
- **Runner hardened:**
  - busy_timeout first;
  - clear error for a damaged file;
  - user_version and links checked **before** COMMIT (rollback otherwise);
  - `*_notx.sql` only in v001.
- 58 triggers. **73 tests pass at P7 (98 on 2026-12-11).** Details: `P7_review_freeze.md`.

Next: **freeze** (developer approval).
