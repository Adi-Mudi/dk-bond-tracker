# ADR-0017 — The order of the Watchlist and deep discount bonds, database version 4 (CR-045)

- Status: accepted 2026-12-28: the order that is kept and the words of a deep discount bond by the Developer (FE-D-42, FE-D-44); the shape of the columns by Claude for the Developer (PROVISIONAL, final signature at the end)
- Context: the owner chooses the order of the Watchlist and finds it again after a restart. A bond that a website calls a deep discount bond gets its own sentence, also when the phone is offline. The database had no place for either. Version 3 is already on the Developer's phone, so it is never changed again.
- Options for the order: A, a column of `app_settings`; B, a file or a preference of the app outside the database (a second place for settings, and not in the backup).
- Options for deep discount: A, a column that can be empty; B, worked out from the coupon or the price (a guess: the Developer forbids it); C, a value of `payment_rank` or another code list (a different fact).
- Decision:
  1. `app_settings.watchlist_sort`: monthsLeft, expectedYield or company; never empty, monthsLeft at first. The chosen group (All, Danger, Maturing, Watching, Ended) is not stored: the app always opens with All.
  2. `is_deep_discount` in `bond_instrument` and `source_snapshot`: 1 when a website says so, empty when no website said it. The value 0 is allowed and not written yet: no website says in words that a bond is not one.
  3. Version 4, forward only: three columns are added, nothing is rebuilt, no new table, index, view or trigger. A file of version 2 passes version 3 on the way.
  4. A change of `is_deep_discount` writes no row in `instrument_change`: it describes the bond from its first day and is no event.
  5. The watchlist feature writes `watchlist_sort`, the settings feature the other columns it owns.
- Consequences: 20 tables, 64 triggers; `user_version` 4. The upgrade is of the tier Low; the safety copy is `bonds.before-v4.db` and lives 30 days (DBC-49). Under 10 bytes for each bond.
