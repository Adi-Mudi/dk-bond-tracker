# DK Bond Tracker — database design journey (db-claude lane)

This is the full record of every stage completed so far: what each stage is, what was done, what was decided and what came out of it.

- Worktree: `01_excel_dashboard-db-claude` · branch `db-claude` (cut from `feat`).
- Everything stays in this worktree. Merging into the global PRD or the main line happens only after the **whole** database design (conceptual + logical + physical) is complete, and only with developer approval (ruling 2026-12-10).
- Standards followed:
  - DAMA-DMBOK2 ch. 5 (data modelling);
  - Elmasri & Navathe database life cycle (Requirements → Conceptual → Logical → Physical → Implementation);
  - Connolly & Begg methodology (Step 1 conceptual, Step 2 logical);
  - crow's-foot ERD;
  - ISO/IEC 11179-5 naming.
- Tool: DrawDB MCP. It is the live design, and the local JSON files are exported snapshots. Project checker: `tools/drawdb/check_levels.py`.

| Stage | Final version | Freeze tag |
|---|---|---|
| Conceptual | v0.2.5 (frozen baseline v0.2.3) | `v0.2.3-db-claude-conceptual` |
| Logical | v0.6.1 (17 tables, 205 columns; frozen baseline v0.5.0) | `v0.5.0-db-claude-logical` |
| Requirements | v1.6 approved (48: DBC-01..44 + H1..H4) | (same commit) |
| Physical | v0.5.1 — complete, freeze approved 2026-12-10 | `v0.5.1-db-claude-physical` |

(Updated 2026-12-11; the stage history below keeps the versions as they were at each stage.)

---

# PART 1 — CONCEPTUAL DESIGN

**Purpose:** describe the business in business words. Which "things" exist, how they relate, and which rules always hold. No tables, columns or types yet.

## C1. Outline (the starting skeleton)
- Read the app idea from the developer:
  - enter an ISIN, then fetch its details from 11 websites;
  - save it to the Watchlist, with an optional goal;
  - move it to the Portfolio with purchase details;
  - a holding can never be deleted;
  - monthly payments, filters, a midnight job, and no editing once entered.
- Checked it against the locked front-end and the signed contract v0.2.9.
- Produced a first list of things (entities) and how they connect.

## C2. Full conceptual model (first full version)
Each entity got a name, a purpose, an identity ("one per …"), business attributes, and relationships with verbs read both ways ("Holding *is paid by* Monthly Payment / Monthly Payment *pays* Holding").

## C3. Upgrade to industry standard (v0.2.0)
The developer chose "upgrade" over a custom style. Changes:
- **Business entities only.** System things (fetch runs, settings, update checks, feedback outbox) moved out to the Logical stage.
- **Supertype / subtype:** Bond Position is the parent of Watchlist Entry (considering) and Holding (bought). The same bond goes through both phases.
- **Glossary** (`conceptual/glossary.json`, now 30 terms): every box name is a defined business term.
- **Data categories** (DAMA): reference, master, transaction, history, foundation.
- **Many-to-many** (Bond Instrument ↔ Data Source) kept as a note and resolved later in Logical.
- **Checker rule:** each box has exactly one identity line plus link lines.

## C4. Developer clarifications (v0.2.1 — commit `43cb261e`, tag `v0.2.1-db-claude-draft`)
- **Bond Instrument is permanent.** Only the raw scraped data is cleared at midnight. Changed 2026-12-26 (DBC-32, CR-041): it stays while the owner keeps the bond.
- **Payment reminders link to the Holding.**
- **Broker is an attribute** (free text), not a separate entity.

## C5. Contents of the conceptual model
| Part | Content |
|---|---|
| Data requirements | DR-01..DR-12 (fetch, save, remove, midnight clear, move, permanent holding, fill-once, monthly payment, filters, change alerts, device data) |
| Subject areas | A · Bond reference (written only by the fetcher) · B · Investor positions (written by the user through rules) · C · Notifications |
| Entities (11) | Data Source, Issuer Company, Bond Instrument, Instrument Change, Goal, Bond Position, Watchlist Entry, Holding, Monthly Payment, Change Log, Alert |
| Relationships | 11, each with cardinality and two-way verbs |
| Business rules | BR1–BR14 (one active ISIN per company, human-only remove, one-way move, permanent holding, fill-once, one payment per month, read-only fetched facts, company limit, money in paise, source priority, manual fetch, midnight job, expiry coming soon) |
| Lifecycles | Watchlist Entry: watching → moved, or deleted by the human · Holding: active → ended by maturity or early exit |
| Traceability | every entity mapped to the signed contract schemas |

