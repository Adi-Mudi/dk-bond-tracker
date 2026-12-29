#!/usr/bin/env bash
# TEMPORARY branch feat-022-speed-build, never merged: makes the measuring app for the phone and rehearses the whole
# measurement with that same file on the emulator of GitHub. App, bonds and logs go into the kept folder of the job.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT="${RUNNER_TEMP:?only on GitHub}/seen/measure"; WORK="$RUNNER_TEMP/speed"; mkdir -p "$OUT" "$WORK"
DKBT_JOURNEYS_FOR=speed DKBT_JOURNEYS_PROCESSOR=android-arm64,android-x64 DKBT_BUILD_NAME=1.0.1 DKBT_BUILD_NUMBER=5201 bash config/scripts/build_android.sh journeys
cp apps/frontend/build/app/outputs/flutter-apk/app-profile.apk "$OUT/app-other-signature.apk"
(cd "$OUT" && sha256sum app-other-signature.apk > app.sum)
PYTHON="$(find "$PWD/apps/frontend/build" -path '*/build_python_3.13.*/python/bin/python3' | sort -V | tail -1)"
"$PYTHON" -m pip install -q --target "$RUNNER_TEMP/py" --only-binary :all: --require-hashes -r apps/backend/requirements-dev.lock
PYTHONPATH="$RUNNER_TEMP/py" "$PYTHON" -B apps/backend/tests/phone_data.py "$WORK"
adb -s "$DKBT_DEVICE" shell settings put global stay_on_while_plugged_in 3
adb -s "$DKBT_DEVICE" install -r "$OUT/app-other-signature.apk"   # stands for the installed TEST app
trap 'cp -r "$WORK/logs" "$OUT/" || true' EXIT
DKBT_SPEED="$WORK" bash config/scripts/journeys.sh "$OUT/app-other-signature.apk" "$OUT/app-other-signature.apk" 2>&1 | tee "$OUT/run.txt"
