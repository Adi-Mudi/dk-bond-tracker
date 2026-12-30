# DK Bond Alert

An Android app that tracks your bonds and their payments, and later warns you when a payment is late. Your data stays on your phone.

**Open source:** anyone can read, download, use and change this code ([MIT licence](LICENSE)) and send a pull request ([how](CONTRIBUTING.md)). The code is open; your data never is: it stays on your phone.

**State:** in development. The Watchlist works: Fetch the facts of a bond, save it, change it, share it, Sync. Dashboard, Portfolio, Goals, Alerts, Search, Settings and About are still empty. How to use the app: [`docs/user/index.html`](docs/user/index.html).

## How it works

One Android app with three parts inside it:

- the app itself, in Flutter (`apps/frontend/`)
- a Python engine that runs on the phone (`apps/backend/`) and answers only the app
- one SQLite database file in the app's private folder

There is no server and no usage reporting. The app reads public bond information from the internet. You can share a watched bond as a picture and text, never your amounts, your quantity or your note; nothing else can be shared or exported. The backup is planned: encrypted, to your own Google Drive.

## Why this exists

This replaced a macro-enabled Excel workbook. Its VBA rebuilt the dashboard on every open and save behind a blocking dialog, month headers were hardcoded from Sep-2025 to Feb-2027, the month scan stopped at Jan-2031, the "Danger" check looked only at the previous month, and errors were silently swallowed by `On Error Resume Next`. The dashboard was a stale snapshot between saves, and sharing meant emailing the whole workbook.

The rebuild keeps what worked — a month grid, a dashboard, a status view — and fixes the rest.

## Start

You need Linux (or WSL), git, rsync, [uv](https://docs.astral.sh/uv) and Flutter in the version of `apps/frontend/.flutter-version`. The setup installs the rest.

```bash
make setup     # checks the tools and installs the locked packages
make run       # runs the engine on this computer
make test      # runs all tests
```

`make lint`, `make format` and `make check` run the code rules, the formatter and the record checks. More: [`docs/onboarding/README.md`](docs/onboarding/README.md).

## Android build

You also need the Android SDK and JDK 21.

```bash
export ANDROID_HOME=~/android-sdk JAVA_HOME=~/jdk-21     # your own folders
make build
```

The files are in `apps/frontend/build/app/outputs/flutter-apk/`, one per phone type. The signing key is not in the repository.

## Folders

The folder plan is [`tools/structure/structure.json`](tools/structure/structure.json); `tools/structure/check_structure.py` checks it.

| Folder | Holds |
| --- | --- |
| `apps/` | the app and the engine |
| `contracts/` | the agreement between app and engine (`openapi.yaml`) |
| `design/` | the locked designs; screens in `design/frontend/stitch/confirmed/` |
| `db/` | the database changes |
| `tests/` | tests of the whole repository |
| `docs/` | plans, decisions, reviews and guides |
| `config/` | scripts and settings |
| `tools/` | checklists and checkers |
| `legacy/` | the old app, for reference only |

Overview of the design: [`design/architecture/README.md`](design/architecture/README.md). Decisions: [`docs/adr/README.md`](docs/adr/README.md). Plan: [`docs/build/README.md`](docs/build/README.md).

## Working format — one track at a time

The project deliberately works on **one thing at a time**: one page, one task, or one team — never several tracks in parallel. Each track runs the full loop before anything new starts:

1. **Work it** to completion
2. **Audit it** — an independent auditor (AGY or Kimi) verifies against the checklist
3. **Fix every finding** the audit returns
4. **Re-audit** until the verdict is **PASS**

Only then the next track begins. "Done" means the audit says PASS — not "looks finished". Findings never carry over: they are fixed (or explicitly deferred by the developer) before moving on. This keeps reviews cheap, context focused, and every finished piece verified rather than assumed.

**Efficiency rule (added same day):** one audit round only — REAL findings get fixed, MINOR findings are accepted. Exception (developer 2026-12-16): checklist audits follow the batch loop in `AGENTS.md`: fix every finding, re-audit, then the next batch. Each design phase designates **one primary design** (the base for implementation) and then moves to implementation instead of more audit rounds.

**One-design rule (added 2026-11-28):** develop **ONE design only** (single theme/base) until the developer confirms it complete — components, states, everything. Multi-theme or other-team expansion happens only **after** that confirmation, so a still-changing design is never multiplied. Review requests share only files that already exist and were verified.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security problems: see [SECURITY.md](SECURITY.md).

## License

MIT, see [LICENSE](LICENSE).
