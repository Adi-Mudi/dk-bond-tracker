#!/usr/bin/env bash
# Packs the Python engine and builds the Android app with the pinned stack (docs/stack/stack-register.json).
# Usage: config/scripts/build_android.sh release|test|debug|journeys [engine folder]
#        config/scripts/build_android.sh finished
# Three apps of one code, without any edit of it (ADR-0074), each with its own id, name, icon and ribbon:
#   release  the real app, com.dkbondtracker.app                         app-<processor>-release.apk
#   test     the TEST app, com.dkbondtracker.app.test, made like release app-<processor>-test.apk
#   debug    the DEV app, com.dkbondtracker.app.dev, only for tests      app-<processor>-debug.apk
# journeys: the test app (com.dkbondtracker.app.test) is built, installed and tested on the emulator DKBT_DEVICE;
#   the same app with the real id stands beside it as real-id.apk, only for the lock test on the emulator
#   with DKBT_JOURNEYS_FOR=phone it is only built, with a data folder of its own for the journeys
#   with DKBT_JOURNEYS_FOR=speed too, but with the speed test, as a profile build (DKBT_SPEED_BUILD=debug: a debug build)
# finished: both finished files for the emulator DKBT_DEVICE, with the saved answers, are built, compared and started: who has a lock.
#   It is the short part, made to run before the long one. journeys runs it too, at its end, unless DKBT_FINISHED_APPS=before
# DKBT_PROCESSORS: android-arm64,android-x64 (both, the usual way) or only one of them, for release, test and debug: which
#   files stay. Gradle always builds both, because gradle.lockfile names the parts of both and has to stay as strict as it is
# DKBT_SAVED_ANSWERS=1: release or test for the emulator, with the saved answers of the journeys in place of the websites. The
#   files have names of their own, app-<processor>-release-saved.apk and app-<processor>-test-saved.apk; no release takes them
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MODE="${1:?usage: build_android.sh release|test|debug|journeys|finished [engine folder]}"
if [ "$MODE" = finished ]; then   # compiled as a release: what only a release does is seen nowhere else
  [[ "${DKBT_DEVICE:-}" == emulator-* ]] || { echo "the finished apps are started only on an emulator, not on ${DKBT_DEVICE:-no device}"; exit 1; }
  for app in test release; do DKBT_SAVED_ANSWERS=1 DKBT_PROCESSORS=android-x64 bash "$ROOT/config/scripts/build_android.sh" "$app"; done
  cd "$ROOT/apps/frontend"; APKS=build/app/outputs/flutter-apk
  # the TEST app is the real app but for its id, name, icon and ribbon, or its trial says nothing about the real app
  python3 -B "$ROOT/config/scripts/check_built_app.py" --pair --saved "$APKS/app-x86_64-release-saved.apk" "$APKS/app-x86_64-test-saved.apk"
  bash "$ROOT/config/scripts/journeys.sh" "$APKS/app-x86_64-test-saved.apk" finished "$APKS/app-x86_64-release-saved.apk"
  exit 0
