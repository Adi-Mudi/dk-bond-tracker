#!/usr/bin/env bash
# Start time, page times and frame times of the TEST app in release mode: the app before the audit and the app now.
# Usage: measure.sh <device> <folder> <apk of the TEST app that is installed now | none>
#   folder: before.apk after.apk before.db after.db, all four of one run; the numbers go to <folder>/numbers.txt
# "none" is only for an emulator. On a phone it changes ONLY com.dkbondtracker.app.test and one folder of that app on the
# shared storage; the bonds and secrets of the TEST app stay, and the TEST app comes back at the end, also after a failure.
# Nothing is ever uninstalled or cleared, no setting is changed, and the real app is only looked at.
set -euo pipefail
export DEVICE="${1:?device}"; W="$(realpath "${2:?folder}")"; KEPT="${3:?installed apk or none}"
A() { local code=0; timeout -k 5 180 adb -s "$DEVICE" "$@" < /dev/null || code=$?; [ "$code" != 124 ] || echo "NO ANSWER in 3 minutes: adb $*" >&2; return "$code"; }
APP=com.dkbondtracker.app.test REAL=com.dkbondtracker.app
GIVEN=/sdcard/Android/data/$APP/files/page-times
OUT="$W/numbers.txt"; : > "$OUT"; mkdir -p "$W/logs"
stop() { echo "STOP: $*"; exit 1; }
say() { echo "--- $*"; }
sum() { sha256sum "$1" | cut -d' ' -f1; }
installed() { A shell "sha256sum \$(pm path $APP | sed s/package://)" | cut -d' ' -f1; }
private() { A shell "run-as $APP sh -c 'sha256sum files/*.db* shared_prefs/* 2>/dev/null; true'"; }
real() { A shell "dumpsys package $REAL" | grep -E 'versionCode|lastUpdateTime' || true; }
AAPT="$(find "${ANDROID_HOME:?ANDROID_HOME is needed}/build-tools" -name aapt2 | sort -V | tail -1)"
say "the two measuring apps are looked at: TEST app, release mode, bonds there"
for one in before after; do
  [[ "$("$AAPT" dump badging "$W/$one.apk" | head -1)" == "package: name='$APP' "* ]] || stop "$one.apk is not the TEST app"
  if "$AAPT" dump badging "$W/$one.apk" | grep -q application-debuggable; then stop "$one.apk is no release build"; fi
  [ -s "$W/$one.db" ] || stop "$one.db is missing"
