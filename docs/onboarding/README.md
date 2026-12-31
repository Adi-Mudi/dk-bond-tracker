# Onboarding — how to start working on DK Bond Tracker

Version: 0.1.2-dev.2+version-in-three-fields · 2026-12-31

1. Read `AGENTS.md` (the rules), `CONTRIBUTING.md` (the way of a change), then `docs/build/README.md` (how the build runs) and `docs/planning/implementation-readiness.html` (what was decided and why).
2. Make one branch for each feature from the newest `feat`, named after it. A pull request goes into `feat`; never touch other branches or `legacy/`. The code and its records change together: `docs/build/change-rules.json`.
3. Set up: install git, rsync, uv and Flutter (version in `apps/frontend/.flutter-version`), then run `make setup`. For an Android build also install the Android SDK and JDK 21, set `ANDROID_HOME` and `JAVA_HOME`, and run `make build`. All versions: `docs/stack/stack-register.json`.
4. Before a pull request, run `make lint`, `make test` and `make check`. Set `TMPDIR` outside `/tmp` on this machine.
5. Every versioned file you change raises its `versionStage` (`dev.1`, `dev.2`, …) in the same commit; the words of the change stand in `versionNote`. A locked file changes only by change request.
6. Never commit a secret. The signing key stays with the Developer.
7. The front-end design is locked: screens come only from `design/frontend/stitch/confirmed/`.
