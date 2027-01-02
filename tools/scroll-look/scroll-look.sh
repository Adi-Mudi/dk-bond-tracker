#!/usr/bin/env bash
# WHY are some scrolls late, and why does the first card come later? scroll-look.sh <device> <bonds-100.db> <new folder> [back]
# Old and new in turns (old new new old). In each turn: 1 start that is not counted, 5 counted starts, 2 openings of the
# list with 3 scrolls each: 10 starts and 12 scrolls of each version, about 1 hour. NO number is shown before the run is whole.
# It changes ONLY com.dkbondtracker.app.test; the invented bonds lie in files/journeys. No PIN is entered, no key pressed,
# nothing uninstalled or cleared; the real app is only looked at. At the end, whatever happens, the finished app 5210 is
# back and its bonds and secrets are compared through the twin. If the cable was gone until the very end: plug it in and
# give the same words with "back" behind them.
# ONE_FILES (or the folder above this one) holds app/ twin/ old/ new/, each with app-signed.apk.
set -euo pipefail
D="${1:?device}"; BONDS="$(realpath "${2:?bonds-100.db}")"; N="${3:?folder}"; ONLY="${4:-}"; H="$(cd "$(dirname "$0")" && pwd)"; F="${ONE_FILES:-$(dirname "$H")}"
APP=com.dkbondtracker.app.test REAL=com.dkbondtracker.app; GIVEN=/sdcard/Android/data/$APP/files/start-times; MAIN="$APP/com.dkbondtracker.app.MainActivity"
WANT="$F/app/app-signed.apk" TWIN="$F/twin/app-signed.apk"; SIZE=100
LEAST=60 MOST=900 EVERY=60 PAUSE=2 CABLE=300 LIMIT=180   # seconds; only the invented phone gets shorter ones
[ "$D" != invented ] || { LEAST=0 MOST=2 EVERY=1 PAUSE=0 CABLE=2 LIMIT=20; }
A() { local code=0; timeout -k 5 "$LIMIT" adb -s "$D" "$@" < /dev/null || code=$?; [ "$code" != 124 ] || echo "NO ANSWER in $LIMIT seconds: adb $*" >&2; return "$code"; }
say() { echo "--- $(date +%T) $*"; }
stop() { echo "STOP: $*"; exit 1; }
sum() { sha256sum "$1" | cut -d' ' -f1; }
installed() { A shell "sha256sum \$(pm path $APP | sed s/package://)" | cut -d' ' -f1; }
put() { A install -r "$1" > /dev/null && [ "$(installed)" = "$(sum "$1")" ]; }
now() { A shell 'date +%s%3N' | tr -d '\r'; }
secrets() { A shell "run-as $APP sh -c 'sha256sum shared_prefs/* 2>/dev/null; true'" | tr -d '\r'; }
really() { A shell "dumpsys package $REAL" | tr -d '\r' | grep -E 'versionCode|lastUpdateTime' || true; }
content() {   # rows and a sum for each table, from a copy that is deleted again
  local d one; d="$(mktemp -d "$N/copy.XXXX")"
  for one in bonds.db bonds.db-wal; do if A shell "run-as $APP sh -c 'test -s files/$one'"; then A exec-out run-as "$APP" cat "files/$one" > "$d/$one"; fi; done
  python3 -I - "$d/bonds.db" <<'P' 2>/dev/null || echo unreadable
import hashlib, sqlite3, sys
c = sqlite3.connect(sys.argv[1])
print("rows", c.execute("SELECT count(*) FROM bond_position").fetchone()[0])
for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
    print("table", t, hashlib.sha256(repr(sorted(map(repr, c.execute(f'SELECT * FROM "{t}"')))).encode()).hexdigest()[:16])
P
  rm -f "${d:?}/bonds.db" "${d:?}/bonds.db-wal" "${d:?}/bonds.db-shm"; rmdir "$d"
}
rows() { sed -n 's/^rows //p' <<< "$1"; }
look() {   # 8 loops work for 1 second; sets FAST: the share of this second at 1900 MHz or more on the fast cores. One call, so the cable takes no time
  local raw; raw="$(A shell "s=/sys/devices/system/cpu/cpu4/cpufreq/stats/time_in_state; cat \$s; echo =; for i in 1 2 3 4 5 6 7 8; do timeout 1 sh -c 'while :; do :; done' & done; wait; cat \$s" 2>&1 | tr -d '\r' || true)"
  { echo "--- $(date +%T)"; echo "$raw"; } >> "$N/looks.txt"
  FAST="$(awk '$1 == "=" {two = 1; next} NF == 2 && $1 ~ /^[0-9]+$/ && $2 ~ /^[0-9]+$/ {d = two ? $2 : -$2; all += d; if ($1 >= 1900000) fast += d} END {if (two && all > 50 && all < 500) print int(fast * 100 / all); else print "unknown"}' <<< "$raw")"
  [[ "$FAST" =~ ^[0-9]+$ ]] || stop "the speed of the processor cannot be read. The phone said: $(head -c 600 <<< "$raw" | xargs -d '\n')"; }
