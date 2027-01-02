#!/usr/bin/env bash
# WHY are some scrolls late (#748), does the first card come later with 100 bonds (#749), is the faster start faster (#600)?
# scroll-look.sh <device> <files> <folder of the run> [back]
# <files> holds A.apk (faster start), B.apk (without it), reader.apk, app-5212.apk (the TEST app on the phone), all signed, and
# bonds-12.db and bonds-100.db. First the reader file: it copies the saved files of the TEST app to this computer, with their sums.
# Then four short visits, A B B A, each about 5 minutes with a rest before it. A warm or slowed phone stops a visit: it does not
# count, and after a rest it is done once more. At the end, whatever happens: the reader file again, the same sums, and 5212 back.
# Not every visit has to succeed today: the same words again go on with the visits that are missing. NO number is shown before all four
# are whole. Only com.dkbondtracker.app.test is changed; nothing is uninstalled or cleared, no PIN and no key; the real app is only
# looked at. Was the cable gone until the very end: plug it in and give the same words with "back" behind them.
set -euo pipefail
D="${1:?device}"; F="$(cd "${2:?folder with the files}" && pwd)"; N="${3:?folder of the run}"; ONLY="${4:-}"; H="$(cd "$(dirname "$0")" && pwd)"
APP=com.dkbondtracker.app.test REAL=com.dkbondtracker.app; GIVEN=/data/local/tmp/bond-measure; MAIN="$APP/com.dkbondtracker.app.MainActivity"
WANT=017df70152f5cc99fa7f508f3d69754e10c4ce57f3387711800afe666e905055   # the TEST app 5212
ORDER=(A B B A); SIZES=(12 100); STARTS=3 SCROLLS=3
COOL=330 WARM=370 FULL=50   # tenths of a degree of the battery: a visit begins at 33.0 or less and stops above 37.0; half of a second at full speed
LEAST=600 MOST=1800 EVERY=120 PAUSE=5 CABLE=300 LIMIT=200 TICK=1   # seconds; only the invented phone gets shorter ones
[ "$D" != invented ] || { LEAST=0 MOST=3 EVERY=1 PAUSE=0 CABLE=2 LIMIT=20 TICK=0.1; WANT="$(sha256sum "$F/app-5212.apk" | cut -d' ' -f1)"; }
A() { local code=0; timeout -k 5 "$LIMIT" adb -s "$D" "$@" < /dev/null || code=$?; [ "$code" != 124 ] || echo "NO ANSWER in $LIMIT seconds: adb $*" >&2; return "$code"; }
say() { echo "--- $(date +%T) $*"; }
stop() { echo "STOP: $*"; exit 1; }
warm() { echo "STOPPED: $*"; exit 4; }   # the visit does not count, the run may go on
sum() { sha256sum "$1" | cut -d' ' -f1; }
installed() { A shell "sha256sum \$(pm path $APP | sed s/package://)" | cut -d' ' -f1; }
put() { A install -r "$1" > /dev/null && [ "$(installed)" = "$(sum "$1")" ]; }
saved() { A shell "run-as $APP sh -c 'for f in files/bonds.db files/bonds.db-wal files/bonds.db-shm files/bonds.before-v8.db shared_prefs/*; do if [ -f \$f ]; then sha256sum \$f; else echo absent \$f; fi; done'" | tr -d '\r'; }
really() { A shell "dumpsys package $REAL" | tr -d '\r' | grep -E 'versionCode|lastUpdateTime' || true; }
look() {   # 8 loops work for 1 second; sets FAST: the share of this second at 1900 MHz or more on the fast cores, and HEAT. The speed limit itself is not readable on this phone
  local raw; raw="$(A shell "s=/sys/devices/system/cpu/cpu4/cpufreq/stats/time_in_state; cat \$s; echo =; for i in 1 2 3 4 5 6 7 8; do timeout 1 sh -c 'while :; do :; done' & done; wait; cat \$s" 2>&1 | tr -d '\r' || true)"
  FAST="$(awk '$1 == "=" {two = 1; next} NF == 2 && $1 ~ /^[0-9]+$/ && $2 ~ /^[0-9]+$/ {d = two ? $2 : -$2; all += d; if ($1 >= 1900000) fast += d} END {if (two && all > 50 && all < 500) print int(fast * 100 / all); else print "unknown"}' <<< "$raw")"
  HEAT="$(A shell dumpsys battery | tr -d '\r' | sed -n 's/^ *temperature: //p' | head -1)"
  echo "$(date +%T) $1 battery $HEAT speed $FAST" >> "$N/states.txt"
  [[ "$FAST" =~ ^[0-9]+$ ]] || stop "the speed of the processor cannot be read. The phone said: $(head -c 600 <<< "$raw" | xargs -d '\n')"
  [[ "$HEAT" =~ ^[0-9]+$ ]] || stop "the heat of the battery cannot be read"; }