fi
[[ "$MODE" =~ ^(release|test|debug|journeys)$ ]] || { echo "first word must be release, test, debug, journeys or finished, not $MODE"; exit 1; }
PROCESSORS="${DKBT_PROCESSORS:-android-arm64,android-x64}"
[[ "$PROCESSORS" =~ ^(android-arm64|android-x64|android-arm64,android-x64)$ ]] || { echo "DKBT_PROCESSORS must be android-arm64, android-x64 or both, not $PROCESSORS"; exit 1; }
SAVED=""; if [ "${DKBT_SAVED_ANSWERS:-}" = 1 ]; then SAVED=1; fi
if [ -n "$SAVED" ] && [[ ! "$MODE" =~ ^(release|test)$ ]]; then echo "DKBT_SAVED_ANSWERS is only for release and test"; exit 1; fi
WORD="$MODE${SAVED:+-saved}"   # what check_built_app.py compares the file with, and the end of its name
WAY=(); if [ "$MODE" = journeys ] || [ -n "$SAVED" ]; then WAY=(journeys); fi   # the same engine with saved answers in place of the websites
ENGINE="${2:-}"; OURS=""; if [ -z "$ENGINE" ]; then OURS=1; fi
# one fixed time for the whole build, the time of the commit: compiled Python files and the build record do not
# depend on the clock, so two builds of one commit match (Reproducible Builds; docs/build/step6-checklist-status.json)
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git -C "$ROOT" log -1 --format=%ct)}"
if [ -z "$ENGINE" ]; then   # the engine as it ships: main.py, the package backend.src, the database runner and its SQL files
  ENGINE="$ROOT/apps/frontend/build/engine"
  if [ "${#WAY[@]}" -gt 0 ]; then ENGINE="$ENGINE-journeys"; fi   # its own folder: a release never holds the saved answers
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
  (cd android && ./gradlew -q --write-verification-metadata sha256 :app:assembleTrialDebug -Ptarget-platform=android-x64)
  exit 0
elif [ "${WRITE_LOCKS:-}" = 1 ]; then   # after a wanted change of an Android package
  for app in real trial; do
    (cd android && ./gradlew -q :app:dependencies --configuration "${app}ReleaseRuntimeClasspath" --write-locks -Ptarget-platform=android-arm64,android-x64 >/dev/null)
  done
