# db/ — DK Bond Tracker database (Liquibase changelog + phone migration runner)

This folder **creates the real `bonds.db`**. Everything in `db/on-device/` is **generated** from the design in `design/db/` — never edit it by hand.

| Path | What it is |
|---|---|
| `on-device/db.changelog-master.yaml` | Liquibase master changelog (includes each version's files in order) |
| `on-device/v001/000_on_create_notx.sql` | create-time settings: `auto_vacuum`, `application_id` (outside a transaction) |
| `on-device/v001/010_tables.sql` | 17 STRICT tables + 24 indexes (from `design/db/erd/physical_erd.json`) |
| `on-device/v001/020_views.sql` | `v_bond_position`, `v_payment` (from `design/db/physical/P4_views.sql`) |
| `on-device/v001/030_triggers.sql` | 62 rule triggers (from `tools/db-physical/gen_triggers.py`) |
| `on-device/v001/040_seed_reference.sql` | the first 11 data websites (reference rows) |
| `on-device/v001/090_version.sql` | `PRAGMA user_version = 1` |
| `on-device/v002/` | version 2 (CR-024): payment cycles `halfYearly` and `atMaturity`, the website NSDL India Bond Info, the new merge order |
| `on-device/v003/` | version 3 (CR-031): the table `instrument_rating` (every rating sentence of every website: 2 new triggers, 64 in all), the marks for unrated and no end date, own values, `broker_key`, the view `v_bond_fact`; rebuilds `bond_instrument`; four delete triggers refuse only while the bond is in use (CR-041) |
| `on-device/v004/` | version 4 (CR-045): the order of the Watchlist the owner chose, and whether a website calls a bond a deep discount bond; three columns are added, nothing is rebuilt |
| `on-device/v005/` | version 5 (CR-046): when the owner last opened the Details of a bond, so that a newer change of a website shows as new; one column is added, nothing is rebuilt |
| `on-device/v006/` | version 6 (CR-047): the table `saved_answer`, the answers of the writes of the last 24 hours, so that a repeat saves nothing twice; one table is added, nothing is rebuilt |
| `on-device/v007/` | version 7 (CR-049): the table `failed_job`, the Sync and the readings of trading days that were given up; one table is added, nothing is rebuilt |
| `on-device/v008/` | version 8 (CR-080): whether the first payout after the purchase went to the seller; one column is added and the triggers B7 and B17 are made new (after an early exit the month of the exit day is the border), nothing is rebuilt; and, from CR-081, three columns for a pause of the app lock in `app_settings`, without a value |
| `on-device/connection_pragmas.sql` | settings the engine runs on **every** connection (from P5) |
| `../tools/db-changelog/build_changelog.py` | regenerates all of the above + `design/db/schema.sql`; `--check` fails on drift |
| `../tools/db-changelog/migrate.py` | **phone-side runner**: applies the same SQL by `PRAGMA user_version`, one transaction per version |

## How a change is made
1. Change the design (DrawDB MCP → `design/db/erd/physical_erd.json`, or the P2/P4/P5 sources).
2. **Before the first release:** run `python3 tools/db-changelog/build_changelog.py`; it regenerates v001.
   **After the first release:** add a new folder `vNNN/` with hand-written incremental SQL (copy the statements the design generates; see `design/db/schema.sql`). End it with `PRAGMA user_version = NNN;`, then run the tool. v001 and older folders are frozen and never touched again. No `*_notx.sql` after v001.
3. `python3 tools/db-changelog/build_changelog.py --check` must say `drift: none`. It proves that all versions, migrated, equal what the design builds.
4. Run the tests: `python3 -m unittest discover -s tests/integration`.

## Two ways the same SQL is applied
- **Phone (Android):** `migrate.open_db(path)`. Liquibase is Java and does not run on Android.
- **Dev / CI:** `liquibase update --changelog-file=db/on-device/db.changelog-master.yaml --url=jdbc:sqlite:<file>`. This needs the `sqlite-jdbc` driver jar.

Not seeded on purpose: the `app_settings` and `update_check` rows. Their `install_key` must be a fresh ULID **per install**, so the engine creates them on first start, with the P1 defaults.