ready() {   # ready <when>: nobody opened something, the phone did not lock, the cable is in
  local power window
  [ "$(A get-state 2>/dev/null || true)" = device ] || stop "the cable is gone or the phone does not answer $1"
  power="$(A shell dumpsys power)" && window="$(A shell dumpsys window)" || stop "the phone does not answer $1"
  grep -q 'mWakefulness=Awake' <<< "$power" || stop "the screen is off $1"
  ! grep -qE 'mDreamingLockscreen=true|isKeyguardShowing=true' <<< "$window" || stop "the phone is locked $1: unlock it"
  [ -z "$(A shell pidof "$REAL" | tr -d '\r' || true)" ] || stop "the real app is open $1: close it first"; }
rest() {   # before a visit: cool and at full speed, or no visit today
  local began=$SECONDS; sleep "$1"
  while :; do
    ready "during the rest"; look rest
    [ "$FAST" -lt "$FULL" ] || [ "$HEAT" -gt "$COOL" ] || return 0
    [ $((SECONDS - began + EVERY)) -le "$MOST" ] || return 1
    sleep "$EVERY"
  done; }

part() {   # part <visit> <name> <words for the app> <seconds to watch, 0 = not>: until the measuring file says that it is done
  local file="$N/visit-$1/part-$2.txt" pid="" end=none until log="" seen=""
  A shell am force-stop "$APP"; A shell "echo $3 > $GIVEN/part; chmod 644 $GIVEN/part"; sleep "$PAUSE"
  look "$2"; [ "$HEAT" -le "$WARM" ] || warm "the phone is warm before $2: battery $HEAT"; [ "$FAST" -ge "$FULL" ] || warm "the phone slowed itself down before $2: speed $FAST of 100"
  A logcat -c
  if [ "$4" != 0 ]; then timeout -k 5 $(($4 + 30)) adb -s "$D" shell "set -- $4 $APP; $(cat "$H/on-phone-scroll.sh")" < /dev/null > "$N/visit-$1/watch-$2.txt" 2>&1 & seen=$!; sleep 1; fi
  A shell "echo TAPPED \$(date +%s%3N); am start -W -n $MAIN > /dev/null" | tr -d '\r' > "$file"
  pid="$(A shell pidof "$APP" | tr -d '\r')" || { ready "during $2"; stop "$2: the app closed at once"; }
  # as a stream: a phone that writes much would push the first lines out of its log before the end. No function here, so that the kill below reaches adb
  timeout -k 5 400 adb -s "$D" logcat -v raw --pid="$pid" -s flutter:V < /dev/null >> "$file" 2>/dev/null & log=$!
  until=$((SECONDS + 300))
  while [ $SECONDS -lt $until ]; do
    sleep "$TICK"
    if grep -q 'All tests passed!' "$file"; then end=passed; break; fi
    if grep -q 'Some tests failed' "$file"; then end=failed; break; fi
    # while it measures the phone is asked as little as possible: the cable on this side, the app every 10 seconds
    [ "$(adb -s "$D" get-state 2>/dev/null < /dev/null || true)" = device ] || { end="the cable is gone"; break; }
    if [ $((SECONDS % 10)) = 0 ] && [ -z "$(A shell pidof "$APP" | tr -d '\r' || true)" ]; then sleep 1; grep -q 'All tests passed!' "$file" && end=passed || end=closed; break; fi
  done
  ready "during $2"   # a lock, another app or the cable spoils the measurement, and it is the reason when it failed
  A shell am force-stop "$APP" || true
  [ -z "$seen" ] || wait "$seen" || true
  kill "$log" 2>/dev/null || true; wait "$log" 2>/dev/null || true
  [ "$end" = passed ] || stop "$2 ended: $end"
  local did; case "$3" in put*) did=put;; start*) did=cardAt;; *) did=scroll;; esac   # without any test the library says "passed" too
  grep -q '^SPEED mode release' "$file" && grep -q "^SPEED $did " "$file" || stop "$2: the app says passed and did nothing"; }
