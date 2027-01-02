#!/usr/bin/env bash
# Runs the journeys of apps/frontend/integration_test/journeys_test.dart on a device, one start of the app for each part.
# Usage: config/scripts/journeys.sh <apk of the journeys>                    an emulator, with an empty test app
#        config/scripts/journeys.sh <apk of the journeys> <installed apk>    a phone: the bonds of the test app stay
#        config/scripts/journeys.sh <apk of the journeys> older <older apk>  an emulator: update of an older app with data, then the finger
#        config/scripts/journeys.sh <finished TEST app> finished <finished real app>    an emulator: who has a lock (FEAT-236 XC-9)
# With DKBT_SPEED=<folder of phone_data.py> the second way measures the speed of the Watchlist (speed_test.dart) instead
# and keeps the logs of the app and of the engine in <that folder>/logs.
# DKBT_DEVICE names the device. On a phone the journeys have a data folder of their own, the network stays on, and the
# installed test app comes back at the end, also after a failure. Nothing is ever uninstalled.
set -euo pipefail
APK="${1:?usage: journeys.sh <apk of the journeys> [installed apk]}"
KEPT="${2:-}"; OLDER=""
FINISHED=""; if [ "$KEPT" = finished ]; then KEPT=""; FINISHED="${3:?name the finished real app}"; fi
if [ "$KEPT" = older ]; then KEPT=""; OLDER="${3:?name the older apk}"; fi
: "${DKBT_DEVICE:?DKBT_DEVICE is needed}"
# No command waits for ever for a phone that does not answer. --foreground: adb may read the terminal.
within() {   # within <seconds> <words for adb>
  local limit="$1" code=0; shift
  timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?
  if [ "$code" = 124 ] || [ "$code" = 137 ]; then
    echo "the phone gave no answer in $limit seconds: adb $*" >&2
    [ -n "${ASIDE:-}" ] || where </dev/null >&2 || true
  fi
  return "$code"
}
verifier() {   # only on an emulator: who may look at an app, or ask about it, before it is installed (#597)
  # shellcheck disable=SC2016 # the phone puts the values in
  within 10 shell 'for one in package_verifier_enable verifier_verify_adb_installs package_verifier_user_consent; do echo "$one: $(settings get global $one)"; done; dumpsys package verifiers | head -n 12' </dev/null || true
}
where() {   # after a command that reached its limit: is the phone silent, full, or does only its installer stand still?
  local code=0 ASIDE=1   # within is asked again in here, and then it says only its own line
  echo "--- where the phone stands: memory, disk, how much of the app file is there"
  within 5 shell 'grep -E "^(MemFree|MemAvailable|SwapFree):" /proc/meminfo; df -h /data; uptime; ls -l /data/local/tmp/journeys.apk' || code=$?
  if [ "$code" -ge 124 ]; then echo "--- the phone answers nothing at all"; return; fi
  if [ -z "${EMULATOR:-}" ]; then   # it can be the phone of a person: no word and no picture of its page, no list of its apps
    echo "--- this device is not known to be an emulator, so nothing of its page is shown"
    echo "--- look at the phone: a question can wait there for an answer, for example of Google Play Protect"
  else
    echo "--- who looks at an app before it is installed"; verifier
    echo "--- the words on the page"
    within 20 shell 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' | grep -oE ' (text|content-desc)="[^"]+"' | head -n 30 || true
    if [ -n "${SEEN:-}" ]; then
      mkdir -p "$SEEN"; within 10 exec-out screencap -p > "$SEEN/zz-where.png" || true
      if [ -s "$SEEN/zz-where.png" ]; then echo "--- a picture of the page is kept: zz-where.png"; else echo "--- the phone gave no picture"; fi
    fi
    echo "--- open installations"; within 5 shell 'dumpsys package installs | head -n 40' || true
    echo "--- the last lines of the package manager"
    within 5 logcat -d -v time -s PackageManager:V PackageInstaller:V PackageInstallerSession:V PackageManagerShellCommand:V \
      installd:V dex2oat:V DefContainer:V StorageManagerService:V vold:V lowmemorykiller:V ActivityManager:W | tail -n 40 || true
  fi
  echo "--- end"
}
EMULATOR=""   # only_an_emulator fills it, after the device has said so
PHONE=(within 60)
SLOW=(within 300)   # an installation, a start of the app, a whole database
# The same as adb install --no-streaming, in steps of its own, so that a phone that stands still names the step (#597).
put_app() {   # put_app <apk>: an update that keeps the data; nothing is tried a second time
  local file=/data/local/tmp/journeys.apk step="step 1 of 2, bringing the file to the phone" code=0 said=""
  "${SLOW[@]}" push "$1" "$file" || code=$?
  if [ "$code" = 0 ]; then
    step="step 2 of 2, installing the file that is on the phone"
    said="$("${SLOW[@]}" shell pm install -r "$file")" || code=$?
    echo "$said"
    if [ "$code" = 0 ] && ! grep -q '^Success' <<< "$said"; then code=1; fi
  fi
  ASIDE=1 "${PHONE[@]}" shell rm -f "$file" || echo "the file $file is still on the phone" >&2
  [ "$code" = 0 ] || echo "the app is not installed: $step" >&2
  return "$code"
}
APP=com.dkbondtracker.app.test   # the original app only for the lock test, on an emulator
FOLDER=files; [ -z "$KEPT" ] || FOLDER=files/journeys   # as DKBT_JOURNEYS_FOLDER in build_android.sh
stop() { echo "STOP: $*"; exit 1; }
inside() { "${PHONE[@]}" shell "run-as $APP sh -c '$1'"; }
sum() { sha256sum "$1" | cut -d' ' -f1; }
installed() { "${PHONE[@]}" shell "sha256sum \$(pm path $APP | sed s/package://)" | cut -d' ' -f1; }
private() { inside 'sha256sum files/*.db* shared_prefs/* 2>/dev/null; true'; }   # the bonds and the secrets of the test app
network() { "${PHONE[@]}" shell "svc wifi $1; svc data $1"; }

