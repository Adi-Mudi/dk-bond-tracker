# ADR-0003: One test tool per level

- Status: accepted, PROVISIONAL (final signature of the Developer at step 6.2)
- Date: 2026-12-18
- Deciders: PM (Claude) under the Developer's delegation; audited by AGY and OpenCode
- Context file: `docs/planning/test-plan.md` §5 and §7

## Context

The Test Plan names six test levels. The checklist asks for one tool per level, chosen once. The back-end design already uses pytest markers (unit, integration, web) and Schemathesis (`design/backend/api/api-detail.json` S4-L5-7.3, 7.10). The app is built with Flutter. Nothing may call a live website in a test.

## Decision

| Level | Tool | Why this one |
|---|---|---|
| L1 Unit, Python | pytest with pytest-socket (no network) | already the back-end choice; markers exist |
| L1 Unit, Dart | flutter_test | comes with Flutter, no extra package |
| L2 Widget | flutter_test with golden files | same tool; pictures in `apps/frontend/test/goldens/` |
| L3 Integration | pytest with a temporary SQLite file | the database rules are tested on real SQLite |
| L4 Contract | Schemathesis | generates requests from `contracts/openapi.yaml` |
| L5 Device | integration_test (Flutter), plus written hand checks | runs on the real phone |
| L6 Owner acceptance | a written walk-through | the owner decides |
| Test strength | mutmut on the service layer | finds tests that assert too little |
| Static checks | ruff, import-linter, flutter analyze | already named in the back-end and quality designs |
| Contract lint | Spectral, oasdiff | already in `contract-lint.yml` (contract design) |
| Security scans | pip-audit, osv-scanner, a bandit-class static check, a gitleaks-class secret scan | named in the security and runtime designs |
| App against the contract | a Dart fake from the contract examples (L1, L2) | no extra tool. The separate mock server (Prism suggested) is **open: HO-CT-16**, for the Developer |

### Addition of 2026-12-28 (order of the Developer: automatic tests in place of testing agents)

- L2: the pictures are made and compared on the GitHub runner only, with the pinned Flutter and the real fonts, without a tolerance. A changed approved picture needs the Developer's words (guard G-016).
- L5: the journeys run on every pull request that changes the app, on an emulator with Android 9 and one with Android 16. The app and its engine are the real ones; only the websites are replaced by saved answers (`apps/backend/tests/journey_engine.py`), which no release holds. `config/scripts/journeys.sh` starts the app once for each part, so that a new start and an app closed during Save are real.
- L5 on the Developer's phone: the same journeys, only in the test app, only after the Developer's word. They have a data folder and an engine of their own (`files/journeys`, port 5001) and no way to the stored secrets; the journeys say "no internet" by themselves, so the network of the phone stays on. `journeys.sh` compares the bonds and secrets of the test app before and after by checksum, puts the installed test app back at the end, also after a failure, and never uninstalls anything. The Developer signs the build, because Android takes it over the installed app only with the same signature.
- No new tool and no package of a third party: `integration_test` comes with Flutter, the emulator with the Android tools.

### Addition of 2026-12-29 (yes of the PM to the package)

- Test strength: mutmut 3.10.0 (BSD-3-Clause), pinned with checksums in `requirements-dev.lock`. It brings seven packages of its own (libcst, textual, setproctitle, platformdirs, linkify-it-py, mdit-py-plugins, pyyaml-ft), all only for tests; the app holds none of them.
- It starts with the pure rules (`features/*/rules.py`), because they decide what the owner sees and their tests are quick. `config/scripts/strength_test.py` runs it in `tmp/strength`, never in the code itself.

## Consequences

- One tool per level, one per language at L1. A new tool needs a new decision record; choosing the mock server (HO-CT-16) is the first one expected.
- Every tool must fail once on a planted fault before its results count (Test Plan §7.4).
- Exact versions are pinned in the lock files when the code starts (SEC-07).
