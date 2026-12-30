# config/scripts

- `setup.sh`, `run.sh`: prepare this computer and run the engine; use `make setup` and `make run`.
- `build_android.sh [release|debug]`: builds the app with the engine inside.
- `compile_engine.py <folder>`: compiles our own engine code for the app, with the Python of the build; only the compiled files and the start file `main.py` stay. `build_android.sh` calls it, never by hand.
- `attack_scan.sh [fault]`: OWASP ZAP attacks the engine with invented bonds in a network without a way out; needs docker, takes about 4 minutes the first time. Not for this computer: a Codespace or GitHub.
- `speed_test.sh [fault]`: speed and memory of the engine with 500 bonds, 10,000 payments, 1,000 alerts and 5,000 cached bonds, in a network without a way out; takes about 2 minutes. Not for this computer: a Codespace.
- `journeys.sh <apk> <installed apk>` with `DKBT_SPEED=<folder>`: the speed of the Watchlist in the TEST app on the Developer's phone with 100 and 400 invented bonds, about 5 minutes. `DKBT_JOURNEYS_FOR=speed build_android.sh journeys` makes the app, `apps/backend/tests/phone_data.py <folder>` the bonds, on the day of the run. The Developer signs the app; the installed TEST app and its bonds come back.
- `strength_test.py [fault | pattern]`: mutmut plants small changes in the rules of the engine, and the tests must notice 70 %; takes about 10 minutes. Not for this computer: a Codespace.
- `gen_layer_rules.py [--check]`: writes the layer rules for the features that exist. Run it after adding a feature.
- `check_flutter_imports.sh`: checks the import rules of the app.
- `check_tracking.py [--base origin/feat]`: every function has its requirement, test case and test numbers, no number stands twice, and no two features or requirements say the same; part of `make check` and of the GitHub check `tracking-check`. Known old gaps: `docs/build/tracking-baseline.json`, which may only get shorter.
- `check_change.py`: every change has its issue with the filled form, the clear approval and the right size (`CONTRIBUTING.md`); `--form`, `--issue`, `--pull` and `--after`.
- `check_built_app.py APP.apk`: the finished app is not larger than 60 MB, has only the written permissions and parts, went through R8 and holds no debug symbols; `security.sh apk` calls it for every release.
- `find_library.py NAME [VERSION]`: which published versions of the app hold this library; see `docs/operations/vulnerabilities/trace-a-weak-library.md`.
- `check_green.py --repo OWNER/NAME`: the second look of `release.yml`: every check of every change since the last release is green, or there is no release; it only reads.
- `check_structure.sh`: checks the folder plan without local files; part of `make check`.
- `gen_theme.py [--check]`: writes the app theme from `design/frontend/tokens.json`.
- `gen_api_client.py [--check]`: writes the app's API client and its test from `contracts/openapi.yaml`.
- `gen_bond_companies.py <csv> <date>`: writes the two lists of the app: bond companies and their bonds. Before a release, download the newest `ISIN_DETAILS_….csv` from https://github.com/captn3m0/india-isin-data/releases (public data, CC0) and run it.
