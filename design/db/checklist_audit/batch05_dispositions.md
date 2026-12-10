# Batch 5 (Logical, S7) — one merged findings list with dispositions (S7-11.20)

Rounds: L6 dual audit (AGY 15 + OpenCode 24 findings, `design/db/logical/L6_audit/`, fixes `8810845d`, summary L4 §8) · old checklist batch 5 (`reports/batch05_agy.txt`) · updated checklist (1,222 checkpoints): AGY round 1 `reports/batch05_v2_agy.txt` (FAIL 91/49/13/13). The OpenCode report for the updated checklist was not received (OpenCode Go monthly limit); it is added here when it arrives.

| # | id | finding (short) | disposition | where |
|---|---|---|---|---|
| 1–4 | S7-12.12, 6.19, 6.17, 13.13 | checker: 168 B13 (words outside the glossary) | **fixed**: glossary v0.2.8 — property terms (ISO/IEC 11179-5) + representation terms and approved abbreviations; B13 = 0 | conceptual/glossary.json |
| 1, 2, 5, 24 | S7-12.12, 6.19, 13.15, 12.2 | checker: 5 B15 — System-area tables are not Conceptual boxes | **waiting for the developer**: Logical 2.16 puts app-owned tables in a System area and Conceptual 11.3 forbids them as boxes, but checker B15 accepts only Conceptual boxes or junctions; the checker (developer's tool) needs a `system:` kind or a System-area exemption | tools/drawdb/check_levels.py (main worktree) |
| 2 | S7-6.19 | CI skips the checker when it is not in the branch | **waiting for the developer**: `tools/drawdb/` is the developer's tool; vendoring it into db-claude needs permission | .github/workflows/db-migrate.yml |
| 8 | S7-5.2 | singleton tags + PK check on app_settings / update_check | **waiting for the developer** (same B15 ruling: `singleton:` requires a Conceptual box) | logical_erd.json |
| 6, 7, 14, 15 | S7-6.9, 11.19, 6.1, 11.17 | no created_at / updated_at at Logical | **fixed**: Logical v0.6.0 via DrawDB MCP — 28 audit columns; 205 columns at both levels | erd/logical_erd.json |
| 9, 30, 31 | S7-12.9, 6.20, 11.18 | no check rules in the logical file | **fixed**: 70 check rules on code, count, amount, decimal and date-range fields | erd/logical_erd.json |
| 27 | S7-6.3 | defaults | **fixed**: 23 business defaults | erd/logical_erd.json |
| 10, 16, 17, 18, 28, 29 | S7-12.10, 11.2, 2.14, 12.6, 6.10, 6.12 | dictionary row format, order, ON UPDATE, privacy, NULL meaning | **fixed**: dictionary built from logical + physical; dependency order; 13 columns per row incl. normal form, source element, FK delete/update, privacy, NULL meaning (every nullable column) | tools/gen_docs.py, dictionary.md, coverage/definitions.py |
| 11, 12, 33 | S7-7.10, 7.17, 7.11 | FDs, normal form, key closure per table | **fixed**: per table in dictionary.md; method in L3 §7 | dictionary.md, logical/L3 §7 |
| 13 | S7-11.8 | no LDM scorecard | **fixed**: 49 / 50 | coverage/hoberman-scorecard.md |
| 19–23 | S7-3.7, 3.8, 4.11, 12.4, 13.6 | composite UNIQUEs missing from logical_erd.json | **rejected (evidence)**: `logical_erd.json` already declares `uniqueConstraints` on goal, bond_position, monthly_payment, alert, job_run, instrument_change, change_log, watchlist_entry and holding (and the checker's business-key rule B6 reports 0); now also listed per table in dictionary.md | erd/logical_erd.json |
| 25 | S7-12.1 | file name logical_erd.json vs logical.json | **accepted (house convention)**: names fixed in `erd/README.md` and conventions §6 since L1 | erd/README.md |
| 26 | S7-2.6 | no table list | **fixed** | logical/L5 §9 |
| 32, 34, 35, 36 | S7-7.8, 7.12, 7.15, 7.18 | 4NF, NF matrix, anomalies, denormalisation register | **fixed** | logical/L3 §7–§9 |
| 37 | S7-8.4 | error codes | **fixed** | logical/L4 §5a |
| 38–45 | S7-9.1–9.6, 10.1, 10.3 | LDM walks, single-model note, growth check | **fixed** | logical/L5 §10 |
| 46 | S7-11.1 | records | **fixed** with #32–36 | logical/ |
| 47 | S7-11.20 | dispositions | **fixed**: this file | — |
| 48 | S7-11.23 | held-back list | **fixed** | logical/L5 §11 |
| 49–61 | S7-1.1–1.4, 5.1, 5.3–5.8, 11.5, 14.1 | locks, waiver, pass-1 walkthrough, Logical gate | **waiting for the developer** | locks/ |
| 62 | S7-15.1 | Logical gate | **waiting** for B15 ruling and signatures | — |
