#!/usr/bin/env bash
# Packs the Python engine and builds the Android app with the pinned stack (docs/stack/stack-register.json).
# Usage: config/scripts/build_android.sh debug|release [engine folder]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MODE="${1:?usage: build_android.sh debug|release [engine folder]}"
[[ "$MODE" == debug || "$MODE" == release ]] || { echo "first word must be debug or release, not $MODE"; exit 1; }
ENGINE="$(cd "${2:-$ROOT/apps/backend/src}" && pwd)"
[ -f "$ENGINE/main.py" ] || { echo "no main.py in $ENGINE: the engine starts in step 3 (foundation)"; exit 1; }
"${JAVA_HOME:?set JAVA_HOME to a JDK 21}/bin/java" -version 2>&1 | grep -q 'version "21' || { echo "JAVA_HOME must be JDK 21"; exit 1; }
cd "$ROOT/apps/frontend"
WANT="$(cat .flutter-version)"
flutter --version --machine | grep -q "\"frameworkVersion\": \"$WANT\"" || { echo "Flutter must be $WANT"; exit 1; }
export SERIOUS_PYTHON_VERSION=3.13
export SERIOUS_PYTHON_SITE_PACKAGES="$PWD/build/site-packages" SERIOUS_PYTHON_APP="$PWD/build/pyapp"
LOCK="$ROOT/apps/backend/requirements-android.lock"   # every package with its SHA-256; pip refuses any other file
flutter pub get --enforce-lockfile
# "-r -r -r FILE" is the form of the serious_python manual: its own option -r is given twice, with the values "-r" and FILE
# (both go to pip, which already runs with --only-binary :all: and the index pypi.flet.dev)
dart run serious_python:main package "$ENGINE" -p Android --compile-packages --cleanup-packages -r -r -r "$LOCK"
flutter build apk "--$MODE" --target-platform android-arm64,android-x64 --split-per-abi