shown_page() { "${PHONE[@]}" shell 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' 2>/dev/null || true; }
place_of() {   # place_of <page> <words>: the middle of the first button with exactly one of these words
  python3 -c '
import re, sys
for node in re.findall(r"<node [^>]*>", sys.argv[1]):
    words = re.findall(r" (?:text|content-desc)=\"([^\"]*)\"", node)   # Flutter tells its words as content-desc
    text = next((one.strip().lower() for one in words if one.strip()), "")
    box = re.search(r"bounds=\"\[(\d+),(\d+)\]\[(\d+),(\d+)\]\"", node)
    if text in sys.argv[2].split("|") and box:
        left, top, right, bottom = map(int, box.groups())
        print((left + right) // 2, (top + bottom) // 2)
        break' "$1" "$2"
}
# The emulator starts while the app is built on the same machine, so its System UI can be late. Android then lays a
# message over every page until somebody answers it. Only this one message is answered, and only with "Wait".
answered() {   # answered <page>: true when that message was there; the same message about our own app is a fault
  local said place
  said="$(grep -oE ' text="[^"]*(t responding|keeps stopping|has stopped)"' <<< "$1" | head -1 || true)"
  [[ "$said" != *"Bond Alert"* ]] || stop "Android says:$said"
  [ "$said" = " text=\"System UI isn't responding\"" ] || return 1
  place="$(place_of "$1" wait)"
  [ -n "$place" ] || stop "the message of the System UI has no button to wait"
  echo "the System UI of the emulator was late: Wait"
  "${PHONE[@]}" shell "input tap $place"
}
calm() {   # before each step on an emulator
  local end=$((SECONDS + 300))
  for _ in $(seq 1 30); do
    [ "$SECONDS" -lt "$end" ] || break
    if ! answered "$(shown_page)"; then return; fi
    sleep 2
  done
  stop "the System UI of the emulator does not answer"
}

start() {   # start <part>: the app says in its log how the part ended
  "${PHONE[@]}" shell am force-stop "$APP"
  calm
  inside "mkdir -p $FOLDER && echo $1 > $FOLDER/journey-part"
  "${PHONE[@]}" logcat -c
  TAPPED="$("${SLOW[@]}" shell "date +%s%3N; am start -W -n $APP/com.dkbondtracker.app.MainActivity >/dev/null" | tr -d '\r')"
  PROCESS="$("${PHONE[@]}" shell pidof "$APP" | tr -d '\r')"
  [[ "$PROCESS" =~ ^[0-9]+$ ]] || stop "part $1 did not start"
}
# Only the lines of this start: Android 9 may keep lines of the part before, although the log was cleared.
log() { "${PHONE[@]}" logcat -d -v raw --pid="$PROCESS" -s flutter:V; }
running() { [ -n "$("${PHONE[@]}" shell pidof "$APP" | tr -d '\r')" ]; }
SEEN="${RUNNER_TEMP:+$RUNNER_TEMP/seen}"   # journey-tests.yml keeps this folder, and its 12 last names
pictures() {   # pictures <log>: the app says when a page is ready for its picture, and waits
  local name
  while read -r name; do
    if [ -z "$SEEN" ] || [ -s "$SEEN/zz-$name.png" ]; then continue; fi
    mkdir -p "$SEEN"; "${PHONE[@]}" exec-out screencap -p < /dev/null > "$SEEN/zz-$name.png"; echo "picture $name"
  done < <(sed -n 's/.*JOURNEYS: picture \([a-z0-9-]*\).*/\1/p' <<< "$1")
}
finish() {   # finish <part> passed|closed: waits at most 10 minutes for that end
  local end=none said=""
  for _ in $(seq 1 300); do
    sleep 2
    said="$(log)"
    pictures "$said"
    if [[ "$said" == *"All tests passed!"* ]]; then end=passed; break; fi
    if [[ "$said" == *"Some tests failed"* ]]; then end=failed; break; fi
    if ! running; then end=closed; said="$(log)"; break; fi
  done
  if [ "$end" = closed ] && [[ "$said" != *"JOURNEYS: the app is closed now"* ]]; then end=crashed; fi
  echo "=== part $1: $end"; echo "$said"
  [ "$end" = "$2" ] || { echo "part $1 should have $2, but it ended: $end"; exit 1; }
}

killed() {   # killed <part>: Android itself ends the app in the background, as it does when it needs memory
  for _ in $(seq 1 120); do
    if [[ "$(log)" == *"JOURNEYS: the app is closed now"* ]]; then break; fi
    if [[ "$(log)" == *"Some tests failed"* ]] || ! running; then break; fi   # finish says why
    sleep 2
  done
  if [[ "$(log)" == *"JOURNEYS: the app is closed now"* ]]; then
    "${PHONE[@]}" shell input keyevent HOME
    for _ in $(seq 1 30); do   # am kill ends only an app that is not in use
      sleep 2
      "${PHONE[@]}" shell am kill "$APP"
      if ! running; then echo "Android ended the app in the background"; break; fi
    done
  fi
  finish "$1" closed
}

only_an_emulator() {
  [[ "$("${PHONE[@]}" shell 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DKBT_DEVICE is no emulator: name the installed apk too"
  EMULATOR=1
}
on_emulator() {
  only_an_emulator
  trap 'network enable' EXIT
  within 120 shell am wait-for-broadcast-idle >/dev/null 2>&1 || true   # the work after the start of Android
  echo "--- who looks at an app before it is installed"; verifier
  put_app "$APK"
  inside 'rm -rf files databases shared_prefs'
}

data() { python3 -B "$(dirname "$0")/../../apps/backend/tests/update_data.py" "$@"; }
bought() { python3 -B "$(dirname "$0")/../../apps/backend/tests/bought_data.py" "$@"; }
pull() {   # pull <name>: the database of the stopped app, with what it has not yet moved into the main file
  "${SLOW[@]}" exec-out run-as "$APP" cat "files/$1.db" > "$WORK/$2.db"
  if inside "test -s files/$1.db-wal"; then "${SLOW[@]}" exec-out run-as "$APP" cat "files/$1.db-wal" > "$WORK/$2.db-wal"; fi
}
older_app() {   # the older app with bonds, a second broker, an own value and an alert
  only_an_emulator
  WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
  "${PHONE[@]}" shell am force-stop "$APP"
  put_app "$OLDER"
  inside 'rm -rf files databases shared_prefs'
  calm
  "${SLOW[@]}" shell am start -W -n "$APP/com.dkbondtracker.app.MainActivity" >/dev/null
  for _ in $(seq 1 60); do if inside 'test -s files/journey-nonce'; then break; fi; sleep 2; done
  DKBT_NONCE="$(inside 'cat files/journey-nonce')" || stop "the older app did not start its engine"
  export DKBT_NONCE
  "${PHONE[@]}" forward tcp:5055 tcp:5000 >/dev/null
  data fill 5055
  inside 'echo "{\"lowered\": [\"INE000X07011\"]}" > files/journey.json'
  data lower 5055
  "${PHONE[@]}" forward --remove tcp:5055
  "${PHONE[@]}" shell am force-stop "$APP"
  pull bonds before
  bought add "$WORK/before.db"   # a goal, a bought bond and its payments, which the older app could not make by itself
  python3 -c 'import sqlite3, sys; sqlite3.connect(sys.argv[1]).execute("PRAGMA wal_checkpoint(TRUNCATE)")' "$WORK/before.db"
  inside 'rm -f files/bonds.db-wal files/bonds.db-shm'
  "${PHONE[@]}" shell -T "run-as $APP sh -c 'cat > files/bonds.db'" < "$WORK/before.db"
  [ "$(inside 'sha256sum files/bonds.db' | cut -d' ' -f1)" = "$(sum "$WORK/before.db")" ] || stop "the bought bond did not arrive whole"
  echo "source files of the engine in the older app: $(inside 'find files/flet/app -name \*.py' | grep -c .)"
}
again() {   # the app of today is installed over itself: the goals, bonds and payments of today stay
  "${PHONE[@]}" shell am force-stop "$APP"
  pull bonds today
  put_app "$APK"
  start 14; finish 14 passed
  "${PHONE[@]}" shell am force-stop "$APP"
  pull bonds later
  bought same "$WORK/today.db" "$WORK/later.db"
}
update() {
  local copy left
  older_app
  put_app "$APK"
  start 5; finish 5 passed
  "${PHONE[@]}" shell am force-stop "$APP"
  inside 'test -f files/flet/app/backend/src/app.pyc' || stop "the engine of today is not in the app"
  left="$(inside 'find files/flet/app -name \*.py | grep -vx files/flet/app/main.py; true')"
  [ -z "$left" ] || stop "source files of the older app are left: $left"
  pull bonds after
  copy="$(inside 'ls files' | tr -d '\r' | sed -n 's/^\(bonds\.before-v[0-9]*\)\.db$/\1/p')"
  [ -n "$copy" ] || stop "the update left no safety copy"
  pull "$copy" copy
  data compare "$WORK/before.db" "$WORK/after.db" "$WORK/copy.db"
  start 15; finish 15 passed
  start 6; finish 6 passed
  start 12; finish 12 passed
  again
  echo "the update kept everything"
  rm -rf "$WORK"
  finger_test   # last, so that no journey and no update waits for the pages of Android
}

# The app lock with the real unlock window of Android. The emulator gets a PIN and one finger; a finger that it does not
# know must not open the app, and the known one must. A phone of a person keeps its own fingers.
PIN=1111; KNOWN=1; STRANGER=9
touch_with() { "${PHONE[@]}" emu finger touch "$1" >/dev/null; sleep 1; "${PHONE[@]}" emu finger remove >/dev/null; }
fingers() {   # fingers count|accept|reject: the number that Android itself keeps
  "${PHONE[@]}" shell dumpsys fingerprint | tr -d ' \r' | grep -oE "\"$1\":[0-9]+" | head -1 | cut -d: -f2 || true
}
enroll() {   # the pages of Android differ between its versions, so each page is read and answered
  local seen place end=$((SECONDS + 600))
  "${PHONE[@]}" shell locksettings set-pin "$PIN"
  "${SLOW[@]}" shell am start -W -a android.settings.FINGERPRINT_ENROLL >/dev/null
  for _ in $(seq 1 60); do
    [ "$SECONDS" -lt "$end" ] || break
    if [ "$(fingers count)" = 1 ]; then "${PHONE[@]}" shell input keyevent HOME; echo "the emulator knows one finger"; return; fi
    seen="$(shown_page)"
    if answered "$seen"; then :
    elif [[ "$seen" == *'password="true"'* ]]; then
      "${PHONE[@]}" shell "input text $PIN; input keyevent ENTER"
    else
      place="$(place_of "$seen" 'next|more|i agree|agree|continue|start|ok|use fingerprint|got it')"
      if [ -n "$place" ]; then "${PHONE[@]}" shell "input tap $place"; else touch_with "$KNOWN"; fi
    fi
    sleep 1
  done
  echo "the last page:"; shown_page | grep -oE ' text="[^"]+"' | head -30
  stop "the finger could not be set up"
}
says() { [[ "$(log)" == *"JOURNEYS: $1"* ]]; }
waits_for() { local end=$((SECONDS + 300)); for _ in $(seq 1 60); do if says "$1"; then return; fi; [ "$SECONDS" -lt "$end" ] || break; sleep 1; done; log; stop "the app never said: $1"; }

finger_test() {
  local before seen="" real; real="$(dirname "$APK")/real-id.apk"
  trap 'network enable; "${PHONE[@]}" shell locksettings clear --old "$PIN" || true' EXIT
  [ -s "$real" ] || stop "$real is missing: the same app with the real id"
  enroll
  start 11; finish 11 passed   # the TEST app opens without a question, although the phone has a PIN and a finger
  only_an_emulator
  "${PHONE[@]}" shell am force-stop "$APP"
  APP=com.dkbondtracker.app
  put_app "$real"; rm -f "$real"
  inside 'rm -rf files databases shared_prefs'
  start 7
  waits_for "the lock page is there"
  before="$(fingers reject)"
  [[ "$before" =~ ^[0-9]+$ ]] || { "${PHONE[@]}" shell dumpsys fingerprint | head -40; stop "Android does not tell how many fingers it refused"; }
  for _ in 1 2 3; do   # the window can open a moment later; Android itself has to say that it refused the finger
    touch_with "$STRANGER"
    for _ in $(seq 1 10); do
      if [ "$(fingers reject)" -gt "$before" ]; then seen=1; break; fi
      sleep 1
    done
    [ -z "$seen" ] || break
    answered "$(shown_page)" || true
  done
  [ -n "$seen" ] || stop "Android never saw the strange finger"
  if says "the real app is open"; then stop "a finger that the phone does not know opened the app"; fi
  echo "Android refused the strange finger, and the app stayed locked"
  touch_with "$KNOWN"
  finish 7 passed
  says "the real app is open" || stop "the real app did not say that it is open"
  "${PHONE[@]}" shell am force-stop "$APP"
  "${PHONE[@]}" shell locksettings clear --old "$PIN"
  trap 'network enable' EXIT
}

# Both finished files, compiled as a release and without a test inside. TEST app 5210 had a lock that only the release had: no
# debug app and no look into the file shows such a fault. The phone has a PIN, so Android could ask in both apps.
REAL_ID=com.dkbondtracker.app
seen_of() {   # seen_of <app>: open (its menu is there), locked (its lock page) or asks (the window of Android), or nothing
  python3 -I -c '
import re, sys
from xml.etree import ElementTree
app, page = sys.argv[1:]
try:
    nodes = list(ElementTree.fromstring(page[page.index("<hierarchy"):]).iter("node"))
except (ValueError, ElementTree.ParseError):
    sys.exit()
lines = {line.strip() for n in nodes if n.get("package") == app for key in ("text", "content-desc") for line in n.get(key, "").splitlines()}
print(*(["asks"] if any(n.get("password") == "true" for n in nodes) else []), *(["locked"] if "Unlock" in lines else []), *(["open"] if "Watchlist" in lines else []))' "$1" "$(shown_page)"
}
open_it() { calm; "${SLOW[@]}" shell am start -W -n "$1/com.dkbondtracker.app.MainActivity" >/dev/null; }
wait_until() {   # wait_until <app> <what> <not what> <when not what> <when nothing>: looks at every page on the way
  local seen
  for _ in $(seq 1 60); do
    seen="$(seen_of "$1")"
    [[ ! "$seen" =~ $3 ]] || stop "$4"
    if [[ "$seen" =~ $2 ]]; then return; fi
    sleep 2
  done
  last_page; stop "$5"
}
last_page() { echo "the last page:"; shown_page | grep -oE ' (package|text|content-desc|password)="[^"]+"' | uniq | head -60 || true; }
nothing_stays() {   # on an emulator only; the older app of the next test could not go over a release
  local one
  for one in "$APP" "$REAL_ID"; do "${SLOW[@]}" uninstall "$one" >/dev/null 2>&1 || true; done
  "${PHONE[@]}" shell locksettings clear --old "$PIN" >/dev/null 2>&1 || true
}
finished_apps() {
  local place seen="" back="" tapped="" typed=""
  only_an_emulator
  [[ "$DKBT_DEVICE" == emulator-* ]] || stop "$DKBT_DEVICE is no emulator"
  trap nothing_stays EXIT
  nothing_stays
  "${PHONE[@]}" shell locksettings set-pin "$PIN"
  put_app "$APK"
  for _ in 1 2; do   # the first start, and after it was left
    open_it "$APP"
    wait_until "$APP" open 'locked|asks' "the finished TEST app has a lock" "the finished TEST app never opened"
    "${PHONE[@]}" shell input keyevent HOME; sleep 3
  done
  echo "the finished TEST app opens without a question"
  "${PHONE[@]}" shell am force-stop "$APP"   # both apps open together are another test, two_apps.sh
  put_app "$FINISHED"
  open_it "$REAL_ID"
  for _ in 1 2; do   # a lock that opens by itself is gone at the second look
    wait_until "$REAL_ID" 'locked|asks' open "the finished real app is open without a question" "the finished real app never showed its lock"
    sleep 5
  done
  # the app asks by itself; that question is sent away, so that the button Unlock must ask again. Only then comes the PIN
  for _ in $(seq 1 30); do
    seen="$(seen_of "$REAL_ID")"
    case "$seen" in
      *asks*) if [ -n "$tapped" ]; then typed=1; "${PHONE[@]}" shell "input text $PIN; input keyevent ENTER"
        else back=1; "${PHONE[@]}" shell input keyevent BACK; fi;;
      *locked*) place="$(place_of "$(shown_page)" unlock)"
        if [ -n "$place" ]; then "${PHONE[@]}" shell "input tap $place"; tapped="$back"; fi;;
      *open*) break;;
    esac
    sleep 2
  done
  [ "$seen" = open ] || { last_page; stop "the finished real app did not open with the PIN"; }
  [ -n "$typed" ] || stop "the finished real app opened after Unlock without the PIN"
  echo "the finished real app opens only with the PIN"
}

put_back() {
  local code=$?
  trap - EXIT
  "${PHONE[@]}" shell am force-stop "$APP" || code=1   # a silent phone: the test app is put back all the same
  if [ -n "$READY" ]; then
    inside "rm -rf $FOLDER" || code=1
    if [ "$(private)" = "$BEFORE" ]; then echo "the bonds and secrets of the test app are unchanged"; else echo "the bonds or secrets of the test app CHANGED"; code=1; fi
  fi
  put_app "$KEPT" || code=1
  if [ "$(installed)" = "$(sum "$KEPT")" ]; then echo "the test app is back, the same file as before"
  else echo "the test app is NOT back, install $KEPT over it by hand"; code=1; fi
  exit "$code"
}
on_phone() {
  local aapt one
  aapt="$(find "${ANDROID_HOME:?ANDROID_HOME is needed}/build-tools" -name aapt2 | sort | tail -1)"
  for one in "$APK" "$KEPT"; do
    [[ "$("$aapt" dump badging "$one" | head -1)" == "package: name='$APP' "* ]] || stop "$one is not the test app"
  done
  [ "$(installed)" = "$(sum "$KEPT")" ] || stop "$KEPT is not the test app that is installed now"
  # no key is pressed and no setting is changed: the owner of the phone does both
  "${PHONE[@]}" shell dumpsys power | grep 'mWakefulness=Awake' >/dev/null || stop "the screen is off"
  if "${PHONE[@]}" shell dumpsys window | grep -E 'mDreamingLockscreen=true|isKeyguardShowing=true' >/dev/null; then stop "unlock the phone first"; fi
  [[ "$("${PHONE[@]}" shell settings get global stay_on_while_plugged_in | tr -d '\r')" =~ ^[1-9][0-9]*$ ]] || stop "switch on 'Stay awake' in the developer options"
  READY=""
  "${PHONE[@]}" shell am force-stop "$APP"
  trap put_back EXIT
  put_app "$APK"   # Android refuses another signature or a lower number
  BEFORE="$(private)"; READY=1
  echo "files of the test app that must stay: $(grep -c . <<< "$BEFORE" || true)"
  inside "rm -rf $FOLDER"
  network() { :; }   # the journeys say "no internet" by themselves
  calm() { :; }   # nothing is tapped on the phone of a person
}

ended() { (finish "$1" passed) > "$WORK/said" || { cat "$WORK/said"; exit 1; }; cp "$WORK/said" "$DKBT_SPEED/logs/$2.txt"; }   # what the app said is kept, and shown after a failure
speed() {   # the bonds go only into the folder of the journeys, which put_back deletes
  local size file turn at
  mkdir -p "$DKBT_SPEED/logs"
  [[ "$("${PHONE[@]}" shell 'date +%s%3N' | tr -d '\r')" =~ ^[0-9]{13}$ ]] || stop "the clock of the phone tells no milliseconds"
  for size in 100 400; do
    file="$DKBT_SPEED/bonds-$size.db"
    "${PHONE[@]}" shell am force-stop "$APP"
    inside "rm -rf $FOLDER; mkdir -p $FOLDER"
    "${SLOW[@]}" shell -T "run-as $APP sh -c 'cat > $FOLDER/bonds.db'" < "$file"
    [ "$(inside "sha256sum $FOLDER/bonds.db" | cut -d' ' -f1)" = "$(sum "$file")" ] || stop "the $size bonds did not arrive whole"
    for turn in 0 1 2 3; do   # turn 0 warms up and does not count
      start start; ended start "app-$size-start-$turn"
      for at in menuAt cardAt; do
        echo "SPEED $size start $turn $at $(($(sed -n "s/.*SPEED $at //p" "$WORK/said" | tr -d '\r') - TAPPED)) ms after the tap on the icon"
      done
    done
    start "$size"; ended "$size" "app-$size"
    sed -n "s/.*SPEED /SPEED $size /p" "$WORK/said"
    "${PHONE[@]}" shell am force-stop "$APP"
    inside "cat $FOLDER/logs/*" > "$DKBT_SPEED/logs/engine-$size.jsonl"   # only invented bonds are in it
    [ -s "$DKBT_SPEED/logs/engine-$size.jsonl" ] || stop "the log of the engine is empty"
  done
  echo "the speed is measured"
}

if [ -n "$OLDER" ]; then update; exit 0; fi
if [ -n "$FINISHED" ]; then finished_apps; exit 0; fi
if [ -n "${DKBT_SPEED:-}" ]; then
  [ -n "$KEPT" ] || stop "name the installed apk too"
  for one in 100 400; do [ -s "$DKBT_SPEED/bonds-$one.db" ] || stop "$DKBT_SPEED/bonds-$one.db is missing"; done
  WORK="$(mktemp -d)"
  on_phone; speed; rm -rf "$WORK"; exit 0
fi
if [ -z "$KEPT" ]; then on_emulator; start 11; finish 11 passed; else on_phone; fi   # first of all: the TEST app has no lock
start 1; finish 1 passed
network disable; start 2; finish 2 passed; network enable
start 3; finish 3 closed
start 4; finish 4 passed
start 12; finish 12 passed
if [ -z "$KEPT" ]; then start 13; killed 13; fi   # on the phone of a person no key is pressed
start 14; finish 14 passed
if [ -z "$KEPT" ]; then   # a silent NSE and a packed list, in an empty app of their own
  "${PHONE[@]}" shell am force-stop "$APP"
  inside 'rm -rf files databases shared_prefs'
  for part in 8 9 10; do start "$part"; finish "$part" passed; done
  inside 'cat files/seen-answers.txt' | tee ${SEEN:+"$SEEN/zz-answers.txt"}   # only GitHub keeps them
fi
echo "all journeys passed"