done
BEFORE="" REALLY="$(real)"
if [ "$KEPT" = none ]; then
  [[ "$(A shell 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DEVICE is no emulator: name the installed apk"
else
  KEPT="$(realpath "$KEPT")"
  say "cable, battery, screen and the installed TEST app are checked; nothing is changed yet"
  [ "$(A get-state)" = device ] || stop "the phone does not answer"
  power="$(A shell dumpsys battery | tr -d '\r')"
  level="$(sed -n 's/^ *level: //p' <<< "$power" | head -1)"
  grep -qE '(USB|AC) powered: true' <<< "$power" || stop "the cable gives no power"
  [ "$level" -gt 50 ] || stop "the battery has only $level %"
  echo "battery $level %, on the cable"
  [ "$(installed)" = "$(sum "$KEPT")" ] || stop "$KEPT is not the TEST app that is installed now"
  SIGNER="$(dirname "$AAPT")/apksigner"
  who() { "$SIGNER" verify --print-certs "$1" 2>/dev/null | sed -n 's/^.*certificate SHA-256 digest: //p' | sort -u; }   # the newer tool writes other words before it
  THEIRS="$(who "$KEPT")"; [[ "$THEIRS" =~ ^[0-9a-f]{64}$ ]] || { "$SIGNER" verify --print-certs "$KEPT" | head -5; stop "the signature of the TEST app cannot be read"; }
  for one in before after; do
    [ "$(who "$W/$one.apk")" = "$THEIRS" ] || stop "$one.apk has another signature than the TEST app"
  done
  A shell "run-as $APP id" >/dev/null || stop "the TEST app cannot be looked into"
  A shell dumpsys power | grep 'mWakefulness=Awake' >/dev/null || stop "the screen is off"
  if A shell dumpsys window | grep -E 'mDreamingLockscreen=true|isKeyguardShowing=true' >/dev/null; then stop "unlock the phone first"; fi
  [[ "$(A shell settings get global stay_on_while_plugged_in | tr -d '\r')" =~ ^[1-9][0-9]*$ ]] || stop "switch on 'Stay awake' in the developer options"
  A shell am force-stop "$APP"
  say "the SHA-256 of the bonds and secrets of the TEST app is taken"
  BEFORE="$(private)"
  [ -n "$BEFORE" ] || stop "no files of the TEST app were seen, so nobody could prove that they stay"
fi
back() {
  local code=$?
  trap - EXIT
  A shell am force-stop "$APP" || true
  A shell "rm -rf $GIVEN" || code=1
  if [ "$KEPT" != none ]; then
    say "the TEST app of before comes back, and its bonds and secrets are compared"
    A install -r "$KEPT" || code=1
    A shell "run-as $APP rm -rf files/journeys" || code=1
    if [ "$(installed)" = "$(sum "$KEPT")" ]; then echo "the TEST app is back, the same file as before"; else echo "the TEST app is NOT back: adb -s $DEVICE install -r $KEPT"; code=1; fi
    if [ "$(private)" = "$BEFORE" ]; then echo "the bonds and secrets of the TEST app are unchanged"; else echo "the bonds or secrets of the TEST app CHANGED"; code=1; fi
  fi
  if [ "$(real)" = "$REALLY" ]; then echo "the real app was not touched"; else echo "the real app CHANGED"; code=1; fi
  echo "code $code"; exit "$code"
}
trap back EXIT
part() {   # part <before|after> <name> <turn>
  local said="" pid tapped end=none log="$W/logs/$1-$2-$3.txt"
  A shell am force-stop "$APP"
  A shell "echo $2 500 > $GIVEN/part"
  A logcat -c
  tapped="$(A shell "date +%s%3N; am start -W -n $APP/com.dkbondtracker.app.MainActivity" | tr -d '\r')"
  sleep 1; pid="$(A shell pidof "$APP" | tr -d '\r')" || stop "$1 $2 did not start"
  for _ in $(seq 1 200); do
    said="$(A logcat -d -v raw --pid="$pid" -s flutter:V | tr -d '\r')"
    if [[ "$said" == *"All tests passed!"* ]]; then end=passed; break; fi
    if [[ "$said" == *"Some tests failed"* ]]; then end=failed; break; fi
    [ -n "$(A shell pidof "$APP" || true)" ] || { end=closed; break; }
    sleep 2
  done
  printf '%s\n%s\n' "$tapped" "$said" > "$log"
  [ "$end" = passed ] || { tail -40 "$log"; A logcat -d -t 300 > "$log.all" || true; stop "$1 $2 turn $3 ended: $end"; }
  [[ "$said" == *"SPEED mode release"* ]] || stop "not in release mode"
  if [ "$2" = start ]; then
    local at; at="$(head -1 <<< "$tapped")"
    echo "$1 start $3 window $(sed -n 's/^TotalTime: //p' <<< "$tapped") menu $(($(sed -n 's/.*SPEED menuAt //p' <<< "$said") - at)) card $(($(sed -n 's/.*SPEED cardAt //p' <<< "$said") - at))" | tee -a "$OUT"
  else
    sed -n "s/.*SPEED /$1 $2 $3 /p" <<< "$said" | { grep -v ' mode release' || true; } | tee -a "$OUT"   # deleting the bonds gives no number
  fi
}
for app in before after; do
  say "the TEST app '$app' is installed over it, its invented bonds go into a folder of their own"
  A install -r "$W/$app.apk"
  A shell "mkdir -p $GIVEN"
  A push "$W/$app.db" "$GIVEN/bonds.db" >/dev/null
  part $app put 0
  say "$app: six cold starts, the first warms up"
  for turn in 0 1 2 3 4 5; do part $app start $turn; done    # turn 0 warms up and does not count
  say "$app: five times through the whole list of 500 bonds"
  for turn in 1 2 3 4 5; do part $app scroll $turn; done
  say "$app: every question of the pages, sort, filter, Details"
  part $app pages 1
  say "$app: the invented bonds are deleted"
  part $app away 0
done
echo "everything is measured: $OUT"
