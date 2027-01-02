#!/usr/bin/env bash
# Packs the Python engine and builds the Android app with the pinned stack (docs/stack/stack-register.json).
# Usage: config/scripts/build_android.sh debug|release|journeys [engine folder]
# journeys: the test app (com.dkbondtracker.app.test) is built, installed and tested on the emulator DKBT_DEVICE;
#   with DKBT_JOURNEYS_FOR=phone it is only built, with a data folder of its own for the journeys
#   with DKBT_JOURNEYS_FOR=speed too, but with the speed test, as a profile build (DKBT_SPEED_BUILD=debug: a debug build)
#   with DKBT_JOURNEYS_FOR=walk (on this branch the way without a word) the app of walk_test.dart, which stays open for a
#   person: the phone files walk-5210.apk and walk-5211.apk, which differ only in the app number, then the emulator file
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MODE="${1:?usage: build_android.sh debug|release|journeys [engine folder]}"
[[ "$MODE" =~ ^(debug|release|journeys)$ ]] || { echo "first word must be debug, release or journeys, not $MODE"; exit 1; }
ENGINE="${2:-}"; OURS=""; if [ -z "$ENGINE" ]; then OURS=1; fi
# one fixed time for the whole build, the time of the commit: compiled Python files and the build record do not
# depend on the clock, so two builds of one commit match (Reproducible Builds; docs/build/step6-checklist-status.json)
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git -C "$ROOT" log -1 --format=%ct)}"
if [ -z "$ENGINE" ]; then   # the engine as it ships: main.py, the package backend.src, the database runner and its SQL files
  ENGINE="$ROOT/apps/frontend/build/engine"
  if [ "$MODE" = journeys ]; then ENGINE="$ENGINE-journeys"; fi   # its own folder: a release never holds the saved answers
  WAY=(); if [ "$MODE" = journeys ]; then WAY=(journeys); fi   # the same engine with saved answers in place of the websites
  python3 -B "$ROOT/config/scripts/pack_engine.py" pack "$ENGINE" "${WAY[@]}"
  printf '{"appVersion": "%s", "buildCommit": "%s", "buildTime": "%s"}\n' "${DKBT_BUILD_NAME:-$(sed -n 's/^version: \([^+]*\).*/\1/p' "$ROOT/apps/frontend/pubspec.yaml")}" \
    "$(git -C "$ROOT" rev-parse --short HEAD)" "$(date -u -d "@$SOURCE_DATE_EPOCH" +%Y-%m-%dT%H:%M:%SZ)" > "$ENGINE/build_info.json"
fi
ENGINE="$(cd "$ENGINE" && pwd)"
[ -f "$ENGINE/main.py" ] || { echo "no main.py in $ENGINE"; exit 1; }
"${JAVA_HOME:?set JAVA_HOME to a JDK 21}/bin/java" -version 2>&1 | grep -q 'version "21' || { echo "JAVA_HOME must be JDK 21"; exit 1; }
cd "$ROOT/apps/frontend"
mkdir -p build/tmp   # Gradle and pip write large temporary files; /tmp can be small
export TMPDIR="$PWD/build/tmp" JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$PWD/build/tmp"
WANT="$(cat .flutter-version)"
flutter --version --machine | grep -q "\"frameworkVersion\": \"$WANT\"" || { echo "Flutter must be $WANT"; exit 1; }
export SERIOUS_PYTHON_VERSION=3.13
export SERIOUS_PYTHON_SITE_PACKAGES="$PWD/build/site-packages" SERIOUS_PYTHON_APP="$PWD/build/pyapp"
LOCK="$ROOT/apps/backend/requirements-android.lock"   # every package with its SHA-256; pip refuses any other file
flutter pub get --offline --enforce-lockfile || flutter pub get --enforce-lockfile   # saved packages first
# "-r -r -r FILE" is the form of the serious_python manual: its own option -r is given twice, with the values "-r" and FILE
# (both go to pip, which already runs with --only-binary :all: and the index pypi.flet.dev)
MARK="$PWD/build/site-packages.done"; NO_TESTS=(--cleanup-package-files "**/test" --cleanup-package-files "**/tests")   # the test folders of the libraries stay out of the app
SUM="$(cat "$LOCK" pubspec.lock <(echo "${NO_TESTS[@]}") | sha256sum | cut -d' ' -f1)"
SKIP=(); if [ "$(cat "$MARK" 2>/dev/null)" = "$SUM" ]; then SKIP=(--skip-site-packages); else rm -f "$MARK"; fi   # same package list: keep the packages of the last build
dart run serious_python:main package "$ENGINE" -p Android --compile-packages --cleanup-packages "${NO_TESTS[@]}" "${SKIP[@]}" -r -r -r "$LOCK"
echo "$SUM" > "$MARK"
# our own code, all but the start file main.py, goes into the app compiled, by the Python that compiled the packages; the line above made the folder new
PYTHON="$(find build -path 'build/build_python_3.13.*/python/bin/python3' | sort -V | tail -1)"
[ -n "$PYTHON" ] || { rm -f "$MARK"; echo "the Python of the build is missing, start the build again"; exit 1; }
"$PYTHON" -I -B "$ROOT/config/scripts/compile_engine.py" "$SERIOUS_PYTHON_APP"
# Python itself and its bridge come from GitHub without a checksum; ours are in python-android.sha256 (new version: new list)
SUMS="$ROOT/apps/backend/python-android.sha256"; CACHE="${FLET_CACHE_DIR:-$HOME/.flet/cache}"
if [ "${WRITE_LOCKS:-}" = 1 ] && [ "$MODE" = journeys ]; then   # new packages of the test app: their checksums, to be read before they are added
  (cd android && ./gradlew -q --write-verification-metadata sha256 :app:assembleDebug -Ptarget-platform=android-x64)
  exit 0
