# ADR-0013 — Twelve websites, two more payment cycles, database version 2 (CR-024)

- Status: accepted by the Developer, 2026-12-23 ("12 engines … combine … update the contract also … proceed"); final signature at the end (PROVISIONAL)
- Context: the engines of FEAT-009 showed two gaps. (1) NSDL India Bond Info gives all public facts of one ISIN in one place, but the database knew 11 websites. (2) Many listed bonds pay twice a year or only at maturity; `payout_cycle` took only monthly, quarterly and annual, so a true fact could not be saved. Version 1 is already released (2.2.10 and later) and is on the Developer's phone.
- Decision:
  1. Database version 2 is a new folder `db/on-device/v002/`; version 1 stays frozen.
  2. `payout_cycle` of `bond_instrument` and `source_snapshot` also takes `halfYearly` and `atMaturity`. SQLite changes a CHECK only by a table rebuild: the views and triggers are dropped, the two tables are copied row by row, and the same views and triggers are created again, all in one transaction.
  3. `data_source` gets `indiabondinfo`. Merge order DS-03: NSDL India Bond Info, NSDL, CDSL, NSE, BSE, CRISIL, Acuite, ICRA, CARE, India Ratings, RBI, SEBI. The engine's `source.json` files name the same order; a test compares both.
  4. Before an upgrade the engine writes `bonds.before-v2.db`, a checked copy next to `bonds.db`. Without that copy there is no upgrade (migration plan M1).
- Alternatives: regenerate version 1 (refused: it is on a phone, the file would never change there); store the two cycles as null (refused: a known fact would be lost and the payment dates would be wrong); drop the CHECK (refused: the database keeps the value lists itself).
- Risk: high (table rebuild). Proof: `tests/integration/test_p15_cr024.py` upgrades ten years of rows and compares every row; `apps/backend/tests/test_database_upgrade.py` proves the copy.
- Consequences: 17 tables, 2 views, 24 indexes and 62 triggers as before; 12 websites; `user_version` 2.
- Addition 2026-12-26 (CR-041, DBC-49): the copy `bonds.before-v2.db` lives 30 days. The version that made it wrote no time, so its 30 days begin at the first start of the version with this rule.
