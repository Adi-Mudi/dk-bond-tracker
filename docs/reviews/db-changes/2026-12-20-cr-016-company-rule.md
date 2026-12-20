# Database design change report — CR-016, the company rule (2026-12-20)

**Two rules in the database changed. No table, column, key, index or CHECK changed, and no data is converted** (version 1 is not released). PROVISIONAL until the Developer signs.

| # | Change | Why |
|---|---|---|
| 1 | Trigger `tr_bond_position_bi_b1_one_active`: the Watchlist takes the same ISIN once per broker while nothing of the company is bought. Refused as before: the same broker again, another ISIN of the company, any bond of a company with a bought bond that is not finished | the Developer, 2026-12-20: one company, one bought bond (DBC-01) |
| 2 | New trigger `tr_bond_position_bu_b1_same_broker`: a broker name filled in later cannot repeat a broker | closes a way around change 1 |
| 3 | New trigger `tr_holding_ai_b18_drop_other_brokers` (rule B18): a Move removes the other brokers' entries of this ISIN, with their history, in the same step | the Developer, 2026-12-20: only the bought one is recorded (DBC-10) |
| 4 | 62 triggers (was 60); `schema.sql`, `P2_triggers.sql` and `db/changelog/v001/030_triggers.sql` regenerated | follows 1 to 3 |
| 5 | Documents: L4 rules B1 and B18, physical P2, quality rules, conceptual design, ADR-0012, coverage (DBC-01, DBC-02, DBC-10, DBC-22) | follows 1 to 3 |

**Tests:** 128 pass (120 before). The 8 new ones in `design/db/physical/tests/test_p14_cr016.py` cover the nine cases of `docs/planning/v1-change-batch.md`, a broker filled in later, and a refused Move that removes nothing.

**Open:** the note boxes inside the two diagrams (`design/db/erd/logical_erd.json`, `physical_erd.json`) still say "one active ISIN per company". Diagrams are changed in DrawDB first, and the DrawDB server could not be reached on 2026-12-20. The note is text only; no rule is generated from it.

**Change request:** CR-016 in database locks 02, 03, 04 and 07, pending the Developer's signature.