ready() {   # ready <when>: nobody opened something, the phone did not lock, the cable is in
  local power window
  [ "$(A get-state 2>/dev/null || true)" = device ] || stop "the cable is gone or the phone does not answer $1"
  power="$(A shell dumpsys power)" && window="$(A shell dumpsys window)" || stop "the phone does not answer $1"
  grep -q 'mWakefulness=Awake' <<< "$power" || stop "the screen is off $1"
  ! grep -qE 'mDreamingLockscreen=true|isKeyguardShowing=true' <<< "$window" || stop "the phone is locked $1: unlock it"
  [ -z "$(A shell pidof "$REAL" | tr -d '\r' || true)" ] || stop "the real app is open $1: close it first"; }
rest() {
  local began=$SECONDS; sleep "$LEAST"
  while :; do
    ready "during the rest"; look
    [ "$FAST" -lt 50 ] || return 0
    [ $((SECONDS - began + EVERY)) -le "$MOST" ] || stop "the phone did not come back to its normal speed in $((MOST / 60)) minutes of rest"
    sleep "$EVERY"
  done; }

back() {   # always: the finished file comes back, the bonds are compared through the twin
  local code=$? held
  set +e; trap - EXIT; trap '' INT TERM HUP; kill $(jobs -p) 2>/dev/null; wait 2>/dev/null
  if [ "$(A get-state 2>/dev/null)" != device ]; then
    say "the phone is not there: plug the cable in again, I wait $((CABLE / 60)) minutes"; timeout -k 5 "$CABLE" adb -s "$D" wait-for-device < /dev/null
  fi
  A shell am force-stop "$APP" || code=1; A shell "rm -rf $GIVEN" || code=1
  if [ -n "$BEFORE" ]; then
    if put "$TWIN"; then
      A shell "run-as $APP rm -rf files/journeys" || code=1
      held="$(content)"
      if [ "$held" = "$BEFORE" ]; then echo "PROVED: the $(rows "$held") rows and every table are the same"
      else echo "CHANGED: $(rows "$BEFORE") rows before, $(rows "$held") now; other content in: $(diff <(echo "$BEFORE") <(echo "$held") | sed -n 's/^> table \([^ ]*\) .*/\1/p' | xargs)"; code=1; fi
      held="$(secrets)"
      if [ -z "$SECRETS$held" ]; then echo "secrets: there is no shared_prefs on this phone, before or now; this proves nothing"
      elif [ "$held" = "$SECRETS" ]; then echo "the secrets are the same, byte for byte"
      else echo "CHANGED: the file of the secrets"; code=1; fi
    else echo "NOT PROVED: the twin could not be installed"; code=1; fi
  fi
  if [ "$(installed)" = "$(sum "$WANT")" ] || put "$WANT"; then echo "ON THE PHONE NOW: the finished app 5210"
  else echo "NOT the finished app is on the phone. Plug the cable in and give: ONE_FILES=$F $0 $D $BONDS $N back"; code=1; fi
  if [ "$(really)" = "$REALLY" ]; then echo "the real app was not touched"; else echo "the real app CHANGED, or the phone does not answer"; code=1; fi
  if [ -n "$DONE" ]; then python3 -I -B "$H/judge-scroll.py" "$N" > "$N/result.txt" || code=1; cat "$N/result.txt"
  elif [ -z "$ONLY" ]; then echo "STOP: the run is not whole, so no number is shown"; code=1; fi
  echo "code $code"; exit "$code"
}
DONE="" BEFORE="" SECRETS="" REALLY=""
if [ "$ONLY" = back ]; then
  [ -f "$N/before.txt" ] || stop "$N has no before.txt: this run never changed the phone"
  N="$(cd "$N" && pwd)"; BEFORE="$(cat "$N/before.txt")" SECRETS="$(cat "$N/secrets.txt")" REALLY="$(cat "$N/really.txt")"
  trap back EXIT; exit 0
fi

