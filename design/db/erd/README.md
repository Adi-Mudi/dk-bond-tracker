# Database ERD Level Map (`design/db/erd/`)

> [!IMPORTANT]
> Do **not** open `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` when reviewing the Stage 2 Conceptual model. That working checkpoint carries **typed/logical** fields (`STRING`, `MONEY`, `INTEGER`, enum types, PK/NN flags, `"database": "postgresql"`) and serves only as the **Stage 3 Logical seed**. Load [`conceptual_erd.json`](./conceptual_erd.json) (**`FROZEN v1.0.0` baseline**, record: [`../conceptual/FREEZE-v1.0.0.json`](../conceptual/FREEZE-v1.0.0.json)) for Conceptual review, and do **not** edit it in place.

## Level Separation Map (DAMA-DMBOK2)

| Stage / Level | Artifact Path | Status | What Belongs Here | What Is Forbidden Here |
| --- | --- | --- | --- | --- |
| **Stage 2 — Conceptual (CDM)** | `design/db/erd/conceptual_erd.json` (plus companion [`../conceptual/entities.md`](../conceptual/entities.md) & freeze [`../conceptual/FREEZE-v1.0.0.json`](../conceptual/FREEZE-v1.0.0.json)) | **FROZEN v1.0.0 (Baseline)** (`27/27` purity checks pass; no in-place edits) | `11` entities, `146` non-derived attribute names only, `5` active-verb relationships (`generates`, `records`, `raises`, `holds`, `describes`) with cardinality/optionality, `2` subject areas | Data types, field sizes, PK/UQ/NN flags, defaults, CHECK constraints, indexes, FK delete rules, database engine keys, derived attributes (`0` allowed) |
| **Working Checkpoint Seed (Mixed / Logical-Typed)** | `.IDE_Plans/db_stage2_erd/checkpoint_20261209_stage2_erd.json` (`v1.0.0`) | **Logical Seed** (superseded for Conceptual; seed for Stage 3 Logical) | `154` attributes (incl. `8` derived), typed domains (`STRING`, `MONEY`, `INTEGER`, `ENUM`), `22` enums, PK/NN flags, `"database": "postgresql"` header | Treating this file as the Stage 2 Conceptual deliverable in DrawDB GUI |
| **Stage 3 — Logical (LDM)** | `design/db/erd/logical_erd.json` | **Upcoming** (blocked on Stage 2 sign-off + open rulings `Q-SYNC-1..OP-6`) | Normalized tables, PKs, FKs, ON DELETE/UPDATE rules, unique constraints (`(isin, broker)` active), domain/type hints & nullability (incl. dictionary `154` attrs) | SQLite physical storage engine specifics (`PRAGMA`, storage indexes, DDL/Liquibase syntax) |
| **Stage 4 — Physical (PDM) & Migrations** | `design/db/erd/physical_erd.json` + `db/changelog/*.sql` | **Future** (after Stage 3 gate) | SQLite engine types, physical indexes, CHECK/trigger SQL, numbered Liquibase formatted SQL changesets | Conceptual exploration without upstream Inputs/Conceptual/Logical updates |

## Review & Export Rules

- **DrawDB GUI Inspection**: Always import `design/db/erd/conceptual_erd.json` (**`FROZEN v1.0.0` baseline**) when reviewing Stage 2 Conceptual (`0` typed / `0` keyed / `0` commented attributes). Do **not** edit `conceptual_erd.json` in place — any change requires a `v1.0.1+` baseline per [`../conceptual/FREEZE-v1.0.0.json`](../conceptual/FREEZE-v1.0.0.json).
- **Visual Exports**: Reviewers read exported `.svg` files placed directly under `design/db/erd/` (pending SVG export per Overview `2.1`). Do not commit PNG/HTML/PDF screenshots under `design/db/`.
- **Dictionary Pairing**: [`../dictionary.md`](../dictionary.md) documents all `154` checkpoint attributes (`11` entities, `22` enum domains) with logical type hints (`identifier`, `code`, `text`, `amount`, `number`, `date`, `datetime`, `flag`, `map`) and zero physical engine types.
