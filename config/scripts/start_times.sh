#!/usr/bin/env bash
# Is the newer app slower to start than the older one? Finished files, also release files, on one emulator (issue 705, FEAT-236).
# Usage: DKBT_DEVICE=emulator-5554 config/scripts/start_times.sh <older apk> <newer apk> <limit in ms>
#        DKBT_DEVICE=emulator-5554 config/scripts/start_times.sh <apk> <the same apk>      measures the limit, judges nothing
# The apps are never installed together: older, newer, older, newer ... Each time the app is installed new, started once to
# warm up, closed, and started cold for the count. DKBT_STARTS counted starts each, 10 or more.
# One value: from the moment when Android makes the process of the app until the first page stands there, which is the empty
# Watchlist. The sign: the warm-up start shows the page on which Android reads the words of FIRST_PAGE, and its picture without
# the status bar is kept as a sum. In the counted start the phone takes picture after picture; the first one with this sum ends
# the time, and then the words are read again. The clock is the one of the phone, so adb costs no time. A value is true to
# the time between two pictures, which is printed too.
# An app that asks for the PIN is refused: the typing would be measured. Ends with 1 when the middle of the newer app is later
# than the one of the older app by more than the limit, and also when anything could not be measured. Ends with 3 and the word
# UNSURE when it is not later, but chance alone makes more than the limit in this run: then nothing is proved, run it again.
# A shared machine of GitHub is unsure: its speed changes from minute to minute. So only values of one run are compared, in
# turns, and the limit comes from identical files, never from a wish.
set -euo pipefail
OLDER="${1:?usage: start_times.sh <older apk> <newer apk> [limit in ms]}"
NEWER="${2:?usage: start_times.sh <older apk> <newer apk> [limit in ms]}"
LIMIT="${3:-}"
STARTS="${DKBT_STARTS:-10}"
: "${DKBT_DEVICE:?DKBT_DEVICE is needed}"
FIRST_PAGE="No bonds in your watchlist yet"
WAIT=90   # seconds for one start
THERE=/data/local/tmp/start_times.sh
stop() { echo "STOP: $*" >&2; exit 1; }
[[ "$STARTS" =~ ^[0-9]{2,3}$ ]] && [ "$((10#$STARTS))" -ge 10 ] || stop "DKBT_STARTS must be 10 or more, not $STARTS"
[[ "$LIMIT" =~ ^([1-9][0-9]{0,4})?$ ]] || stop "the limit must be whole milliseconds, not $LIMIT"
[ -s "$OLDER" ] && [ -s "$NEWER" ] || stop "both files are needed"
SAME=""; if cmp -s "$OLDER" "$NEWER"; then SAME=yes; fi
[ -n "$LIMIT$SAME" ] || stop "no limit is named: measure it first with two identical files"
WORK="$(mktemp -d)"

within() {   # within <seconds> <words for adb>: no command waits for ever
  local limit="$1" code=0; shift
  timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?
  if [ "$code" = 124 ] || [ "$code" = 137 ]; then echo "the phone gave no answer in $limit seconds: adb $*" >&2; fi
  return "$code"
}
phone() { within 60 shell "$@" | tr -d '\r'; }

