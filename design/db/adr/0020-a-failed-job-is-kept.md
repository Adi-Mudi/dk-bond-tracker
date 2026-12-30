# ADR-0020 — A job that was given up is kept, database version 7 (CR-049)

- Status: accepted 2026-12-30: that Sync and the reading of the trading days start after the save, end by a time limit and keep what failed, by the Developer (line 20 of the audit report of tab 1); the shape of the table by Claude for the Developer (PROVISIONAL, final signature at the end)
- Context: a tap on Sync started its thread inside the transaction of the tap, so a Sync could run whose tap was never stored. A job that hung blocked every later tap until the app was closed. What was given up stood only in the log. The kept answers of ADR-0019 also went away before 24 hours when there were more than 500.
- Options for the failed jobs: A, one small table; B, more columns in `job_run` (its key is one run for each day and type, which fits the midnight job and not a tap); C, only the log, as before (it rolls over and nothing can count the tries).
- Decision: option A.
  1. `failed_job` keeps one row for each job that was given up: the key of the run, the kind of job, the number of tries, a fixed error code and the time. The key is the number of the tap, or the trading day that could not be read. No ISIN, no text of a website, nothing about a bond (DBC-32).
  2. The same key that fails again counts its tries on. A good run of the job deletes its rows. The start of the engine deletes what is older than 30 days.
  3. Nothing starts by itself: a kept row never starts a job. The next tap on Fetch or Sync tries again.
  4. A job starts only after the transaction of its tap is stored. It has a lease that each step renews: 120 seconds for one bond of a Sync, 240 seconds for one file of a trading day. After that the run counts as dead, its late steps are refused, and the next tap may start.
  5. The answers of ADR-0019 stay the full 24 hours; the limit of 500 rows is dropped.
  6. Version 7, forward only: one table is added, nothing is rebuilt, no other table, index, view or trigger changes.
- Consequences: 22 tables, 64 triggers; `user_version` 7. The upgrade is of the tier Low; the safety copy is `bonds.before-v7.db` and lives 30 days (DBC-49). A few rows at most, because a good run takes them away.
