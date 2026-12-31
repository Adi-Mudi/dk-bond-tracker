#!/usr/bin/env bash
# Only on an emulator: proves that the measuring apps never open the normal database of the TEST app, then does the whole
# measurement as on the phone. Usage: try.sh <device> <folder with installed.apk before.apk after.apk before.db after.db>
# installed.apk is the app 5201 from its own commit (database version 4), with saved answers in place of the websites.
set -euo pipefail
DEVICE="${1:?device}"; W="$(realpath "${2:?folder}")"; HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
A() { local code=0; timeout -k 5 180 adb -s "$DEVICE" "$@" < /dev/null || code=$?; [ "$code" != 124 ] || echo "NO ANSWER in 3 minutes: adb $*" >&2; return "$code"; }
say() { echo "--- $*"; }
stop() { echo "STOP: $*"; exit 1; }
APP=com.dkbondtracker.app.test; GIVEN=/sdcard/Android/data/$APP/files/page-times; WORK="$(mktemp -d)"
[[ "$(A shell 'getprop ro.kernel.qemu; getprop ro.boot.qemu')" == *1* ]] || stop "$DEVICE is no emulator"
BT="$(dirname "$(find "${ANDROID_HOME:?}/build-tools" -name apksigner | sort -V | tail -1)")"

say "the three apps get one throwaway key, as they get the key of this computer before the phone"
keytool -genkeypair -keystore "$WORK/k" -storepass throwaway -keypass throwaway -alias t -keyalg RSA -keysize 2048 -dname CN=throwaway >/dev/null 2>&1
for one in installed before after; do
  "$BT/apksigner" sign --ks "$WORK/k" --ks-key-alias t --ks-pass pass:throwaway --out "$WORK/$one.apk" "$W/$one.apk"; mv "$WORK/$one.apk" "$W/$one.apk"
done

open_5201() {   # starts the app 5201 and hands on the key of its engine
  A shell "run-as $APP rm -f files/journey-nonce"
  A shell am start -W -n "$APP/com.dkbondtracker.app.MainActivity" >/dev/null
  for _ in $(seq 1 60); do if A shell "run-as $APP sh -c 'test -s files/journey-nonce'"; then break; fi; sleep 2; done
  DKBT_NONCE="$(A shell "run-as $APP cat files/journey-nonce")"; export DKBT_NONCE
  [ -n "$DKBT_NONCE" ] || stop "the app 5201 did not start its engine"
  A forward tcp:5055 tcp:5000 >/dev/null
}
bonds() { curl -sS --fail --max-time 30 --noproxy '*' -H "X-DKBT-Nonce: $DKBT_NONCE" "http://127.0.0.1:5055/bonds?view=watching" | python3 -c 'import json,sys; print(*sorted((b["isin"], b["broker"], b["id"]) for b in json.load(sys.stdin)["items"]))'; }
pull() { A exec-out run-as "$APP" cat files/bonds.db > "$WORK/$1.db"; if A shell "run-as $APP sh -c 'test -s files/bonds.db-wal'"; then A exec-out run-as "$APP" cat files/bonds.db-wal > "$WORK/$1.db-wal"; fi; }
version() { python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute("PRAGMA user_version").fetchone()[0], c.execute("SELECT count(*) FROM bond_position").fetchone()[0], c.execute("PRAGMA integrity_check").fetchone()[0])' "$WORK/$1.db"; }
rooted() { A root >/dev/null; A wait-for-device; sleep 2; [ "$(A shell id -u | tr -d '\r')" = 0 ] || stop "this emulator gives no look into the apps"; }
normal() { A shell "cd /data/data/$APP && sha256sum files/*.db* shared_prefs/* 2>/dev/null; ls files | grep '\.db'; true"; }
same() { [ "$(normal)" = "$WAS" ] || { diff <(echo "$WAS") <(normal) || true; stop "$1: the normal database or a secret of the TEST app CHANGED"; }; echo "$1: the normal database and the secrets are byte for byte as before"; }

say "the app 5201 is installed and saves three bonds of its own"
A install -r "$W/installed.apk" >/dev/null
open_5201
python3 -B "$ROOT/apps/backend/tests/update_data.py" fill 5055
OWN="$(bonds)"; echo "its bonds: $OWN"
[ "$(wc -w <<< "$OWN")" -ge 9 ] || stop "the three bonds are not saved"
A shell am force-stop "$APP"
pull first; FIRST="$(version first)"; echo "its database, version, bonds and check: $FIRST"

say "a planted change of the normal folder must be seen"
rooted; WAS="$(normal)"; [ -n "$WAS" ] || stop "nothing was seen of the normal folder"
A shell "echo x > /data/data/$APP/files/planted.db"
[ "$(normal)" != "$WAS" ] || stop "the look does not see a new database"
A shell "rm /data/data/$APP/files/planted.db"; same "after the planted change is gone"

for app in before after; do
  say "the measuring app '$app' over 5201: a first start without anything prepared"
  A shell "rm -rf $GIVEN"; A install -r "$W/$app.apk" >/dev/null; same "$app, only installed"
  A shell am start -n "$APP/com.dkbondtracker.app.MainActivity" >/dev/null; sleep 15   # no -W: without bonds the app may close before it is drawn
  A shell am force-stop "$APP"; same "$app, first start"
  say "'$app' is killed at different moments of its start"
  A shell "mkdir -p $GIVEN"; A push "$W/$app.db" "$GIVEN/bonds.db" >/dev/null
  for part in put start; do
    for seconds in 1 2 4 7; do
      A shell "echo $part 500 > $GIVEN/part"
      A shell am start -n "$APP/com.dkbondtracker.app.MainActivity" >/dev/null; sleep "$seconds"
      A shell am kill "$APP"; A shell "kill -9 \$(pidof $APP) 2>/dev/null; true"
      same "$app, killed in '$part' after $seconds s"
    done
  done
  A shell "ls /data/data/$APP/files/journeys/bonds.db" || stop "the measuring app has no database of its own, so nothing was proven"
done
A shell "rm -rf $GIVEN /data/data/$APP/files/journeys"
A install -r "$W/installed.apk" >/dev/null; same "5201 is back"
A unroot >/dev/null; sleep 2; A wait-for-device

say "the whole measurement, with the same script and the same checks as on the phone"
A shell settings put global stay_on_while_plugged_in 7
A shell input keyevent 224; A shell input keyevent 82
bash "$HERE/measure.sh" "$DEVICE" "$W" "$W/installed.apk"

say "5201 is back: it opens its own bonds"
pull last; [ "$(version last)" = "$FIRST" ] || stop "the database of 5201 is another one: $(version last)"
open_5201
[ "$(bonds)" = "$OWN" ] || stop "5201 shows other bonds: $(bonds)"
echo "5201 opened its database and shows the same bonds: $OWN"
A forward --remove tcp:5055
echo "PROVEN: the measuring apps never touched the normal database"
