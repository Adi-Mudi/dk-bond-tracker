# Onboarding — how to start working on DK Bond Tracker

Version: 0.1.0-dev.2+plan-is-json · 2026-12-21

1. Read `AGENTS.md` (the rules), then `docs/build/build-plan.json` (how the build runs), then `docs/planning/implementation-readiness.html` (what was decided and why).
2. Work only on branch `contract-upgrade`. A pull request goes into `feat`; never touch other branches or `legacy/`.
3. Tools: Flutter 3.47.9, JDK 21, the Android SDK, uv, Python 3.13. Exact pins come from the stack lock (`docs/stack/`, step 2).
4. Before a pull request, run the local checks: `tools/versioning/check_versions.py --base origin/feat`, `tools/versioning/check_locks.py`, `python3 -m pytest tests -q`, and `tools/structure/check_structure.py`. Set `TMPDIR` outside `/tmp` on this machine.
5. Every versioned file you change raises its `-dev.N` in the same commit. A locked file changes only by change request.
6. Never commit a secret. The signing key stays with the Developer.
7. The front-end design is locked: screens come only from `design/frontend/stitch/confirmed/`.
