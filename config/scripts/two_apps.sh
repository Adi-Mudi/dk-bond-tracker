#!/usr/bin/env bash
# The real app and the TEST app are open together on an emulator, each with its own engine and its own bonds (FEAT-118 XC-9).
# Usage: DKBT_DEVICE=emulator-5554 config/scripts/two_apps.sh <apk with the TEST id> <apk with the real id>
# Both files are finished, also release files: nothing of a test is inside, so the apps are driven from outside, with adb and
# the page as Android reads it aloud. Their engines must hold the saved answers of the journeys (apps/backend/tests/
# journey_engine.py); a file that would ask the real websites is refused. Both apps are taken off the emulator at the end.
# Android may end an app in the background to get memory back. Only when its own log says so for exactly this process is the
# whole round done again, at most 3 times; it never counts as passed. Every other end is a fault of the app and stops here.
# DKBT_RAN=<folder> (only GitHub): as in journeys.sh, the steps of each round go there for config/scripts/check_ran.py
set -euo pipefail
RAN="${DKBT_RAN:-}"; WORD=none
if [ -n "$RAN" ]; then mkdir -p "$RAN"; WORD="${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}-${API:?the version of Android}"; fi
note() { [ -z "$RAN" ] || echo "$WORD two $*" >> "$RAN/steps"; }
TEST_APK="${1:?usage: two_apps.sh <apk with the TEST id> <apk with the real id>}"
REAL_APK="${2:?usage: two_apps.sh <apk with the TEST id> <apk with the real id>}"
: "${DKBT_DEVICE:?DKBT_DEVICE is needed}"
TEST=com.dkbondtracker.app.test; REAL=com.dkbondtracker.app
declare -A BOND=(["$TEST"]=INE000X07011 ["$REAL"]=INE000Z07016)
declare -A COMPANY=(["$TEST"]="EXAMPLE FINANCE LIMITED" ["$REAL"]="EXAMPLE POWER LIMITED")
declare -A STARTED=() PORT=()
PIN=1111; ROUNDS=3
WORK="$(mktemp -d)"
within() {   # within <seconds> <words for adb>: no command waits for ever
  local limit="$1" code=0; shift
  timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?
  if [ "$code" = 124 ] || [ "$code" = 137 ]; then echo "the phone gave no answer in $limit seconds: adb $*" >&2; fi
  return "$code"
}
phone() { within 60 shell "$@" | tr -d '\r'; }
stop() { note stop; echo "STOP: $*" >&2; exit 1; }
mixed() { note mixed; echo "STOP: $*" >&2; exit 3; }   # the apps are not apart: no end by Android explains that, so it is never tried again