[ -z "$ONLY" ] || stop "the fourth word can only be: back"
[ ! -e "$N" ] || stop "$N is there already: give a new folder"
for one in "$WANT" "$TWIN" "$F/old/app-signed.apk" "$F/new/app-signed.apk" "$BONDS" "$H/judge-scroll.py" "$H/on-phone-scroll.sh"; do [ -s "$one" ] || stop "$one is missing"; done
[ "$(for one in app twin old new; do sum "$F/$one/app-signed.apk"; done | sort -u | wc -l)" = 4 ] || stop "two of the four app files are the same"
[ "$(python3 -I -c 'import sqlite3, sys; print(sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True).execute("SELECT count(*) FROM bond_position").fetchone()[0])' "$BONDS" 2>/dev/null)" = "$SIZE" ] || stop "$BONDS does not hold $SIZE bonds"
ready "now"
[ "$(installed)" = "$(sum "$WANT")" ] || stop "the finished app 5210 is not the installed one"
power="$(A shell dumpsys battery | tr -d '\r')"; heat="$(sed -n 's/^ *temperature: //p' <<< "$power" | head -1)"
grep -qE '(USB|AC) powered: true' <<< "$power" || stop "the cable gives no power"
[[ "$heat" =~ ^[0-9]+$ ]] && [ "$heat" -le 350 ] || stop "the battery has '$heat' tenths of a degree, the run begins at 350 or less"
saver="$(A shell settings get global low_power | tr -d '\r')"; [ "$saver" = 0 ] || [ "$saver" = null ] || stop "the battery saver is on or cannot be read ($saver)"
[[ "$(A shell settings get global stay_on_while_plugged_in | tr -d '\r')" =~ ^[1-9][0-9]*$ ]] || stop "switch on 'Stay awake' in the developer options; otherwise the phone locks during the rest and asks for the PIN"
[[ "$(now)" =~ ^[0-9]{13}$ ]] || stop "the clock of the phone tells no milliseconds"
mkdir -p "$N"; N="$(cd "$N" && pwd)"; look; REALLY="$(really)"
say "everything is checked, nothing is changed yet; the run takes about 1 hour, leave the phone alone"
trap back EXIT; trap 'exit 130' INT TERM HUP
A shell am force-stop "$APP"; put "$TWIN" || stop "the twin could not be installed"
SECRETS="$(secrets)"; BEFORE="$(content)"; [[ "$(rows "$BEFORE")" =~ ^[0-9]+$ ]] || { BEFORE=""; stop "the rows cannot be counted"; }
echo "$SECRETS" > "$N/secrets.txt"; echo "$REALLY" > "$N/really.txt"; echo "$BEFORE" > "$N/before.txt"

part() {   # part <name> <words for the app> <seconds to watch, 0 = not>: until the measuring file says that it is done
  local file="$N/part-$1.txt" pid="" end=none until log="" seen=""
  A shell am force-stop "$APP"; A shell "echo $2 > $GIVEN/part"; A logcat -c; sleep "$PAUSE"
  if [ "$3" != 0 ]; then timeout -k 5 $(($3 + 30)) adb -s "$D" shell "set -- $3 $APP; $(cat "$H/on-phone-scroll.sh")" < /dev/null > "$N/watch-$1.txt" 2>&1 & seen=$!; sleep "$((PAUSE / 2))"; fi
  A shell "echo TAPPED \$(date +%s%3N); am start -W -n $MAIN > /dev/null" | tr -d '\r' > "$file"
  pid="$(A shell pidof "$APP" | tr -d '\r')" || { ready "during $1"; stop "$1: the app closed at once"; }
  # as a stream: a phone that writes much would push the first lines out of its log before the end. No function here, so that the kill below reaches adb
  timeout -k 5 400 adb -s "$D" logcat -v raw --pid="$pid" -s flutter:V < /dev/null >> "$file" 2>/dev/null & log=$!
  until=$((SECONDS + 300))
  while [ $SECONDS -lt $until ]; do
    sleep 1
    if grep -q 'All tests passed!' "$file"; then end=passed; break; fi
    if grep -q 'Some tests failed' "$file"; then end=failed; break; fi
    # while it measures the phone is asked as little as possible: the cable on this side, the app every 10 seconds
    [ "$(adb -s "$D" get-state 2>/dev/null < /dev/null || true)" = device ] || { end="the cable is gone"; break; }
    if [ $((SECONDS % 10)) = 0 ] && [ -z "$(A shell pidof "$APP" | tr -d '\r' || true)" ]; then sleep 1; grep -q 'All tests passed!' "$file" && end=passed || end=closed; break; fi
  done
  ready "during $1"   # a lock, another app or the cable spoils the measurement, and it is the reason when it failed
  A shell am force-stop "$APP" || true
  [ -z "$seen" ] || wait "$seen" || true
  kill "$log" 2>/dev/null || true; wait "$log" 2>/dev/null || true
  [ "$end" = passed ] || stop "$1 ended: $end"; }

turn=0
for version in old new new old; do
  turn=$((turn + 1)); say "turn $turn of 4"
  ready "before a turn"; put "$F/$version/app-signed.apk" || stop "the measuring file could not be installed"
  A shell "mkdir -p $GIVEN"; A push "$BONDS" "$GIVEN/bonds-$SIZE.db" > /dev/null 2>&1 || stop "the invented bonds did not arrive"
  part "$turn-$version-put" "put $SIZE" 0
  part "$turn-$version-warm" "start $SIZE" 0
  for nr in 1 2 3 4 5; do rest; part "$turn-$version-start-$nr" "start $SIZE" 40; done
  for nr in 1 2; do rest; part "$turn-$version-scroll-$nr" "scroll $SIZE 3" 250; done
done
say "the run is whole"; DONE=1