## C6. L0 rulings fed back (v0.2.2 — commit `d17d469a`)
The L0 gate (see Part 2) answered the open conceptual questions. The model was updated: BR2 became one active ISIN per **company** (Issuer Company added), the assumptions were resolved, and the company limit and money rules were added.

## C7. Audit clean-up (v0.2.3 — commit `8810845d`)
The L6 dual audit found old text that contradicted later rulings. Fixed:
- "removed entries keep their history" now reads "no trace";
- "midnight expires the watchlist" now reads "midnight only clears raw data";
- "one per ISIN + broker" now reads "one active ISIN per company";
- duplicate BR numbers renumbered;
- attribute placement corrected (issuer type, expected yield);
- severity casing matches the contract.

No entity or relationship changed. Checker: **0 errors**.

---

# PART 2 — LOGICAL DESIGN (L0 → L6)

**Purpose:** turn the business model into exact tables, columns, keys, links and rules. It stays engine-neutral (generic types); SQLite details wait for Physical.

## L0. Entry gate — close every open question first (`logical/L0_entry_gate.md`)
**Why:** logical work must never build on a guess.

| Item | Decision |
|---|---|
| D1 one active what? | **One active ISIN per company** (not per ISIN + broker). Any other ISIN of an active company is blocked with the existing duplicate error (AF-04). |
| D2 re-buy same ISIN | **On hold / coming soon** (DBC-H1). MVP: one purchase per position. |
| D2b company limit | Default **₹1,00,000 per company + fixed ₹5,000** (broker charges). Above it, Move is blocked until the user acknowledges an override for **that one company only**. The override never carries over and is logged. No monthly limit. |
| D3 expiry / pinning | **No automatic deletion in MVP.** Only the human deletes. Approval-based expiry is coming soon (DBC-H2). |
| D4 payments | Schedule rows are generated at Move; the user records each credit once. |
| D5 raw data | Bond Instrument is permanent; the raw per-source data is kept **one day** with a fixed field set, then cleared at midnight. No alert for the clear. Fetching is **fully manual** (auto-fetch coming soon). Changed 2026-12-26 (DBC-32, CR-041): a bond stays while the owner keeps it. |
| C1 money | Integer **paise** (`_minor`). Typed amounts are stored exactly (₹100.09 = 10009); calculated amounts are rounded once (half-up). |
| C2 ids | ULID text ids (26 chars), time-sortable; ISIN is the natural key. |
| C3 dates | Stored as `YYYY-MM-DD`, displayed as DD-MM-YYYY; payout month `YYYY-MM`; timestamps in UTC. |
| C4 ISIN | 12 chars, uppercase, contract pattern. |
| C5 value lists | Exactly the signed contract enums and glossary. |
| C6 engine | Logical stays engine-neutral; SQLite only in Physical. The Python engine calculates; the database stores. |
| C7 naming | snake_case, singular tables, `<table>_id` foreign keys, `is_`/`has_` booleans. |
| P1 audit timing | Conceptual + logical audited **together** at L6. |

Output: the gate was CLOSED, and the requirements document `db_claude_core_rules_psrs_20261209.json` was created.

## L1. Outline — which tables exist (v0.1.0, commit `d17d469a`)
- Every conceptual entity became a table: **11 business tables**.
- The 6 system tables deferred from conceptual were added: `source_snapshot` (which resolves the Bond ↔ Data Source many-to-many), `fetch_run`, `job_run`, `app_settings`, `feedback_outbox`, `update_check`.
- **Total: 17 tables**, grouped in 4 areas: A Bond reference · B Investor positions · C Notifications · D System.
- Checker `--against conceptual`: every conceptual box has a table.

## L2. Columns, keys and links (v0.2.0, commit `a219dfaf`)
- **177 columns.** Each has:
  - a generic type;
  - a domain comment (identifier, code, text, amount, decimal, count, date, instant, boolean…);
  - required or optional set;
  - the contract field it serves.
- **Keys:**
  - ULID primary key;
  - business keys UNIQUE (ISIN, issuer code, source code, holding + month, and others);
  - subtypes share the parent key (`bond_position_id`).
- **14 relationships** with cardinality. All are Restrict except `source_snapshot` → `fetch_run` (Cascade).
- Percents became exact decimals with 4 places (checker rule: no names ending in a digit).
- Layout fixed in DrawDB (no overlapping boxes).

