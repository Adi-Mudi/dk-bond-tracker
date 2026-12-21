# Spike — the Python engine inside the Flutter app

Riskiest point of the stack (ADR-BE-0008, HO-NFR-03). The pass marks below were written on 2026-12-20, before the first build. The spike code is not part of the product and is not merged.

## Pass marks

| No. | What is measured | Pass mark |
|---|---|---|
| 1 | The release app builds with serious_python 6.1.4, CPython 3.13 and the planned packages, for arm64-v8a and x86_64 | builds without changes to the plugin |
| 2 | Flask, Waitress, openapi-core, httpx and their native parts import on the device | all import |
| 3 | The real database changelog runs on the phone's SQLite; WAL on; tables, views and triggers complete | no error, integrity check ok |
| 4 | Engine start to the first health answer, database already there | ≤ 2.0 s, worst of 3 (NFR-PERF-004 engine share) |
| 5 | Cold open: tap to the screen with the health answer | ≤ 3.5 s, worst of 3 (NFR-PERF-004) |
| 6 | Restart after a kill, data still there | ≤ 10 s, worst of 5 (NFR-REL-005) |
| 7 | Runs on Android 9 and Android 16 | both |
| 8 | Native libraries are 64-bit and aligned for 16 KB pages | all (HO-NFR-08) |

Marks 4 to 6 count on a real phone. The emulator on the PM's computer gives a first indication only.

## Results, 2026-12-21 (emulator on the PM's computer, release build)

| No. | Android 9 | Android 16 | Verdict |
|---|---|---|---|
| 1 | builds, plugin unchanged; APK 47 MB (arm64-v8a), 49 MB (x86_64) | same build | pass |
| 2 | all import; a secure web request answers 200 | same | pass on x86_64; arm64-v8a is built, not run yet |
| 3 | 17 tables, 24 indexes, 62 triggers, 2 views as in the changelog; WAL; integrity ok; SQLite 3.53.4 | same | pass |
| 4 | worst 1.29 s, best 0.76 s | worst 2.63 s, best 1.07 s | open: decided on a real phone; over the mark on Android 16 in two of six starts right after the phone was switched on |
| 5 | worst 3.26 s, best 1.76 s | worst 3.94 s, best 1.82 s | open: decided on a real phone; over the mark once on Android 16 |
| 6 | six starts after a stop, worst 3.26 s, data kept | six, worst 3.94 s, data kept | indication good; decided on a real phone |
| 7 | runs | runs | pass |
| 8 | 66 native files, all 64-bit, all 16 KB | same build | pass |

The very first open after the installation unpacks Python and creates the database: 3.6 s (Android 9), 7.2 s (Android 16). The marks do not cover it. Memory of the whole app: 125 to 132 MB. Android 16 ran with software graphics, which slows the screen. One of 14 web requests timed out (run 6, Android 9); the app kept running.

## What the build must do

1. Package with `--compile-packages`: the engine share fell from about 1.85 s to 0.76–1.29 s on Android 9. Do not use `--compile-app`: the plugin cannot run a prepared start file.
2. `main.py` only imports the engine module; `__file__` is not defined in the start file.
3. The release manifest needs `android.permission.INTERNET`, also for 127.0.0.1. The starter project does not have it yet.
4. `openapi.json`, `shared-conventions.json` and `schemas/` are packed together. CI checks the contract itself; the engine skips that check at start (0.8 s saved on the PM's computer).
5. openapi-core and httpx are imported after the health answer (0.6 to 0.9 s).
6. Only ready-made wheels: `--only-binary :all:` with the second index pypi.flet.dev, every file fixed by its hash.

## Finding for the backup

For CPython 3.13 the Android index has only `cryptography` 43.0.1, which has known high-severity holes (fixed in 46.0.5, 48.0.1 and 49.0.0). It is not used. Proposal: the AES-256-GCM step of the backup runs in Android's own crypto service, called from the shell. It needs a change request against `design/security/backup-encryption.md` before the backup is built (SEC-P7).

## Results on the Developer's phone, 2026-12-21

OPPO RMX1801, Android 10, arm64-v8a; release build; eight starts, the screen on; the trial app was removed afterwards. Approved by the Developer ("proceed to install").

| No. | Result | Verdict |
|---|---|---|
| 2 | all import on arm64-v8a; the secure web request (https, certificate checked) answered 200 in 697 ms in a second run the same day, once the phone had internet (approved by the Developer: "phone has internet now"); the trial app was removed again afterwards | pass |
| 3 | same 17 tables, 24 indexes, 62 triggers, 2 views; WAL; integrity ok | pass |
| 4 | engine start to the first health answer: 1.26 to 1.29 s in starts 2 to 8 | pass (≤ 2.0 s) |
| 5 | tap to the screen with the health answer: 1.61 to 1.65 s in starts 2 to 8 | pass (≤ 3.5 s) |
| 6 | seven restarts after a stop, worst 1.65 s, all data kept | pass (≤ 10 s) |

First open after the installation: 4.29 s, because Python is unpacked once. Memory of the whole app: 96 MB. **The riskiest point of the stack passes on a real phone.**

## Still to do

- The secret-store bridge (HO-S6-01) is proved with the walking skeleton.