# This part runs on the phone. Android's sh has only whole numbers; the two clocks count hundredths of a second since the boot.
cat > "$WORK/phone.sh" <<'PHONE'
now() { read -r n _ < /proc/uptime; echo "${n%.*}${n#*.}"; }
picture() { p="$(screencap | tail -c "+$1" | md5sum)"; echo "${p%% *}"; }
close() {   # close <app>: a cold start needs a process that is really gone
  am force-stop "$1"; i=0
  while pidof "$1" > /dev/null; do i=$((i + 1)); [ "$i" -lt 100 ] || { echo "$1 does not end" >&2; exit 1; }; sleep 0.1; done
}
open() { am start -n "$1/com.dkbondtracker.app.MainActivity" > /dev/null; }
counted() {   # counted <app> <sum of the page> <first byte> <seconds>: "<ms> <number of pictures> <longest time between two, ms>"
  close "$1"; open "$1"; i=0
  until id="$(pidof "$1")"; do i=$((i + 1)); [ "$i" -lt 100 ] || { echo "$1 did not start" >&2; exit 1; }; sleep 0.1; done
  made="$(cat "/proc/$id/stat")"; made="${made##*) }"
  # shellcheck disable=SC2086 # the words of the line become $1, $2 ...; word 20 after the name is the time of birth
  made="$(set -- $made; shift 19; echo "$1")"
  end=$(($(now) + $4 * 100)); pictures=0; longest=0; last=""
  while at="$(now)"; [ "$at" -lt "$end" ]; do
    if [ -n "$last" ] && [ $((at - last)) -gt "$longest" ]; then longest=$((at - last)); fi
    last="$at"; pictures=$((pictures + 1))
    if [ "$(picture "$3")" = "$2" ]; then
      [ "$(pidof "$1")" = "$id" ] || { echo "$1 is not the process of its start any more" >&2; exit 1; }
      echo "$(((at - made) * 10)) $pictures $((longest * 10))"; exit 0
    fi
  done
  echo "$1 did not show its first page in $4 seconds" >&2; exit 1
}
"$@"
PHONE
there() { within "${LONG:-60}" shell "sh $THERE $*" | tr -d '\r'; }

