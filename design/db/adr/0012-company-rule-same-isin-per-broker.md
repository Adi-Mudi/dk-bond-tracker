# ADR-0012 — The same ISIN once per broker on the Watchlist; a Move keeps only the bought entry (CR-016)

- Status: accepted by the Developer, 2026-12-20; final signature at step 6.2
- Context: DBC-01 allowed one active ISIN per company, so the same bond could not be watched at two brokers. The Developer ruled on 2026-12-20: one company, one bought bond is the core rule; before buying, the same ISIN may be on the Watchlist at different brokers; once a bond of the company is in the Portfolio, no bond of it is accepted on the Watchlist; on a Move only the bought entry is recorded.
- Decision:
  1. Trigger `tr_bond_position_bi_b1_one_active` accepts a new entry when the company has only watching entries of the same ISIN at other brokers. Capitals and outer spaces in the broker name do not count; no broker counts as one broker.
  2. New trigger `tr_bond_position_bu_b1_same_broker`: a broker name filled in later cannot repeat a broker.
  3. New trigger `tr_holding_ai_b18_drop_other_brokers` (rule B18): creating the Holding removes the other watching entries of the ISIN with their history, in the same transaction. A refused Move removes nothing.
- Alternatives: the service removes the entries (refused: the database keeps every other company rule itself); the entries stay with Move switched off (refused by the Developer: not needed).
- Consequences: 62 triggers (was 60); no table, column, key, index or CHECK changed. Version 1 is not released, so `db/on-device/v001` is regenerated and no upgrade step is needed. DBC-22 names the Move as the only other removal.
