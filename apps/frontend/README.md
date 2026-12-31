# The app

The Flutter part of DK Bond Alert, for Android only. It draws the pages and asks the engine on the same phone; it never opens the database.

- `lib/core/`: what every page uses: the bar and the bottom menu, the lock, the theme, the way to the engine.
- `lib/features/watchlist/`: the Watchlist: `domain` holds the rules, `data` the way to the engine, `presentation` the pages.
- `lib/l10n/app_en.arb`: every word the owner reads.
- `test/`, `integration_test/`: the tests. They run on GitHub (`.github/workflows/`).

Written by programs, never by hand: the theme, the settings and the client of the engine (`config/scripts/README.md`). The other pages are still empty.