process_of() { phone pidof "$1" || true; }
user_of() {   # the user number that Android gave to exactly this app; the two names begin alike
  phone pm list packages -U "$1" | sed -nE "s/^package:$1 uid:([0-9]+).*/\1/p"
}
ports_of() {   # ports_of <app>: the ports that this app has open on 127.0.0.1, by the phone's own list
  local user; user="$(user_of "$1")"
  [[ "$user" =~ ^[0-9]+$ ]] || stop "$1 has no user number"
  phone cat /proc/net/tcp | while read -r _ here _ state _ _ _ owner _; do
    if [ "$state" = 0A ] && [ "$owner" = "$user" ] && [ "${here%:*}" = 0100007F ]; then echo $((16#${here#*:})); fi
  done | sort -un
}
is_engine() {   # is_engine <port>: TLS 1.3 answers there; the tools of a debug build open ports too, but without TLS
  local here said
  here="$(within 60 forward tcp:0 "tcp:$1" | tr -d '\r')"
  said="$(timeout 20 openssl s_client -connect "127.0.0.1:$here" -tls1_3 < /dev/null 2>/dev/null || true)"
  within 60 forward --remove "tcp:$here" >/dev/null
  [[ "$said" == *"BEGIN CERTIFICATE"* ]]
}
engine_port() {   # engine_port <app>: the one port of its engine
  local one found=()
  for one in $(ports_of "$1"); do if is_engine "$one"; then found+=("$one"); fi; done
  [ "${#found[@]}" = 1 ] || stop "$1 has ${#found[@]} engine ports open: ${found[*]:-none}"
  echo "${found[0]}"
}

shown_page() { phone 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' 2>/dev/null || true; }
# part_of <app> <page> says|holds|box <words or number>: the middle of a part of the page, only of this app. "says": one of its
# lines is exactly this; "holds": the words stand in it; "box": the input field with this number, 0 is the highest one, or
# "focus" for the one with the cursor; "pin": a box for a secret word. Flutter tells its words as text or as content-desc.
part_of() {
  python3 -I -c '
import re, sys
from xml.etree import ElementTree
app, page, way, want = sys.argv[1:]
try:
    nodes = [n for n in ElementTree.fromstring(page[page.index("<hierarchy"):]).iter("node") if n.get("package") == app]
except (ValueError, ElementTree.ParseError):
    sys.exit(1)
def middle(node):
    left, top, right, bottom = map(int, re.findall(r"-?\d+", node.get("bounds")))
    return (left + right) // 2, (top + bottom) // 2
def words(node):
    return [node.get("text", ""), node.get("content-desc", "")]
if way == "pin":
    found = [n for n in nodes if n.get("password") == "true"]
elif way == "box":
    boxes = sorted((n for n in nodes if n.get("class") == "android.widget.EditText"), key=lambda n: middle(n)[::-1])
    at = next((i for i, n in enumerate(boxes) if n.get("focused") == "true"), None)
    number = at if want == "focus" else int(want)
    found = boxes[number : number + 1] if number is not None else []
else:
    fits = (lambda text: want in text) if way == "holds" else (lambda text: want in [one.strip() for one in text.splitlines()])
    found = [n for n in nodes if any(map(fits, words(n)))]
if not found:
    sys.exit(1)
print(*middle(found[-1] if way == "says" else found[0]))' "$@"
}
# The window that asks for the PIN belongs to Android itself, as in journeys.sh: on Android 9 to its Settings, on Android 16 to
# its System UI. No other box gets the PIN.
android_asks() { part_of com.android.settings "$1" pin "" >/dev/null || part_of com.android.systemui "$1" pin "" >/dev/null; }
until_there() {   # until_there <app> <way> <words> [seconds]: waits, and unlocks the real app when it asks
  local end=$((SECONDS + ${4:-90})) page place
  while [ "$SECONDS" -lt "$end" ]; do
    page="$(shown_page)"
    if place="$(part_of "$1" "$page" "$2" "$3")"; then echo "$place"; return; fi
    if android_asks "$page"; then phone "input text $PIN; input keyevent ENTER"
    elif place="$(part_of "$REAL" "$page" says Unlock)"; then phone "input tap $place"; fi
    sleep 1
  done
  echo "the last page:" >&2; grep -oE ' (text|content-desc)="[^"]+"' <<< "$page" | head -30 >&2 || true
  stop "$1 never showed: $3"
}
tap() { local place; place="$(until_there "$@")"; phone "input tap $place"; sleep 1; }
down_to() {   # down_to <app> <words>: moves the page up until a button is there
  local page place
  for _ in $(seq 1 15); do
    page="$(shown_page)"
    if place="$(part_of "$1" "$page" says "$2")"; then phone "input tap $place"; sleep 1; return; fi
    phone 'input swipe 540 1500 540 900 300'; sleep 1
  done
  stop "$1 has no button: $2"
}
without_keyboard() { if [[ "$(phone dumpsys input_method)" == *mInputShown=true* ]]; then phone input keyevent BACK; sleep 1; fi; }

front() { phone am start -W -n "$1/com.dkbondtracker.app.MainActivity" >/dev/null; until_there "$1" says "${2:-Watchlist}" >/dev/null; }
fetch() {   # fetch <app> <isin>: the form asks its engine, and the engine its saved answers
  tap "$1" says "Add bond"
  tap "$1" box 0
  phone input text "$2"; without_keyboard
  down_to "$1" Fetch
  until_there "$1" says Found >/dev/null
}
save() {   # save <app>: its own bond; Save itself puts the cursor into the empty Expected Yield
  fetch "$1" "${BOND[$1]}"
  down_to "$1" "Save to Watchlist"
  until_there "$1" box focus >/dev/null
  phone input text 9.65; without_keyboard
  down_to "$1" "Save to Watchlist"
  until_there "$1" says "All, 1 bond" >/dev/null   # the count of the Watchlist: the form names the company too
  note "saved $1"
}
begin() {   # begin <app>: a start from the icon, with its process and its port
  front "$1"; tap "$1" says Watchlist
  STARTED[$1]="$(process_of "$1")"
  [[ "${STARTED[$1]}" =~ ^[0-9]+$ ]] || stop "$1 has no process, or more than one: '${STARTED[$1]}'"
  PORT[$1]="$(engine_port "$1")"
  note "begin $1 ${STARTED[$1]} ${PORT[$1]}"
  echo "$1: process ${STARTED[$1]}, port ${PORT[$1]}"
}
other() { if [ "$1" = "$TEST" ]; then echo "$REAL"; else echo "$TEST"; fi; }
only_own() {   # only_own <app>: in front it shows its own bond and never the one of the other app
  local page
  front "$1"
  until_there "$1" says "All, 1 bond" >/dev/null
  until_there "$1" holds "${COMPANY[$1]}" >/dev/null
  for _ in $(seq 1 15); do   # both names are looked for on one page: an empty page says nothing about a foreign bond
    page="$(shown_page)"
    if part_of "$1" "$page" holds "${COMPANY[$(other "$1")]}" >/dev/null; then mixed "$1 shows the bond of the other app"; fi
    if part_of "$1" "$page" holds "${COMPANY[$1]}" >/dev/null; then note "own $1"; return; fi
    sleep 1
  done
  stop "$1 gave no page with its own bond"
}
together() {   # at one moment: both processes of the start and both ports, and the ports are two
  local one
  for one in "$TEST" "$REAL"; do
    [ "$(process_of "$one")" = "${STARTED[$one]}" ] || stop "$one is not the process of its start any more"
    [ "$(engine_port "$one")" = "${PORT[$one]}" ] || stop "$one has another port than at its start"
  done
  [ "${PORT[$TEST]}" != "${PORT[$REAL]}" ] || mixed "both apps name the same port"
  note "together ${STARTED[$TEST]} ${PORT[$TEST]} ${STARTED[$REAL]} ${PORT[$REAL]}"
  echo "both apps are open, each with its own engine"
}
alone() {   # alone <app that stays>: the other one is closed, and this one still gets answers from its engine
  phone am force-stop "$(other "$1")"; unset "STARTED[$(other "$1")]"
  only_own "$1"
  fetch "$1" INE000W07013
  phone input keyevent BACK
  [ "$(engine_port "$1")" = "${PORT[$1]}" ] || stop "$1 lost its port when the other app was closed"
  note "alone $1"
  echo "$1 goes on alone"
}
remember() { for one in "${!STARTED[@]}"; do echo "$one ${STARTED[$one]}"; done > "$WORK/started"; }
round() {
  local one
  for one in "$TEST" "$REAL"; do phone am force-stop "$one"; phone pm clear "$one" >/dev/null; done
  begin "$TEST"; remember; save "$TEST"
  begin "$REAL"; remember; save "$REAL"
  only_own "$TEST"; only_own "$REAL"; only_own "$TEST"
  together
  phone am force-stop "$TEST"; unset "STARTED[$TEST]"; remember
  alone "$REAL"
  begin "$TEST"; remember; together
  phone am force-stop "$REAL"; unset "STARTED[$REAL]"; remember
  alone "$TEST"
}
# The log of Android itself: am_kill is [user,process,name,importance,reason…], and lowmemorykiller names the process too.
MEMORY='(cached|empty) #[0-9]+|empty for [0-9]+s|swap low and too many cached'
ended_by_android() {   # every process that is gone or new was ended for its memory, and none of the apps crashed or hung
  local one was log gone=0 sign
  log="$(phone logcat -d -b main -b system -b events)"
  while read -r one was; do
    [ "$(process_of "$one")" != "$was" ] || continue
    gone=1; sign="\[[0-9]+,$was,${one//./\\.},"
    if grep -qE "am_kill *: ${sign}-?[0-9]+,($MEMORY)[],]" <<< "$log" ||
      grep -qE "lowmemorykiller: Kill(ing)? '[^']*' \($was\)" <<< "$log"; then note "ended $one"; echo "Android ended $one to get memory back"
    else echo "$one, process $was, is gone and Android did not end it for its memory" >&2; gone=2; break; fi
  done < "$WORK/started"
  if grep -E "am_(crash|anr) *: \[[0-9]+,[0-9]+,${REAL//./\\.}(\.test)?," <<< "$log" >&2; then
    echo "an app crashed or hung: Android did not end it" >&2; gone=2; fi
  if [ "$gone" = 2 ]; then echo "what Android wrote:" >&2; grep -E "am_(kill|crash|anr|proc_died)|lowmemorykiller" <<< "$log" | tail -20 >&2 || true; fi
  [ "$gone" = 1 ]
}
rounds() {
  local turn code
  for turn in $(seq 1 "$ROUNDS"); do
    : > "$WORK/started"; note "round $turn"; echo "=== round $turn"
    set +e; (set -e; round); code=$?; set -e   # not inside an "if": there bash goes on after a mistake
    if [ "$code" = 0 ]; then note passed; echo "two apps: passed in round $turn"; return 0; fi
    if [ "$code" = 3 ] || ! ended_by_android; then stop "the two apps do not run together"; fi
  done
  stop "Android ended one of the apps in each of $ROUNDS rounds: nothing is proved"
}

ready() {   # ready <apk> <id>: the right file, with the saved answers inside
  local aapt; aapt="$(find "${ANDROID_HOME:?ANDROID_HOME is needed}/build-tools" -name aapt2 | sort | tail -1)"
  [ "$("$aapt" dump packagename "$1")" = "$2" ] || stop "$1 is not $2"
  python3 -I -c '
import io, sys, zipfile
engine = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read("assets/app.zip")))
sys.exit(not any(name.startswith("journey_engine.py") for name in engine.namelist()))' "$1" || stop "$1 would ask the real websites: build it with the engine of the journeys"
}
away() {
  local code=$? one
  trap - EXIT
  phone locksettings clear --old "$PIN" >/dev/null 2>&1 || true
  for one in "$TEST" "$REAL"; do within 60 uninstall "$one" >/dev/null 2>&1 || true; done   # an older app could not come after them
  rm -rf "$WORK"
  exit "$code"
}
# The real id may stand on the phone of a person, so first of all this must be an emulator.
[[ "$DKBT_DEVICE" == emulator-* ]] || stop "$DKBT_DEVICE is no emulator"
[[ "$(phone 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DKBT_DEVICE is no emulator"
ready "$TEST_APK" "$TEST"; ready "$REAL_APK" "$REAL"
trap away EXIT
within 300 install -r "$TEST_APK"; within 300 install -r "$REAL_APK"
phone locksettings set-pin "$PIN" >/dev/null   # the real app opens only on a phone with a lock
rounds
