# ADR-0018 — Sync shows what changed, database version 5 (CR-046)

- Status: accepted 2026-12-28: what the owner sees by the Developer (FE-D-51); the shape of the column by Claude for the Developer (PROVISIONAL, final signature at the end)
- Context: after a Sync the Watchlist says "2 bonds have new details" and marks each changed card with "New". The Details show the value before and now. "New" goes away when the owner opens the Details. The old values already stand in `instrument_change`; the database did not know what the owner has seen. Version 4 is already on the Developer's phone, so it is never changed again.
- Options: A, one moment for each bond (`changes_seen_at`); B, a flag in every row of `instrument_change` (its rows are never changed, rule B11); C, a file or a preference of the app outside the database (not in the backup).
- Decision: option A.
  1. `bond_instrument.changes_seen_at` is empty until the owner opens the Details of a bond with a new change. The moment counts for the ISIN, so for every broker.
  2. New is a change later than this moment and later than the first Save of the bond. From several changes only the first old value and the value of now count; a value that came back is no change, and neither is a fact that was empty before.
  3. The Details show the unseen changes, else those of the last Fetch or Sync of the bond.
  4. The grade in the box Rating writes a row with `changed_field` credit_rating when it is not the same any more. `rating_direction` stays empty: the alert of a lowered rating comes from the rating sentences of the agencies.
  5. Version 5, forward only: one column is added, nothing is rebuilt, no new table, index, view or trigger. A change found before version 5 can show as new once.
- Consequences: 20 tables, 64 triggers; `user_version` 5. The upgrade is of the tier Low; the safety copy is `bonds.before-v5.db` and lives 30 days (DBC-49). Under 10 bytes for each bond.
