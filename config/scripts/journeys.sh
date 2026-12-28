#!/usr/bin/env bash
# Runs the journeys of apps/frontend/integration_test/journeys_test.dart on a device, one start of the app for each part.
# Usage: config/scripts/journeys.sh <apk of the test app>   (DKBT_DEVICE names the device; build_android.sh journeys calls it)
# Only an emulator: the parts turn the network off and start with an empty test app.
set -euo pipefail
APK="${1:?usage: journeys.sh <apk>}"
PHONE=(adb -s "${DKBT_DEVICE:?DKBT_DEVICE is needed}")
APP=com.dkbondtracker.app.test   # never the original app
[[ "$("${PHONE[@]}" shell 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || { echo "$DKBT_DEVICE is no emulator"; exit 1; }
network() { "${PHONE[@]}" shell "svc wifi $1; svc data $1"; }
trap 'network enable' EXIT

start() {   # start <part>: the app says in its log how the part ended
  "${PHONE[@]}" shell am force-stop "$APP"
  "${PHONE[@]}" shell "run-as $APP sh -c 'mkdir -p files && echo $1 > files/journey-part'"
  "${PHONE[@]}" logcat -c
  "${PHONE[@]}" shell am start -W -n "$APP/com.dkbondtracker.app.MainActivity" >/dev/null
  PROCESS="$("${PHONE[@]}" shell pidof "$APP" | tr -d '\r')"
  [[ "$PROCESS" =~ ^[0-9]+$ ]] || { echo "part $1 did not start"; exit 1; }
}
# Only the lines of this start: Android 9 may keep lines of the part before, although the log was cleared.
log() { "${PHONE[@]}" logcat -d -v raw --pid="$PROCESS" -s flutter:V; }
running() { [ -n "$("${PHONE[@]}" shell pidof "$APP" | tr -d '\r')" ]; }
finish() {   # finish <part> passed|closed: waits at most 10 minutes for that end
  local end=none said=""
  for _ in $(seq 1 300); do
    sleep 2
    said="$(log)"
    if [[ "$said" == *"All tests passed!"* ]]; then end=passed; break; fi
    if [[ "$said" == *"Some tests failed"* ]]; then end=failed; break; fi
    if ! running; then end=closed; said="$(log)"; break; fi
  done
  if [ "$end" = closed ] && [[ "$said" != *"JOURNEYS: the app is closed now"* ]]; then end=crashed; fi
  echo "=== part $1: $end"; echo "$said"
  [ "$end" = "$2" ] || { echo "part $1 should have $2, but it ended: $end"; exit 1; }
}

"${PHONE[@]}" install -r "$APK"
"${PHONE[@]}" shell "run-as $APP sh -c 'rm -rf files databases shared_prefs'"
start 1; finish 1 passed
network disable; start 2; finish 2 passed; network enable
start 3; finish 3 closed
start 4; finish 4 passed
echo "all journeys passed"
