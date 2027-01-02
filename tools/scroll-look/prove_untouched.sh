#!/usr/bin/env bash
# prove_untouched.sh <folder of build_scroll.sh> <folder of invented_bonds.py>: on an emulator, before anything goes on a phone.
# The TEST app on the phone has database 8, our base knows 7. So a database 8 lies in place here, and each of the three files is
# started by the script, by a tap on its icon, and by a tap after a restart of the phone. Proved: nobody opens, changes or makes
# files/bonds.db, its -wal and -shm, or bonds.before-v8.db (Android itself writes down every opening, and the sums are the same),
# and the app sends nothing out of the phone. At the end control.apk, which uses the saved bonds, must be seen by the same look.
set -euo pipefail
F="$(cd "${1:?folder with A.apk, B.apk, reader.apk, control.apk}" && pwd)"; BONDS="$(cd "${2:?folder of invented_bonds.py}" && pwd)"
: "${DKBT_DEVICE:?DKBT_DEVICE is needed}"
APP=com.dkbondtracker.app.test; PAGE="$APP/com.dkbondtracker.app.MainActivity"; GIVEN=/data/local/tmp/bond-measure
HOLD=/data/data/$APP/files; SEEN=/data/local/tmp/opened.txt; NAMES="bonds.db bonds.db-wal bonds.db-shm bonds.before-v8.db"
stop() { echo "STOP: $*" >&2; exit 1; }
within() { local limit="$1" code=0; shift; timeout --foreground -k 5 "$limit" adb -s "$DKBT_DEVICE" "$@" || code=$?; [ "$code" != 124 ] || echo "no answer in $limit seconds: adb $*" >&2; return "$code"; }
phone() { within 60 shell "$@" < /dev/null | tr -d '\r'; }
root() { phone "su 0 sh -c '$1'"; }   # the emulators of Google let the computer look everywhere; the phone of a person does not
[[ "$DKBT_DEVICE" == emulator-* ]] && [[ "$(phone 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DKBT_DEVICE is no emulator"
[ "$(root 'id -u')" = 0 ] || stop "no look everywhere on this emulator"

sums() { root "cd $HOLD && ls -1 | grep -E \"^bonds\" | sort | xargs sha256sum"; }   # also a new file beside the four
watch_on() { root "rm -f $SEEN; nohup inotifyd - $HOLD:racwmynd > $SEEN 2>&1 < /dev/null &"; sleep 1; [ -n "$(phone pidof inotifyd)" ] || stop "Android does not write down who opens a file"; }
watch_off() { root 'pkill inotifyd; true'; root "grep bonds $SEEN; true"; }
outside() {   # packets that this app sent anywhere but to the phone itself, by the counters of Android
  local all=0 one; for one in iptables ip6tables; do all=$((all + $(root "$one -w -nvxL OUTPUT" | awk -v u="$USER_ID" '$0 ~ "owner UID match " u "([^0-9]|$)" {n += $1} END {print n + 0}'))); done; echo "$all"
}
count_on() {
  local one; USER_ID="$(phone pm list packages -U "$APP" | sed -nE "s/^package:$APP uid:([0-9]+).*/\1/p")"; [[ "$USER_ID" =~ ^[0-9]+$ ]] || stop "the app has no user number"
  for one in iptables ip6tables; do [[ "$(root "$one -w -nvxL OUTPUT")" == *"owner UID match $USER_ID"* ]] || root "$one -w -I OUTPUT ! -o lo -m owner --uid-owner $USER_ID"; done
}
page() { phone 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' 2>/dev/null || true; }
place_of() { python3 -I -c '
import re, sys
for node in re.findall(r"<node [^>]*>", sys.argv[1]):
    box = re.search(r"bounds=\"\[(\d+),(\d+)\]\[(\d+),(\d+)\]\"", node)
    if box and any(one == sys.argv[2] for one in re.findall(r" (?:text|content-desc)=\"([^\"]*)\"", node)):
        left, top, right, bottom = map(int, box.groups())
        print((left + right) // 2, (top + bottom) // 2)
        break' "$1" "$2"; }
in_front() { [[ "$(phone 'dumpsys activity activities | grep -E "mResumedActivity|topResumedActivity"')" == *"$APP/"* ]]; }
tap_icon() {   # tap_icon <name under the icon>: the list of all apps, as a person opens it
  local seen place turn
  phone input keyevent HOME; sleep 2; phone input swipe 540 2100 540 500 250; sleep 2
  for turn in $(seq 1 15); do
    seen="$(page)"
    place="$(place_of "$seen" Wait)"; if [ -n "$place" ]; then phone input tap $place; sleep 3; continue; fi   # the late System UI of an emulator
    place="$(place_of "$seen" "$1")"
    if [ -n "$place" ]; then phone input tap $place; sleep 4; if in_front; then echo "tapped the icon: $1"; return; fi; fi
    if [ $((turn % 5)) = 0 ]; then phone input keyevent HOME; sleep 2; fi
    phone input swipe 540 1900 540 700 300; sleep 2
  done
  echo "the last page:" >&2; grep -oE ' (text|content-desc)="[^"]+"' <<< "$seen" | head -40 >&2 || true
  stop "the icon $1 was not found"
}
restart() {
  within 60 reboot; sleep 10; within 300 wait-for-device
  for _ in $(seq 1 100); do if [ "$(phone getprop sys.boot_completed 2>/dev/null || true)" = 1 ]; then break; fi; sleep 3; done
  [ "$(phone getprop sys.boot_completed)" = 1 ] || stop "the phone did not come back"
  sleep 10; phone input keyevent 82
  for _ in $(seq 1 30); do if phone "ls /sdcard/Android >/dev/null 2>&1"; then break; fi; sleep 2; done
}
put() { within 300 install -r "$1" < /dev/null >/dev/null || stop "$1 could not be installed"; }
give() { phone "mkdir -p $GIVEN && chmod 755 $GIVEN && echo $1 > $GIVEN/part && chmod 644 $GIVEN/part"; }
did() {   # did <words for the app>: the line that only this part writes. Without any test the library says "All tests passed!" too
  case "$1" in put*) echo "SPEED put ";; start*) echo "SPEED cardAt ";; scroll*) echo "SPEED scroll 1 ";; esac
}
part() {   # part <words for the app> <seconds>: one start by the script, until the app says that it passed
  local pid said end=$((SECONDS + $2))
  phone am force-stop "$APP"; give "$1"; phone logcat -c; phone am start -W -n "$PAGE" >/dev/null; sleep 1
  pid="$(phone pidof "$APP")" || stop "'$1' closed at once"
  while [ "$SECONDS" -lt "$end" ]; do
    said="$(phone logcat -d -v raw --pid="$pid" -s flutter:V)"
    if [[ "$said" == *"All tests passed!"* ]]; then
      [[ "$said" == *"$(did "$1")"* ]] || stop "'$1' says passed and did nothing: $(tail -20 <<< "$said")"
      grep -E 'SPEED (mode|cardAt|scroll|engineMarks)' <<< "$said" | cut -c1-200 || true; echo "passed: $1"; return; fi
    if [[ "$said" == *"Some tests failed"* ]]; then break; fi
    sleep 2
  done
  tail -40 <<< "$said" >&2; stop "'$1' did not pass"
}
try() {   # try <name of the file> <name under the icon>: every way to start it
  local before after seen way
  echo "=== $1, Android $(phone getprop ro.build.version.release)"
  put "$F/$1.apk"; count_on
  before="$(sums)"; [ "$(grep -c . <<< "$before")" = 4 ] || stop "the four saved files are not there"
  for way in script icon restart; do
    watch_on
    case "$way" in
      script) if [ "$1" = reader ]; then phone am start -W -n "$PAGE" >/dev/null; sleep 3; in_front || stop "the reader did not open"
        else
          give "put 12"; for size in 12 100; do within 60 push "$BONDS/bonds-$size.db" "$GIVEN/bonds-$size.db" >/dev/null; phone chmod 644 "$GIVEN/bonds-$size.db"; done
          part "put 12" 120; part "start 12" 180; part "scroll 12 1" 240
          part "put 100" 120; part "start 100" 180
        fi;;
      icon) phone am force-stop "$APP"; tap_icon "$2"; sleep 15   # with the last words of the script still in place
        phone am force-stop "$APP"; phone rm -rf "$GIVEN"; tap_icon "$2"; sleep 10;;   # and without any
      restart) watch_off >/dev/null; restart; count_on; watch_on; tap_icon "$2"; sleep 15;;
    esac
    [ "$(outside)" = 0 ] || stop "$1 sent $(outside) packets out of the phone ($way)"
    phone am force-stop "$APP"; sleep 1
    seen="$(watch_off)"; [ -z "$seen" ] || stop "$1 opened the saved bonds ($way): $seen"
    after="$(sums)"; [ "$after" = "$before" ] || stop "$1 changed the saved files ($way): $(diff <(echo "$before") <(echo "$after") || true)"
    echo "PROVED: $1, started by $way: no saved file was opened, changed or made, nothing went out of the phone"
  done
}
away() { local code=$?; trap - EXIT; root 'pkill inotifyd; true' || true; within 120 uninstall "$APP" >/dev/null 2>&1 || true; phone rm -rf "$SEEN" /data/local/tmp/page.xml "$GIVEN" || true; exit "$code"; }   # its number is higher than the one of the journeys
within 120 uninstall "$APP" >/dev/null 2>&1 || true
trap away EXIT
# the files come in through the reader, by the same way in which the script on the phone reads them
put "$F/reader.apk"; phone run-as "$APP" mkdir -p files
lay() { local name; for name in $NAMES; do within 60 shell -T "run-as $APP sh -c 'cat > files/$name'" < "$BONDS/newer/$name"; done; }
lay
laid="$(sums)"; [ "$(cut -d' ' -f1 <<< "$laid" | sort)" = "$(cd "$BONDS/newer" && sha256sum $NAMES | cut -d' ' -f1 | sort)" ] || stop "the files did not arrive whole"
bad=""
for one in reader A B; do   # each file gets its own answer: a fault of the first does not hide the others
  name="TEST Bond Alert"; [ "$one" != reader ] || name="Measuring reader"
  set +e; (set -e; trap - EXIT; try "$one" "$name"); code=$?; set -e   # not inside an "if": there bash goes on after a mistake
  if [ "$code" != 0 ]; then
    bad="$bad $one"; root 'pkill inotifyd; true'; put "$F/reader.apk"
    [ "$(sums)" = "$laid" ] || { phone "run-as $APP sh -c 'rm -f files/bonds*'"; lay; }
  fi
done
put "$F/reader.apk"; [ "$(sums)" = "$laid" ] || stop "the saved files are not the ones from the beginning"
[ -n "$bad" ] || root "test -s $HOLD/journeys/bonds.db" || stop "the measuring files left no folder of their own: where did they work?"

echo "=== the same look at a file that does use the saved bonds"
put "$F/control.apk"; count_on; give "start 12"; watch_on
phone am start -W -n "$PAGE" >/dev/null; sleep 25
root "su $USER_ID,$USER_ID,3003 sh -c \"echo x | nc -w 2 10.0.2.2 9\"; true" >/dev/null 2>&1 || true
[ "$(outside)" -gt 0 ] || stop "the counter does not see a packet of the app: it proves nothing"
phone am force-stop "$APP"; seen="$(watch_off)"
[ -n "$seen" ] || stop "nobody saw the control open bonds.db: the look proves nothing"
echo "the look sees it: $(head -3 <<< "$seen" | xargs)"
[ "$(sums)" != "$laid" ] && echo "and the sums see it too" || echo "the sums alone would not have seen it"
[ -z "$bad" ] || stop "NOT proved:$bad"
echo "ALL PROVED on Android $(phone getprop ro.build.version.release)"