visit() {   # visit <1 to 4>: in the first half the short list comes first, in the second half the long one
  local kind="${ORDER[$1 - 1]}" size nr sizes=("${SIZES[@]}"); [ "$1" -le 2 ] || sizes=("${SIZES[1]}" "${SIZES[0]}")
  mkdir "$N/visit-$1"; put "$F/$kind.apk" || stop "file $kind could not be installed"
  A shell "mkdir -p $GIVEN && chmod 755 $GIVEN"
  for size in "${sizes[@]}"; do
    A push "$F/bonds-$size.db" "$GIVEN/bonds-$size.db" > /dev/null 2>&1 && A shell "chmod 644 $GIVEN/bonds-$size.db" || stop "the invented bonds did not arrive"
    part "$1" "$1-$kind-$size-put" "put $size" 0
    part "$1" "$1-$kind-$size-warm" "start $size" 0   # the first start after an installation is not counted
    for nr in $(seq 1 "$STARTS"); do part "$1" "$1-$kind-$size-start-$nr" "start $size" 0; done
    part "$1" "$1-$kind-$size-scroll" "scroll $size $SCROLLS" 250
  done
  echo "visit $1" > "$N/visit-$1/whole.txt"; }
whole() { [ "$(cat "$N/visit-$1/whole.txt" 2>/dev/null)" = "visit $1" ]; }
missing() { local nr; for nr in 1 2 3 4; do whole "$nr" || echo "$nr"; done; }

back() {   # always: the saved files are compared through the reader, and 5212 comes back
  local code=$? held
  set +e; trap - EXIT; trap '' INT TERM HUP; kill $(jobs -p) 2>/dev/null; wait 2>/dev/null
  if [ "$(A get-state 2>/dev/null)" != device ]; then
    say "the phone is not there: plug the cable in again, I wait $((CABLE / 60)) minutes"; timeout -k 5 "$CABLE" adb -s "$D" wait-for-device < /dev/null
  fi
  A shell am force-stop "$APP" || code=1; A shell "rm -rf $GIVEN" || code=1
  if [ -n "$BEFORE" ]; then
    if put "$F/reader.apk"; then
      A shell "run-as $APP rm -rf files/journeys" || code=1
      held="$(saved)"
      if [ "$held" = "$BEFORE" ]; then echo "PROVED: the saved files of the TEST app are the same, byte for byte"
      else echo "CHANGED, the copy from before is in $COPY:"; diff <(echo "$BEFORE") <(echo "$held"); code=1; fi
    else echo "NOT PROVED: the reader file could not be installed"; code=1; fi
  fi
  if [ "$(installed)" = "$WANT" ] || { put "$F/app-5212.apk" && [ "$(installed)" = "$WANT" ]; }; then echo "ON THE PHONE NOW: the TEST app 5212"
  else echo "NOT the TEST app 5212 is on the phone. Plug the cable in and give: $0 $D $F $N back"; code=1; fi
  if [ "$(really)" = "$REALLY" ]; then echo "the real app was not touched"; else echo "the real app CHANGED, or the phone does not answer"; code=1; fi
  if [ -z "$(missing)" ]; then python3 -I -B "$H/judge-scroll.py" "$N" > "$N/result.txt" || code=1; cat "$N/result.txt"
  else echo "THE RUN IS NOT WHOLE, no number is shown. Missing visits: $(missing | xargs). Later: $0 $D $F $N"; [ "$code" != 0 ] || code=3; fi
  echo "code $code"; exit "$code"
}
BEFORE="" COPY="" REALLY=""
if [ "$ONLY" = back ]; then
  COPY="$(cat "$N/last-copy.txt" 2>/dev/null)" && [ -f "$COPY/before.txt" ] || stop "$N has no copy: this run never changed the phone"
  N="$(cd "$N" && pwd)"; BEFORE="$(cat "$COPY/before.txt")" REALLY="$(cat "$COPY/really.txt")"
  trap back EXIT; exit 0
fi