elif [ "${WRITE_LOCKS:-}" = 1 ]; then   # after a wanted change of an Android package
  (cd android && ./gradlew -q :app:dependencies --configuration releaseRuntimeClasspath --write-locks -Ptarget-platform=android-arm64,android-x64 >/dev/null)
fi
# the release pipeline gives the version: DKBT_BUILD_NAME (2.2.6) and DKBT_BUILD_NUMBER (higher than the old app's 11)
NUMBER=(); [ -z "${DKBT_BUILD_NAME:-}" ] || NUMBER=(--build-name "$DKBT_BUILD_NAME" --build-number "${DKBT_BUILD_NUMBER:?DKBT_BUILD_NUMBER is needed with DKBT_BUILD_NAME}")
# with --no-pub Flutter leaves the test packages (integration_test) in the plugin list of a release; the lock file must stay as it is
PUB=(--no-pub); if [ "$MODE" = release ]; then PUB=(); fi
LOCKED="$(sha256sum pubspec.lock)"
apk() {
  flutter build apk "${PUB[@]}" "--$MODE" --target-platform android-arm64,android-x64 --split-per-abi "${NUMBER[@]}" || return 1
  [ "$(sha256sum pubspec.lock)" = "$LOCKED" ] || { echo "the build changed pubspec.lock: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1; }
  if [ "$MODE" = release ] && grep -q integration_test android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java; then
    echo "a test package is in the release: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1
  fi
}
engine_inside() {   # every file that the engine reads is in the finished app, or it is no build
  [ -z "$OURS" ] || python3 -B "$ROOT/config/scripts/pack_engine.py" check "$@" || { rm -rf build/app/outputs/flutter-apk; exit 1; }
}
if [ "$MODE" = journeys ]; then   # never the original app: only a release build has its app id
  FOR="${DKBT_JOURNEYS_FOR:-walk}"; OWN=(); PROCESSOR=android-x64; KIND=debug; TESTS=journeys_test
  [[ "$FOR" =~ ^(emulator|phone|speed|walk)$ ]] || { echo "DKBT_JOURNEYS_FOR must be emulator, phone, speed or walk, not $FOR"; exit 1; }
  if [ "$FOR" != emulator ]; then OWN=(--dart-define=DKBT_JOURNEYS_FOLDER=journeys); PROCESSOR="${DKBT_JOURNEYS_PROCESSOR:-android-arm64}"; fi
  if [ "$FOR" = speed ]; then KIND="${DKBT_SPEED_BUILD:-profile}"; TESTS=speed_test; fi
  [[ "$KIND" =~ ^(debug|profile)$ ]] || { echo "DKBT_SPEED_BUILD must be profile or debug, not $KIND"; exit 1; }
  OUT=build/app/outputs/flutter-apk
  one() {   # one <processor> [words for flutter]
    flutter build apk "--$KIND" --no-pub --target-platform "$1" --target "integration_test/$TESTS.dart" "${@:2}" "${OWN[@]}" --dart-define=DKBT_TEST_WITHOUT_LOCK=true
  }
  if [ "$FOR" = walk ]; then   # the emulator file comes last and is the one that is proved
    TESTS=walk_test; PROCESSOR=android-x64; NAME="${DKBT_BUILD_NAME:-3.5.1}"; LAST="${DKBT_BUILD_NUMBER:-5210}"
    [ "$LAST" -le 5210 ] || { echo "the number of the walk must be 5210 or lower, or the app from before cannot come back"; exit 1; }
    KEEP="${RUNNER_TEMP:-build}/seen"; mkdir -p "$KEEP"
    for number in 5210 5211; do
      one android-arm64 --build-name "$NAME" --build-number "$number"
      engine_inside journeys "$OUT/app-debug.apk"
      cp "$OUT/app-debug.apk" "$KEEP/walk-$number.apk"
    done
    (cd "$KEEP" && sha256sum walk-5210.apk walk-5211.apk | tee walk.sha256)
    python3 -B "$ROOT/config/scripts/walk_test.py" numbers "$KEEP/walk-5210.apk" "$KEEP/walk-5211.apk"
    NUMBER=(--build-name "$NAME" --build-number "$LAST")
  fi
  one "$PROCESSOR" "${NUMBER[@]}"
  engine_inside journeys build/app/outputs/flutter-apk/app-"$KIND".apk
  if [ "$FOR" != emulator ]; then echo "built, not started: config/scripts/journeys.sh <this apk> <installed apk>"
  else bash "$ROOT/config/scripts/journeys.sh" build/app/outputs/flutter-apk/app-debug.apk; fi
elif (cd "$CACHE" 2>/dev/null && sha256sum --quiet -c "$SUMS" 2>/dev/null); then
  DKBT_GRADLE_OFFLINE=1 apk || { echo "offline build failed, trying again with internet"; apk; }
else
  apk
fi
(cd "$CACHE" && sha256sum --quiet -c "$SUMS") || { echo "a Python file for Android is not the recorded one: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1; }
if [ "$MODE" != journeys ]; then engine_inside build/app/outputs/flutter-apk/app-*-"$MODE".apk; fi