words() {   # words: each line that Android reads on the page, with the middle of its part
  phone 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' 2>/dev/null | python3 -I -c '
import re, sys
from xml.etree import ElementTree
page = sys.stdin.read()
try:
    nodes = list(ElementTree.fromstring(page[page.index("<hierarchy"):]).iter("node"))
except (ValueError, ElementTree.ParseError):
    sys.exit()
for node in nodes:
    left, top, right, bottom = map(int, re.findall(r"-?\d+", node.get("bounds")))
    for line in (node.get("text", "") + "\n" + node.get("content-desc", "")).splitlines():
        if line.strip():
            print((left + right) // 2, (top + bottom) // 2, line.strip(), sep="\t")
    if node.get("password") == "true":
        print("0\t0\tPASSWORD")' || true
}
on_page() {   # on_page <app>: waits until Android reads the words of the first page
  local end=$((SECONDS + WAIT)) seen="" place
  while [ "$SECONDS" -lt "$end" ]; do
    seen="$(words)"
    if cut -f3 <<< "$seen" | grep -qxF "$FIRST_PAGE"; then return; fi
    if cut -f3 <<< "$seen" | grep -qxE "PASSWORD|App locked"; then stop "$1 asks for the PIN: only an app that opens without it can be measured"; fi
    # the System UI of an emulator can be late; only this one message is answered, and only with "Wait"
    if cut -f3 <<< "$seen" | grep -qxF "System UI isn't responding" && place="$(grep -iP '\twait$' <<< "$seen" | head -1 | cut -f1,2 | tr '\t' ' ')" && [ -n "$place" ]; then
      phone "input tap $place"
    fi
    sleep 1
  done
  echo "the last page:" >&2; cut -f3 <<< "$seen" | head -30 >&2
  stop "$1 never showed: $FIRST_PAGE"
}

one_start() {   # one_start <older|newer> <apk> <app> <number>
  local name="$1" apk="$2" app="$3" number="$4" sum again found
  within 60 uninstall "$app" > /dev/null 2>&1 || true
  [ -z "$(phone pm list packages "$app" | grep -xF "package:$app" || true)" ] || stop "the app before is still installed"
  within 300 install "$apk" > /dev/null || stop "$apk was not installed"
  there close "$app"; there open "$app"; on_page "$app"
  sum="$(there picture "$SKIP")"; again="$(there picture "$SKIP")"
  [[ "$sum" =~ ^[0-9a-f]{32}$ ]] && [ "$sum" != d41d8cd98f00b204e9800998ecf8427e ] || stop "the phone gives no picture"
  [ "$sum" = "$again" ] || stop "the first page of the $name app moves, so its picture is no sign"
  found="$(LONG=$((WAIT + 30)) there counted "$app" "$sum" "$SKIP" "$WAIT")" || stop "start $number of the $name app was not measured"
  [[ "$found" =~ ^([0-9]+)\ ([0-9]+)\ ([0-9]+)$ ]] || stop "start $number of the $name app gave no time: $found"
  # a phone that hides the page from pictures gives the same picture from the first moment on
  [ "${BASH_REMATCH[2]}" -gt 1 ] || stop "the $name app stood there before the first picture: nothing is measured"
  on_page "$app"
  echo "$name $number: ${BASH_REMATCH[1]} ms (${BASH_REMATCH[2]} pictures, at most ${BASH_REMATCH[3]} ms between two)"
  echo "$name ${BASH_REMATCH[1]}" >> "$WORK/times"
}

judge() {   # judge <file with the times> <limit or nothing> <yes when the files are identical>
  python3 -I -c '
import random, sys
from statistics import median
file, limit, same = sys.argv[1:]
times = {"older": [], "newer": []}
for line in open(file, encoding="ascii"):
    name, value = line.split()
    times[name].append(int(value))
for name, values in times.items():
    print(f"{name}: " + " ".join(map(str, values)) + f" | middle {median(values):.0f} ms, worst {max(values)} ms")
older, newer = times.values()
slower = median(newer) - median(older)
# What chance alone does: the values of this run, dealt out anew 10,000 times as if all came from one app.
deal, count, chance = random.Random(705), len(older), []
middle = median(older + newer)
pool = [v - median(older) + middle for v in older] + [v - median(newer) + middle for v in newer]
for _ in range(10_000):
    deal.shuffle(pool)
    chance.append(abs(median(pool[:count]) - median(pool[count:])))
spread = sorted(chance)[9_989]   # passed by chance once in 1,000 runs
print(f"the newer app is {slower:+.0f} ms; chance alone makes up to {spread:.0f} ms in this run")
if same:
    print(f"identical files: a limit from this run is {max(int(-(-max(spread, abs(slower)) // 50) * 50), 50)} ms")
if not limit:
    sys.exit(0 if same else 1)
if slower > int(limit):
    sys.exit(f"SLOWER: more than the limit of {limit} ms")
if spread > int(limit):
    print(f"UNSURE: this machine swings more than the limit of {limit} ms, so nothing is proved", file=sys.stderr)
    sys.exit(3)
print(f"not slower than the limit of {limit} ms allows")' "$@"
}

away() {
  local code=$?
  trap - EXIT
  phone rm -f "$THERE" /data/local/tmp/page.xml > /dev/null 2>&1 || true
  rm -rf "$WORK"
  exit "$code"
}
id_of() {
  local aapt id; aapt="$(find "${ANDROID_HOME:?ANDROID_HOME is needed}/build-tools" -name aapt2 | sort | tail -1)"
  id="$(timeout 60 "$aapt" dump packagename "$1")"
  [[ "$id" =~ ^com\.dkbondtracker\.app(\.test)?$ ]] || stop "$1 is not our app"
  echo "$id"
}
trap 'rm -rf "$WORK"' EXIT
# The apps and their bonds are deleted here, so first of all this must be an emulator.
[[ "$DKBT_DEVICE" == emulator-* ]] || stop "$DKBT_DEVICE is no emulator"
[[ "$(phone 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DKBT_DEVICE is no emulator"
OLDER_APP="$(id_of "$OLDER")"; NEWER_APP="$(id_of "$NEWER")"
[ "$OLDER_APP" = "$NEWER_APP" ] || stop "the two files must have the same id"
trap away EXIT
within 60 push "$WORK/phone.sh" "$THERE" > /dev/null
for scale in window_animation_scale transition_animation_scale animator_duration_scale; do phone settings put global "$scale" 0; done
SIZE="$(phone wm size | sed -nE 's/^Physical size: ([0-9]+x[0-9]+)$/\1/p')"
[[ "$SIZE" =~ ^([0-9]+)x([0-9]+)$ ]] || stop "the phone does not tell the size of its screen"
SKIP=$((BASH_REMATCH[1] * (BASH_REMATCH[2] / 12) * 4 + 17))   # the status bar with its clock is left out
for number in $(seq 1 "$((10#$STARTS))"); do
  one_start older "$OLDER" "$OLDER_APP" "$number"
  one_start newer "$NEWER" "$NEWER_APP" "$number"
done
judge "$WORK/times" "$LIMIT" "$SAME"
