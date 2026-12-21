#!/usr/bin/env bash
# Packs the Python engine and builds the Android app with the pinned stack (docs/stack/stack-register.json).
# Usage: config/scripts/build_android.sh debug|release [engine folder]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MODE="${1:?usage: build_android.sh debug|release [engine folder]}"
ENGINE="$(cd "${2:-$ROOT/apps/backend/src}" && pwd)"
[ -f "$ENGINE/main.py" ] || { echo "no main.py in $ENGINE: the engine starts in step 3 (foundation)"; exit 1; }
"${JAVA_HOME:?set JAVA_HOME to a JDK 21}/bin/java" -version 2>&1 | grep -q 'version "21' || { echo "JAVA_HOME must be JDK 21"; exit 1; }
cd "$ROOT/apps/frontend"
WANT="$(cat .flutter-version)"
flutter --version --machine | grep -q "\"frameworkVersion\": \"$WANT\"" || { echo "Flutter must be $WANT"; exit 1; }
export SERIOUS_PYTHON_VERSION=3.13
export SERIOUS_PYTHON_SITE_PACKAGES="$PWD/build/site-packages" SERIOUS_PYTHON_APP="$PWD/build/pyapp"
PINS="$PWD/build/engine-pins.txt"
mkdir -p build
grep -oE '^[A-Za-z0-9._-]+==[^ \\]+( ; [^\\]*[^ \\])?' "$ROOT/apps/backend/requirements.lock" > "$PINS"
flutter pub get --enforce-lockfile
dart run serious_python:main package "$ENGINE" -p Android --compile-packages --cleanup-packages -r -r -r "$PINS"
flutter build apk "--$MODE" --target-platform android-arm64,android-x64 --split-per-abi