## L3. Normalisation — remove repeats and stored calculations (v0.3.0, commit `56bb1f69`, `logical/L3_normalisation.md`)
- Checked 1NF, 2NF, 3NF and BCNF table by table.
- Every finding was first checked against the front-end Payment Edit design (PF-E1..E7).

| # | Finding | Result |
|---|---|---|
| F1 | Payment stored expected and calculated amounts | Now stores only what the user **confirms**: received, payment type, TDS, principal. Gross and interest are calculated. 4 columns removed. |
| F2 | TDS on/off flag duplicated the TDS amount | Removed (TDS > 0 means on) |
| F3 | Expected interest per holding was stored | Removed. Calculated from **official scraped facts** × quantity, as a hint only. |
| F4 | Holding status was stored | Removed. Calculated at read time, as legacy `status.py` did. |
| F5 | Alert severity looked derivable | **Withdrawn, kept.** An alert is a historical event, so its severity is kept as it was. |

Result: **177 → 171 columns**, 3NF/BCNF. Locked by the developer. Requirements v1.1 (DBC-25..33).

## L4. Integrity rules — what the database must refuse (commits `6f8dc078`, `03352005`, `logical/L4_integrity_rules.md`)
Every rule is enforced **twice**:
- the **ENGINE** shows the friendly error;
- the **DATABASE** refuses bad data even if the code has a bug (constraint or trigger in Physical).

| Part | Content |
|---|---|
| Required data | NOT NULL set column by column; a failed fetch never blocks Save |
| Allowed values | ISIN pattern, month format, money ≥ 0, credit day 1–31, quantity ≥ 1, contract enums, internal lists in camelCase |
| Keys | business keys, single-row settings tables |
| Links | 13 Restrict + 1 Cascade |
| Business rules B1–B16 | B1 one active ISIN per company · B2 company limit · B3 one purchase · B4 one-way Move · B5 holding permanent · B6 human-only Remove, no trace · B7 fill-once · B8 two payment sets (regular / early exit) · B9 one payment per month · B10 official facts read-only · B11 history append-only · B12 raw data one day · B13 override pair · B14 alert targets, one reminder per month · B15 final exit counts only when recorded · B16 early exit clean-up |
| Transactions | Save, Move, Record payment, Remove, Fetch merge, Midnight clear — each all-or-nothing |

Developer decisions:
- **DBC-03:** company detection uses two mechanisms, the ISIN issuer code (e.g. 601U) and the normalised name.
- **DBC-02:** a company is freed only by a recorded maturity redemption / early exit, or by a human Remove.
- **DBC-22:** Remove leaves no trace.

## L5. Validation — test the model against every screen action (commits `eff81125`, `8e70f1ac`, `logical/L5_validation.md`)
- All **50 operations** of the signed contract checked field by field: every field sent has a column, and every field returned is stored or calculated.
- **CRUD matrix:** every table has a creator, updater and deleter. There are no orphan tables.

| Found | Fix |
|---|---|
| G1 | Official interest credit day added to the bond facts; the Move-form credit day is optional |
| G2 | Planned Quantity added |
| G3 | Target Invested made optional |
| G4 | "Clear all alerts" cleared-at time added |
| R1 | Final exit counts only when recorded |
| R2 | Early exit deletes later unpaid schedule rows |

Result: v0.4.0, **175 columns**. Requirements v1.3 (DBC-34..38) plus 4 contract notes.

## L6. Review and dual audit (commits `cfbd0fee`, `8810845d`, `logical/L6_audit/`)
- One identical read-only brief went to **AGY** (Gemini) and **OpenCode** (MiMo).
- Both returned FAIL with **no blockers**. AGY had 15 findings and OpenCode 24.
- **Fixed (one audit round, per rule Q11):**
  - the history-log key now includes the field name;
  - payments split into two sets;
  - the midnight clear keeps the fetch-run log;
  - rating mismatch is stored;
  - the normalised company name is stored;
  - one reminder per holding, month and type;
  - the fill-once list is complete;
  - "removed" dropped from the log types;
  - a failed fetch never blocks Save (AF-02, WL-X5), so company name and broker are optional;
  - credit-day fallback;
  - document clean-up.
- **Rejected:** deleting *earlier* unpaid months on early exit, because they are real missed payments.
- **Recorded for Physical:** `created_at` / `updated_at` technical columns on every mutable table.
- Result: **v0.5.0, 17 tables, 177 columns, checker 0 errors**. Requirements v1.4 (DBC-39..41).

---

# PART 3 — PHYSICAL (SQLite), P0–P7

