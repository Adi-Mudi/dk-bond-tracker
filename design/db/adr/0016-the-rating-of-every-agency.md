# ADR-0016 — The rating of every agency in a table of its own, database version 3 (CR-031)

- Status: accepted 2026-12-26: storing at Fetch and "any step down is Danger" by the Developer; the shape of the tables by Claude for the Developer (PROVISIONAL, final signature at the end)
- Context: a Fetch now stores what the websites say (DBC-13, DBC-32). The database had one place for a rating and one for a differing one, no word for "unrated", "no end date" and "never fetched", and no place for what each website said about a rating.
- Options for the ratings: A, a table with one row for each sentence of each website; A1, the same table with one row for each bond and agency (the first form: the choice is made while storing, so what was not chosen is lost; audits E42 to E47); B, a JSON list on the bond (nothing in it is checked, and a list in one column breaks the logical design); C, one more column (a third agency is lost).
- Decision:
  1. Way A: `instrument_rating`, one row for each sentence in one unbroken run (`first_seen_at` to `last_seen_at`), with the text as sent. No row is deleted and only `last_seen_at` moves (trigger B11). The shown rating is worked out when it is read. An agency without a code keeps its raw name in `agency_name`.
  2. `instrument_change` stays as in version 1: a rating has no row there, its sentences are its history. A lowered rating is found later from them (FEAT-240).
  3. `bond_instrument.is_unrated` and `has_no_end_date`; `last_fetched_at` can be empty.
  4. `source_snapshot.all_ratings` and `has_no_end_date`: raw answers of one day.
  5. `bond_position.own_values` for the own values (FEAT-242, until 2026-12-27 a part of FEAT-240), in the same version, so there is one rebuild.
  6. `bond_position.broker_key`, a generated column: "Zerodha", "Kite" and "Zerodha-Kite" are one broker; saved names stay as they are.
  7. `credit_rating`, `rating_agency` and `dissenting_rating` of `bond_instrument` are copied and then no longer read; a later version drops them.
- Rejected: rewriting the old broker names (changes what the owner saved); comparing the ratings of different agencies as a step (an upgrade by one would end the Danger of another); storing the shown rating (it depends on the day of reading).
- Consequences: 18 tables, 3 views, 26 indexes, 64 triggers; `user_version` 3. The rating sentences are estimated at 36.4 MB after 10 years (404 bytes × 90,000 rows), so the file grows from 12.2 MB to 48.6 MB, below the 100 MB of a new decision. The upgrade rebuilds a table, so it is of the tier High: it needs free space of 3 times the file with its write-ahead log and keeps the copy `bonds.before-v3.db` for good.
- Addition 2026-12-26 (CR-041):
  1. "No row is deleted" in decision 1 now reads: no row is deleted while the bond is on the Watchlist or in the Portfolio. With the bond its sentences go (DBC-32, ADR-0003).
  2. The copy `bonds.before-v3.db` no longer stays for good. It lives 30 days, like every copy of an update (DBC-49, the Developer 2026-12-26); then the way back to the old version ends.
  3. Rejected for the time of the copy: the date of the file (a restore changes it) and a value in the database (a restored database brings the time of another phone). It stands in `bonds.before-vN.since` beside the copy.
- Addition 2026-12-27 (CR-042, FEAT-240, FE-D-26, FE-D-27): the asset cover of a secured bond.
  1. `cover_percent`, `cover_kind` and `cover_description` in `bond_instrument` and `source_snapshot`; six columns more in `v_bond_fact`.
  2. In version 3, because it is not released yet, so no version 4 is needed. Forward only: no rebuild, no new table, index or trigger. Old rows stay; the new columns are empty until the next Fetch.
  3. The three come from one website together and are written in one statement with `is_secured`; without "secured" all three are empty, and the database refuses anything else.
  4. A changed percentage or kind writes a row in `instrument_change`; the text writes none, because a value there has at most 200 characters.
  5. Public facts of the market; at most about 1 KB for each secured bond.
- Addition 2026-12-27 (CR-043, FEAT-006, FEAT-007, FE-D-34): what an alert about a lowered rating says.
  1. `rating_agency`, `agency_name`, `old_grade`, `new_grade`, `changed_on` and `ended_at` in `alert`. The page writes its words from them; nothing is read out of a text.
  2. One lowering raises one alert for each bond, and a dismissed one stays away. `ended_at` is set when a later rating ends the lowering; so the same agency can lower to the same grade again and raises a new alert, also when no website named a day.
  3. In version 3, because it is not released yet. Forward only: no rebuild, no new table, index or trigger. Alerts of the old app keep the six columns empty.
  4. They go with the alert: with its bond (DBC-32) or with the retention of alerts. Public facts of the market; under 60 bytes for each alert.
- Addition 2026-12-27 (CR-044, FEAT-248, FEAT-249, FEAT-250, FE-D-35): the trading days of NSE, early end, who is paid last, the day of each fact.
  1. `market_day` and `market_trade`, two tables that name no bond of the owner: they hold every bond of a day file and have no link to `bond_instrument`, so neither the file nor the database tells what the owner looked for (DBC-32). The latest 30 trading days stay; an older day goes and takes its trades with it (cascade).
  2. A day without a file is a row of its own (`day_outcome` = noFile): a holiday is never counted as a day without trades. The grade is worked out when it is read and is not stored; `liquidity_grade` stays unused.
  3. `has_early_end`, `call_days` and `payment_rank` in `bond_instrument` and `source_snapshot`; `field_days` in `bond_instrument`, beside `field_sources`.
  4. The pause after a refusal of NSE, and the rest after its last file, stand in the existing `data_source.next_retry_at`; `last_error_code` is empty for a rest, and `updated_at` is the start.
  5. In version 3, because it is not released yet. Forward only: no rebuild, no new index or trigger; the key of `market_trade` starts with the day, and every read names the days first. 20 tables.
  6. Rejected: a grade stored on each bond (it ends with the next trading day, and a bond that is only typed has no row); one list of days on the bond (it would tell which bonds the owner looked for).
  7. Public facts of the market; about 1 MB for 30 trading days.
