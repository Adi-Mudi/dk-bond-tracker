# P7 — Review, dual audit and freeze (db-claude lane)

- Date: 2026-12-10 · Status: **FROZEN — freeze approved by the Developer on 2026-12-10** (§4)
- Method: one dual audit round (AGY Gemini + OpenCode MiMo, the same read-only brief, `P7_audit_brief.md`). Then fix the real findings and accept the minor ones as recorded (AGENTS.md Q11 audit-efficiency rule). Then freeze with a tag. Connolly & Begg Step 8 (monitor and tune) is the engine's work after release.
- Audited commit: `b6c45dd5`. Reports: `P7_audit/agy_report_20261210.txt`, `P7_audit/opencode_report_20261210.txt`.

## 1. Verdicts

| Auditor | Verdict | Blocker | Major | Minor |
|---|---|---|---|---|
| AGY | FAIL | 0 | 4 | 6 |
| OpenCode | FAIL | 0 | 3 | 8 |

Neither auditor found a blocker. The fidelity of logical → physical was confirmed by both: 17 tables, 205 columns, 14 links, no REAL, every value list matches the contract.

## 2. Findings and what was done

| # | Finding (who) | Decision | Fix |
|---|---|---|---|
| 1 | Duplicate **maturity reminders**: the month was optional for `maturityNear`, and SQLite treats empty values as different in UNIQUE (AGY#1, OC#3) | **Fixed** | `alert.holding_id` CHECK: `maturityNear` now needs `payout_month` (the maturity month), so the UNIQUE (type, holding, month) holds (DBC-41) |
| 2 | **B1 bypass on rename**: a fetch can rename a company into another active company's name; the rule was checked only on insert (OC#2, AGY#10a) | **Fixed** | New trigger `tr_issuer_company_au_b1_rename` refuses a rename that matches another company's name when **both** companies have an active ISIN (DBC-03). Engine: on a `B1` error during a fetch merge, keep the old name, save the other facts, and show the existing duplicate-company error (AF-04) |
| 3 | **B1 bypass**: a position saved without its watchlist row counted as not active (AGY#2) | **Fixed** | `v_bond_position.is_active`: a position that is not held counts as active unless its watchlist row is moved, so a position still being saved also counts as active |
| 4 | **v002 path broken**: the builder knew only v001 and would overwrite it; the drift check would then fail forever (AGY#3, OC#1) | **Fixed** | `build_changelog.py` now (a) freezes v001 as soon as a v002 folder exists, (b) builds the master from **all** version folders, and (c) in `--check` proves that **all versions migrated = what the design builds** (tables, columns, keys, CHECKs, indexes, views, triggers, seed, user_version). It also guards `P2_triggers.sql` (OC#9) |
| 5 | **Runner order and errors**: busy_timeout set too late; a non-database file gave a raw error; user_version checked after COMMIT (AGY#4, OC#6) | **Fixed** | `migrate.py`: busy_timeout first. A damaged or non-database file now gives the clear "restore from backup" message. user_version and `foreign_key_check` are verified **before** COMMIT, and a failure rolls back. `*_notx.sql` is allowed only in v001 (AGY#10b). Autocommit mode is documented. `P5_pragmas.sql`: busy_timeout moved to first |
| 6 | foreign_keys OFF while migrating (OC#4) | **Kept OFF, on purpose** | SQLite's own ALTER TABLE procedure requires foreign_keys OFF during a schema change. The risk OC named (a bad link found only after COMMIT) is closed by #5: links are checked before COMMIT |
| 7 | Alert severity could be rewritten (OC#7, DBC-30) | **Fixed** | Trigger `tr_alert_bu_dbc30_history`: type, severity and raised time never change; read and dismiss still work |
| 8 | Early exit could carry a regular remarks chip (AGY#6) | **Fixed** | B8 CHECK: the early-exit set requires `remarks_chip IS NULL` (PF-E7/E9 are mutually exclusive) |
| 9 | Required text accepted "" or spaces (AGY#7) | **Fixed** | `length(trim(x)) > 0` on goal name, alert message, feedback text, data-source fields, changed field, and the early-exit remark |
| 10 | Double `;;` in generated PRAGMA lines (AGY#5) | **Fixed** | Builder strips the source `;` before adding one |
| 11 | P3 said Q1 is "the B1 trigger"; since P4 the trigger reads the view (AGY#8) | **Doc fixed** | `ix_issuer_company_normalised_name` serves the **engine's** company-name lookups: the pre-save duplicate check that gives the friendly error, and the fetch-merge company match. It is kept |
| 12 | v_payment returns empty gross / interest / TDS flag for unpaid and exit rows, but the contract wants values (OC#8) | **Doc fixed** | P4 §4: the engine maps empty to `tdsApplied = false` and `amount = 0` for unpaid rows. The database keeps "unknown" as empty and does not invent a 0 |
| 13 | `updated_at` can be written directly (OC#10) | **Accepted (minor)** | Only the engine writes; it never sets `updated_at`. The trigger refreshes it on every other change. Blocking it would also block the trigger's own refresh |
| 14 | Missing tests (AGY#9, OC#5, OC#11) | **Fixed** | `test_p7_audit_fixes.py` (17 tests): every fix above, plus damaged and broken files, a real v002 upgrade, rollback on missing user_version and on broken links, update_check single row, goal and data-source never deleted, raw data cascading with its run, Move refused without settings, and incremental vacuum |
| 15 | (my own find while answering the developer) `conceptual_design.md` flow 4 said midnight deletes Fetch Runs; DBC-14 and L4 B12 keep them | **Doc fixed** | conceptual v0.2.4 text fix, no model change |

Learned while testing #14: `PRAGMA incremental_vacuum` frees **one page per result row**, so the engine must read all its rows (for example `fetchall()`). Otherwise it frees only one page. This is recorded in P5 §3.

## 3. Result after the fixes

| Check | Result |
|---|---|
| Tests | **73 pass** (56 + 17), no warnings: `python3 -m unittest discover -s design/db/physical/tests -p "test_*.py"` |
| Drift guard | `python3 tools/db-changelog/build_changelog.py --check` → `drift: none` (files **and** migrated-schema equality) |
| Checker | `check_levels.py physical … --against logical_erd.json` → **0 errors** |
| Physical ERD | **v0.5.1** (DrawDB MCP import → fresh export) |
| bonds.db v1 | 17 tables · 2 views · 24 indexes · **58 triggers** · 11 data sources · user_version 1 |

## 4. Freeze — **approved by the Developer on 2026-12-10** (tag `v0.5.1-db-claude-physical`; record in `design/db/gates.md`)
- Tag to create: `v0.5.1-db-claude-physical` on the commit that holds these fixes.
- After the freeze, `db/on-device/v001/` is the base version. A change before the first release regenerates v001; after the first release every change is a new `v002/` folder (procedure in `db/README.md`).
- Still open, both recorded and outside the schema:
  - the Liquibase CLI cross-check needs the `sqlite-jdbc` driver download (P6 §6);
  - backup-key recovery belongs to the backup feature (P5 §7).
- Then the whole database design is complete, and the developer decides the merge into the global PRD and main line (requirements `merge_note`).

## 5. DrawDB SQL export and re-import check (checklist S8-4.2, S8-8.12–8.14; 2026-12-10)

- **Export:** DrawDB MCP `export_sql` of the physical diagram (v0.5.1) applied to an empty SQLite 3.46.1 database with **0 errors**: 17 tables, 205 columns, 14 foreign keys, STRICT and the generated column all identical to `schema.sql` (column type, NOT NULL, default and primary key compared one by one: 0 differences).
- **Known gaps of DrawDB's export, hand-checked (conventions §6):**
  - the 7 single-column unique keys are written inline (`UNIQUE` on the column) instead of as named `uq_*` indexes — same rule, different name;
  - the partial index `ix_monthly_payment_open` loses its `WHERE recorded_at IS NULL` — the index would cover every row;
  - the 58 triggers and 2 views are not exported (DrawDB does not store them).
  These gaps are why `schema.sql` is generated by `physical/tools/gen_ddl.py` + `gen_triggers.py`, and the Liquibase changelog from `schema.sql` (`tools/db-changelog/build_changelog.py --check`: 0 drift).
- **Re-import:** the DrawDB MCP has no SQL import, and importing DrawDB's own DBML export back fails inside DrawDB (`DBML import failed`). So no automatic re-import is possible with this tool. The export check above is the hand-check; the canvas was restored to `physical_erd.json` afterwards.

## 6. PDM checklist summary (checklist S8-8.3)

| Item | Count | Proof |
|---|---|---|
| tables · columns | 17 · 205 | `dictionary.md` |
| primary keys · unique keys · foreign keys | 17 · 14 · 14 | `index-list.md`, `schema.sql` |
| indexes (named + automatic) | 24 + 17 = 41, each with its query or rule | `index-list.md` |
| CHECK constraints · triggers · views | on every column with a domain rule · 58 · 2 | `schema.sql`, P2, P4 |
| level checker | 0 errors (conceptual, logical, physical) | `tools/drawdb/check_levels.py` |
| tests | all pass (`design/db/physical/tests/`) | CI `db-migrate.yml` |
| measured baseline | Q1–Q12 under 13 ms at 10-year volume | `P8_measured_baseline.md` |

