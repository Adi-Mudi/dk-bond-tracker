# Onboarding — how to start working on DK Bond Tracker

Version: 0.1.1-dev.1+make-commands · 2026-12-21

1. Read `AGENTS.md` (the rules), then `docs/build/build-plan.json` (how the build runs), then `docs/planning/implementation-readiness.html` (what was decided and why).
2. Work only on branch `contract-upgrade`. A pull request goes into `feat`; never touch other branches or `legacy/`.
3. Set up: install git, rsync, uv and Flutter (version in `apps/frontend/.flutter-version`), then run `make setup`. For an Android build also install the Android SDK and JDK 21, set `ANDROID_HOME` and `JAVA_HOME`, and run `make build`. All versions: `docs/stack/stack-register.json`.
4. Before a pull request, run `make lint`, `make test` and `make check`. Set `TMPDIR` outside `/tmp` on this machine.
5. Every versioned file you change raises its `-dev.N` in the same commit. A locked file changes only by change request.
6. Never commit a secret. The signing key stays with the Developer.
7. The front-end design is locked: screens come only from `design/frontend/stitch/confirmed/`.
