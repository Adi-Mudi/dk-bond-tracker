# P0 — Physical design entry gate (db-claude lane)

- Date: 2026-12-10 · Status: **CLOSED** (no open developer question; one build-time check recorded in §8)
- Input: logical v0.5.0 (tag `v0.5.0-db-claude-logical`, 17 tables, 177 columns) · requirements v1.4 (DBC-01..41).
- Method: Connolly & Begg Step 3 entry ("translate the logical model for the target DBMS"). SQLite documentation: datatypes, STRICT tables, foreign keys, PRAGMAs, generated columns.
- Purpose: fix the target engine, type mapping, naming and delivery path **before** P1 builds a single table, so physical work never builds on a guess. This is the same idea as the L0 gate.

## 1. Target platform (facts found)

| Item | Fact | Source |
|---|---|---|
| App shape | Flutter Android app ↔ local Python engine over HTTP loopback (`127.0.0.1:5000`); the engine owns the database | AGENTS.md IF-P1, `contracts/api_style_selection.json` |
| Engine language | Python 3.13 (`.python-version`); dev machine runs 3.14.4 | repo |
| Database | SQLite through Python's built-in `sqlite3` module; one database file on the phone; single user | `contracts/stage_selection.json` ("build: ledger+engine+goals+SQLite") |
| Database access | Only the repository layer talks to SQLite | `contracts/layer_contract.json` 3.1 |
| SQLite on dev | 3.46.1 | `python3 -c "import sqlite3; print(sqlite3.sqlite_version)"` |
| Migration tool | Liquibase 5.0.4 installed (`/opt/liquibase`, Java 25). **No SQLite JDBC driver bundled**, so it is added at P6 | `liquibase --version` |
| Checker | `check_levels.py physical <file> --against logical_erd.json --technical created_at,updated_at`; SQLite types per domain in `tools/drawdb/engine-types.json` | tools |

## 2. Minimum SQLite version: 3.37.0

| Feature used | Needs | Why we use it |
|---|---|---|
| **STRICT tables** | 3.37 | SQLite normally accepts any value in any column; STRICT refuses wrong types (industry practice for new SQLite schemas) |
| Generated columns | 3.31 | `issuer_company.normalised_name` is calculated from the name and can never disagree with it (L3/L6) |
| `RETURNING` | 3.35 | Insert-and-read in one statement (ULID rows) |
| Partial indexes, triggers, CHECK, foreign keys | long available | L4 rules |

Rule: at startup the engine checks `sqlite3.sqlite_version >= 3.37.0` and refuses to open the database otherwise (fail fast, clear error).

## 3. Type mapping (logical domain → SQLite STRICT type)

STRICT tables allow only INTEGER, REAL, TEXT, BLOB and ANY. The project checker's SQLite list allows, per domain, only the types below.

| Logical domain | SQLite type | Stored as | Guard (CHECK) |
|---|---|---|---|
| identifier (ULID) | TEXT | 26-char ULID | `length(x) = 26` |
| code | TEXT | contract enum value, camelCase | `x IN (...)` (P2) |
| text | TEXT | UTF-8 | `length(x) <= n` where the logical size matters |
| amount (`_minor`) | INTEGER | whole paise (₹100.09 = 10009) | `x >= 0` |
| decimal (`_percent`) | INTEGER | percent × 10,000 (9.1250% = 91250) | `x BETWEEN 0 AND 1000000` |
| count | INTEGER | whole number | ranges from L4 §2 |
| date (`_on`) | TEXT | `YYYY-MM-DD` | `x IS date(x)` (NULL-safe; refuses 2026-13-40, 2026-02-30, 10-12-2026) |
| month (`payout_month`) | TEXT | `YYYY-MM` | `x IS strftime('%Y-%m', x \|\| '-01')` |
| instant (`_at`) | INTEGER | Unix epoch **milliseconds, UTC** | `x > 0` |
| boolean (`is_`/`has_`) | INTEGER | 0 / 1 | `x IN (0,1)` |
| document (`field_sources`) | TEXT | JSON | `json_valid(x)` |

