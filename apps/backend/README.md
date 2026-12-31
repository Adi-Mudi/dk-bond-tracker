# The engine

The Python part of DK Bond Alert. It runs on the phone beside the app, answers only the app (`127.0.0.1`, with a secret of each start) and is the only part that opens the database.

- `src/features/watchlist/`: saved bonds, their rules and the list.
- `src/features/sync/`: Fetch and Sync, one folder for each bond website, the joining of their facts, the trading days of NSE.
- `src/features/alerts/`: the alerts that the Watchlist shows.
- `src/features/maintenance/`: the first start, the data of the old app, the safety copy.
- `src/shared/`: database, errors, log, health and the doors to outside libraries.
- `tests/`: the tests. They run on GitHub (`.github/workflows/code-checks.yml`).

Its operations are agreed in `contracts/openapi.yaml`. `make run` starts it on a computer.