| Stage | What was done | Commit · record |
|---|---|---|
| P0 Entry gate | SQLite ≥ 3.37 STRICT; type mapping (no REAL; paise and percent × 10,000 as INTEGER); naming; technical columns; Liquibase + phone runner decided | `9a60f50f`, `860983c0` · `physical/P0_entry_gate.md` |
| P1 Base tables | 17 STRICT tables, 205 columns, keys, foreign-key indexes, defaults | `759ad087` · `P1_base_tables.md` |
| P2 Rules | a CHECK on 204 of 205 columns, anchored table rules (B8/B13/B14), generated `normalised_name`, triggers for B1–B16 | `bf3d30cc` · `P2_constraints_triggers.md` |
| P3 Indexes | measured on 30k payments: 3 indexes kept (one partial), 1 rejected because it made a screen slower | `2a4f9c23` · `P3_indexes.md` |
| P4 Derived data | every calculated value placed; views `v_bond_position`, `v_payment`; the "today" rule; no denormalisation | `bb88d837` · `P4_derived_data_views.md` |
| P5 Storage & security | private file, secure delete, WAL, hardening, app marker, encrypted Drive backup spec; 12.2 MB at heavy use | `632af76b` · `P5_storage_security.md` |
| P6 Migrations & tests | `db/` Liquibase changelog v001 generated from the design; phone runner `migrate.py`; 11 data sources seeded | `6b3fec26` · `P6_migrations_tests.md` |
| P7 Review & audit | dual audit (both FAIL, no blocker); all real findings fixed; physical ERD v0.5.1; 58 triggers; **73 tests pass** | `b6c45dd5`, `6a0cbc20` + fix commit · `P7_review_freeze.md` |

The developer approved the freeze on 2026-12-10 (tag `v0.5.1-db-claude-physical`, `design/db/gates.md`). Later checklist work added tests (98 on 2026-12-11).

# PART 4 — Stage reviews and the checklist audit

| Stage exit | Review | Reviewers | When |
|---|---|---|---|
| Inputs (L0 gate) | walkthrough of every input with the owner; D1–D5, C1–C7 closed | Developer + db-claude | 2026-12-09 |
| Inputs baseline v1.0 | checklist batch 1 dual audit → fixes → re-audit | AGY + OpenCode | 2026-12-10 |
| Conceptual | L6 dual audit (conceptual in scope) | AGY + OpenCode | 2026-12-10 |
| Logical | L6 dual audit | AGY + OpenCode | 2026-12-10 |
| Physical + Migrations | P7 dual audit (`db/` in scope) | AGY + OpenCode | 2026-12-10 |
| Full checklist (`design/05_database.json`) | 11 batches; each is audit → fix → re-audit → next | AGY + OpenCode | from 2026-12-10 |

**Coverage at gates** (S3-11.13; source `design/db/coverage/README.md`):

| Gate | Inputs covered | Contract fields with a home |
|---|---|---|
| Checklist batch 1 (Inputs) · 2026-12-10 | 67 / 71 = **94.4 %** (4 pending = DBC-H1..H4, on hold) | 188 / 188 = **100 %** |

Every later gate (batches 2–11, Schema Lock) adds a row here.

**Two-pass rule and pass 1 locks (retrospective, checklist batch 1 on the 1,222-checkpoint checklist):**
- The rule "pass 1 outline → signed lock → pass 2 detail" arrived with the developer's tools update of 2026-12-10. This design was already built and audited by then, so pass 1 and pass 2 share files and commits.
- Actual order of the records: the P0/P1/P6 stage records (schema, migration and seed plans) came **before** the first migration `db/on-device/v001/010_tables.sql` (`6b3fec26`). The root files `schema-plan.md`, `migration-plan.md` and `seed-data-plan.md` (`9e23dc76`) only gather those earlier records in one place, at checklist batch 1.
- The inputs baseline v1.0 (`9e23dc76`) was likewise gathered at batch 1 from the L0 entry gate (`d17d469a`) and the developer rulings. The IN-08 correction (GAP-CK1-03: `app_settings.email_address` and `feedback_outbox.message_body` are confidential personal data) was then applied to `governance/classification.csv` and closed in `coverage/gap-log.csv`.
- The 9 lock records are in `design/db/locks/`, with hashes and a waiver request. The developer signed all 9 and approved the waiver on 2026-12-10; later changes went through change requests CR-001…CR-005, all approved (`design/db/gates.md`).

Data roles, the inputs baseline and the sign-off are in `design/db/inputs/inputs_baseline.md`. The coverage % is in `design/db/coverage/README.md`.