Notes:
- **REAL is never used**, so money and percents are exact (C1 ruling).
- **Instants as INTEGER epoch ms.** The checker does not allow TEXT for instants, and integers sort and compare exactly (midnight clear, retention, cooldown). The engine converts to and from the contract's RFC 3339 `DateTimeUtc` strings, so the API does not change.
- Dates stay TEXT `YYYY-MM-DD`, which is ISO 8601 and sorts correctly. The front end displays DD-MM-YYYY.

**Tested on SQLite 3.46.1 (2026-12-10):**
- STRICT refused text in an INTEGER column.
- The generated normalised name produced `TATACAPITAL`.
- `RETURNING` works.
- The first date guard `x = date(x)` wrongly **accepted** `2026-13-40`, because an invalid date gives NULL and a NULL CHECK passes. The NULL-safe `IS` form refused every bad date and month.

**Rule for all CHECKs:** use NULL-safe comparisons (`IS`, or `x IS NULL OR …`) so an invalid value can never slip through as NULL.

## 4. Naming (physical)

| Object | Pattern | Example |
|---|---|---|
| Table / column | same as logical (snake_case, singular) | `bond_position.planned_quantity` |
| Primary key | `pk_<table>` | `pk_holding` |
| Unique | `uq_<table>_<n>` (kept from logical) | `uq_change_log_1` |
| Foreign key | `fk_<child>_<parent>` | `fk_holding_bond_position` |
| Check | `ck_<table>_<rule>` | `ck_monthly_payment_b8_regular` |
| Index | `ix_<table>_<columns>` | `ix_bond_position_bond_instrument_id` |
| Trigger | `tr_<table>_<when>_<rule>` | `tr_bond_position_bi_b1_one_active` |

Every CHECK or trigger carries the rule id (B1–B16 / DBC-xx) in its name, so an error message points back to the requirement.

## 5. Technical columns

- `created_at` / `updated_at` (INTEGER epoch ms, NOT NULL) on every table whose rows can change. They serve the contract's `updatedAt` (L6).
- Append-only history tables keep their own single timestamp: `instrument_change.changed_at`, `change_log.logged_at`, `source_snapshot.fetched_at`.
- `updated_at` is set by an AFTER UPDATE trigger, so the code can never forget it.
- The exact table list is fixed in P1. They are passed to the checker as `--technical created_at,updated_at`.

## 6. Connection settings (fixed now, detailed in P5)

`PRAGMA foreign_keys = ON` on **every** connection (SQLite's default is OFF) · `journal_mode = WAL` · `synchronous = NORMAL` · `busy_timeout = 5000`.

## 7. Where things live and how the schema reaches the phone

| Artifact | Home | Role |
|---|---|---|
| Physical ERD | DrawDB MCP → snapshot `design/db/erd/physical_erd.json` (database = sqlite) | design, checked by `check_levels.py physical` |
| Stage records | `design/db/physical/P0..P7_*.md` | decisions |
| **Schema SSOT** | Liquibase changelog in `db/changelog/` (formatted SQL, one changeset per change) | the authority (AGENTS.md: "db/ Liquibase") |
| Readable snapshot | `design/db/schema.sql`, generated from Liquibase (`update-sql`), never hand-edited | review / audit |
| On the phone | Liquibase is Java and does not run on Android. The engine applies the **same generated SQL**, versioned by `PRAGMA user_version`, in one transaction per version | migration runner (P6) |

## 8. Recorded checks (not developer questions)

| # | Item | When |
|---|---|---|
| K1 | The Android Python runtime is not pinned in the repo yet, so its bundled SQLite version is unknown. The startup check (§2) protects us; verify ≥ 3.37 on the first Android build. | first Android build |
| K2 | Liquibase needs the `sqlite-jdbc` driver jar (open source, Apache-2.0). Downloading it is an outside action, so I'll ask before fetching it. | P6 |

## 9. Exit criteria
- [x] Logical model frozen and tagged (v0.5.0).
- [x] Target engine, minimum version and feature list fixed (§1–2).
- [x] Type mapping fixed and consistent with the checker (§3).
- [x] Naming, technical columns, connection settings fixed (§4–6).
- [x] Schema home and delivery path fixed (§7).

When all boxes are ticked, P1 (base tables) starts.