[ -z "$ONLY" ] || stop "the fourth word can only be: back"
for one in A.apk B.apk reader.apk app-5212.apk bonds-12.db bonds-100.db; do [ -s "$F/$one" ] || stop "$F/$one is missing"; done
[ "$(sum "$F/app-5212.apk")" = "$WANT" ] || stop "app-5212.apk is not the TEST app 5212 (sum $WANT)"
for one in A B reader; do python3 -I -B "$H/check_file.py" "$one" "$F/$one.apk" || stop "$one.apk must not go on the phone"; done
for one in "${SIZES[@]}"; do [ "$(python3 -I -c 'import sqlite3, sys; print(sqlite3.connect(f"file:{sys.argv[1]}?mode=ro&immutable=1", uri=True).execute("SELECT count(*) FROM bond_position").fetchone()[0])' "$F/bonds-$one.db" 2>/dev/null)" = "$one" ] || stop "bonds-$one.db does not hold $one bonds"; done
files="$(cd "$F" && sha256sum A.apk B.apk reader.apk app-5212.apk bonds-12.db bonds-100.db)"
if [ -e "$N" ]; then [ "$(cat "$N/files.sum" 2>/dev/null)" = "$files" ] || stop "$N belongs to other files: give a new folder"
  [ -n "$(missing)" ] || stop "all four visits are whole already, see $N/result.txt"
else mkdir -p "$N"; echo "$files" > "$N/files.sum"; fi
N="$(cd "$N" && pwd)"
ready "now"
[ "$(installed)" = "$WANT" ] || stop "the TEST app 5212 is not the installed one"
grep -qE '(USB|AC) powered: true' <<< "$(A shell dumpsys battery)" || stop "the cable gives no power"
saver="$(A shell settings get global low_power | tr -d '\r')"; [ "$saver" = 0 ] || [ "$saver" = null ] || stop "the battery saver is on or cannot be read ($saver)"
[[ "$(A shell settings get global stay_on_while_plugged_in | tr -d '\r')" =~ ^[1-9][0-9]*$ ]] || stop "switch on 'Stay awake' in the developer options; otherwise the phone locks during the rest and asks for the PIN"
[[ "$(A shell 'date +%s%3N' | tr -d '\r')" =~ ^[0-9]{13}$ ]] || stop "the clock of the phone tells no milliseconds"
look begin
[ "$FAST" -ge "$FULL" ] || stop "the phone is not at full speed now ($FAST of 100), nothing was changed: come back later"
[ "$HEAT" -le "$COOL" ] || stop "the phone is warm now (battery $HEAT), nothing was changed: come back later"
REALLY="$(really)"

say "everything is checked, nothing is changed yet; visits to do: $(missing | xargs)"
trap back EXIT; trap 'exit 130' INT TERM HUP
A shell am force-stop "$APP"; put "$F/reader.apk" || stop "the reader file could not be installed"
COPY="$N/copy-$(date +%Y%m%d-%H%M%S)"; mkdir "$COPY"; held="$(saved)"
grep -qE '^[0-9a-f]{64}  files/bonds.db$' <<< "$held" || stop "there is no bonds.db to copy: $held"
while read -r was name; do
  [[ "$was" =~ ^[0-9a-f]{64}$ ]] && [[ "$name" == files/* ]] || continue
  A exec-out run-as "$APP" cat "$name" > "$COPY/$(basename "$name")"
  [ "$(sum "$COPY/$(basename "$name")")" = "$was" ] || stop "the copy of $name is not the same: nothing is measured"
done <<< "$held"
echo "$held" > "$COPY/before.txt"; echo "$REALLY" > "$COPY/really.txt"; echo "$COPY" > "$N/last-copy.txt"; BEFORE="$held"
say "the saved files are copied and their sums are the same: $COPY"

again=0 wait=0
for nr in $(missing); do
  while ! whole "$nr"; do
    rest "$wait" || { say "the phone stays warm or slow: no more visits now"; exit 3; }
    wait="$LEAST"; say "visit $nr of 4"
    if [ -e "$N/visit-$nr" ]; then mv "$N/visit-$nr" "$N/stopped-$nr-$(date +%H%M%S%N)"; fi
    set +e; (set -e; trap - EXIT INT TERM HUP; visit "$nr"); code=$?; set -e   # not inside an "if": there bash goes on after a mistake
    if [ "$code" = 4 ]; then
      again=$((again + 1)); [ "$again" -le 1 ] || { say "a second visit was stopped: no more visits now"; exit 3; }
    elif [ "$code" != 0 ]; then exit "$code"; fi
  done
done
say "all four visits are whole"