fi
# the release pipeline gives the version: DKBT_BUILD_NAME (2.2.6) and DKBT_BUILD_NUMBER (higher than the old app's 11)
NUMBER=(); [ -z "${DKBT_BUILD_NAME:-}" ] || NUMBER=(--build-name "$DKBT_BUILD_NAME" --build-number "${DKBT_BUILD_NUMBER:?DKBT_BUILD_NUMBER is needed with DKBT_BUILD_NAME}")
# with --no-pub Flutter leaves the test packages (integration_test) in the plugin list of a release; the lock file must stay as it is
PUB=(--no-pub); if [ "$MODE" = release ] || [ "$MODE" = test ]; then PUB=(); fi
APKS=build/app/outputs/flutter-apk
LOCKED="$(sha256sum pubspec.lock)"
case "$MODE" in release) APP=real; KIND=release;; test) APP=trial; KIND=release;; debug) APP=dev; KIND=debug;; *) APP=trial; KIND=debug;; esac
apk() {
  local processor
  rm -f "$APKS"/app-*-"$WORD".apk
  flutter build apk "${PUB[@]}" --flavor "$APP" "--$KIND" --target-platform android-arm64,android-x64 --split-per-abi "${NUMBER[@]}" || return 1
  # the word of the flavour goes out of the name: app-release.yml, make_notice.py and security.sh know the real app by the old one
  for processor in arm64-v8a x86_64; do
    mv "$APKS/app-$processor-$APP-$KIND.apk" "$APKS/app-$processor-$WORD.apk" || return 1
  done
  [[ "$PROCESSORS" == *android-arm64* ]] || rm "$APKS/app-arm64-v8a-$WORD.apk"
  [[ "$PROCESSORS" == *android-x64* ]] || rm "$APKS/app-x86_64-$WORD.apk"
  [ "$(sha256sum pubspec.lock)" = "$LOCKED" ] || { echo "the build changed pubspec.lock: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1; }
  if [ "$KIND" = release ] && grep -q integration_test android/app/src/main/java/io/flutter/plugins/GeneratedPluginRegistrant.java; then
    echo "a test package is in the release: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1
  fi
}
engine_inside() {   # every file that the engine reads is in the finished app, or it is no build
  [ -z "$OURS" ] || python3 -B "$ROOT/config/scripts/pack_engine.py" check "$@" || { rm -rf build/app/outputs/flutter-apk; exit 1; }
}
if [ "$MODE" = journeys ]; then
  FOR="${DKBT_JOURNEYS_FOR:-emulator}"; OWN=(); PROCESSOR=android-x64; TESTS=journeys_test
  [[ "$FOR" =~ ^(emulator|phone|speed)$ ]] || { echo "DKBT_JOURNEYS_FOR must be emulator, phone or speed, not $FOR"; exit 1; }
  if [ "$FOR" != emulator ]; then OWN=(--dart-define=DKBT_JOURNEYS_FOLDER=journeys); PROCESSOR="${DKBT_JOURNEYS_PROCESSOR:-android-arm64}"; fi
  if [ "$FOR" = speed ]; then KIND="${DKBT_SPEED_BUILD:-profile}"; TESTS=speed_test; fi
  [[ "$KIND" =~ ^(debug|profile)$ ]] || { echo "DKBT_SPEED_BUILD must be profile or debug, not $KIND"; exit 1; }
  # the older app of update_test.sh is built by this script inside its own source, which has no flavours: its debug build is the TEST app
  FLAVOURS=""; if grep -q productFlavors android/app/build.gradle.kts; then FLAVOURS=1; fi
  journeys_app() {   # journeys_app <flavour>
    local flavour=(); if [ -n "$FLAVOURS" ]; then flavour=(--flavor "$1"); fi
    flutter build apk "${flavour[@]}" "--$KIND" --no-pub --target-platform "$PROCESSOR" --target "integration_test/$TESTS.dart" "${NUMBER[@]}" "${OWN[@]}"
    [ -z "$FLAVOURS" ] || mv "$APKS/app-$1-$KIND.apk" "$APKS/app-$KIND.apk"
    engine_inside journeys "$APKS/app-$KIND.apk"
  }
  rm -f "$APKS/real-id.apk"
  trap '[ $? = 0 ] || rm -f "$APKS/real-id.apk"' EXIT   # a good run leaves it for the finger test of update_test.sh, which deletes it
  if [ "$FOR" = emulator ]; then
    [[ "${DKBT_DEVICE:-}" == emulator-* ]] || { echo "the app with the real id is built only for an emulator, not for ${DKBT_DEVICE:-no device}"; exit 1; }
    journeys_app real
    mv "$APKS/app-$KIND.apk" "$APKS/real-id.apk"
    [ -z "$OURS" ] || python3 -B "$ROOT/config/scripts/check_built_app.py" --lock --as real-id "$APKS/real-id.apk"
  fi
  journeys_app trial
  # the look does not exist in the source of the older app either
  [ -z "$OURS" ] || python3 -B "$ROOT/config/scripts/check_built_app.py" --lock --as journeys "$APKS/app-$KIND.apk" || { rm -rf "$APKS"; exit 1; }
  if [ "$FOR" != emulator ]; then echo "built, not started: config/scripts/journeys.sh <this apk> <installed apk>"
  else
    bash "$ROOT/config/scripts/journeys.sh" build/app/outputs/flutter-apk/app-debug.apk
    if [ -n "$OURS" ]; then
      if [ "${DKBT_FINISHED_APPS:-}" = before ]; then echo "the finished apps were started before, by: build_android.sh finished"
      else bash "$ROOT/config/scripts/build_android.sh" finished; fi
    fi
  fi
elif (cd "$CACHE" 2>/dev/null && sha256sum --quiet -c "$SUMS" 2>/dev/null); then
  DKBT_GRADLE_OFFLINE=1 apk || { echo "offline build failed, trying again with internet"; apk; }
else
  apk
fi
(cd "$CACHE" && sha256sum --quiet -c "$SUMS") || { echo "a Python file for Android is not the recorded one: do not use this build"; rm -rf build/app/outputs/flutter-apk; exit 1; }
if [ "$MODE" != journeys ]; then
  engine_inside "${WAY[@]}" build/app/outputs/flutter-apk/app-*-"$WORD".apk
  python3 -B "$ROOT/config/scripts/check_built_app.py" --lock --as "$WORD" build/app/outputs/flutter-apk/app-*-"$WORD".apk || { rm -rf build/app/outputs/flutter-apk; exit 1; }
fi
