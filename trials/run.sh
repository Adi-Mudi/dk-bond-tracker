#!/usr/bin/env bash
# One trial of the checklist "Adding a Library" (6.1 6.2 6.3 12.3): the empty app, then the same app with the chosen
# part, then with its best other option. Usage: run.sh GROUP   (a row of groups.json)
set -euo pipefail
DONE=" state caller secrets words folder checksum fonts server webcaller check "   # measured in the run before
if [[ "$DONE" == *" $1 "* ]]; then echo "$1 is measured already"; exit 0; fi
HERE="$(cd "$(dirname "$0")" && pwd)"; GROUP="$1"; OUT="${RUNNER_TEMP:?}/out"; mkdir -p "$OUT"
APP="$RUNNER_TEMP/trial"; ID=com.example.trial; APKS=build/app/outputs/flutter-apk
export SERIOUS_PYTHON_VERSION=3.13 SERIOUS_PYTHON_SITE_PACKAGES="$APP/build/site-packages" SERIOUS_PYTHON_APP="$APP/build/pyapp"
ask() { python3 -c 'import json,sys; g=json.load(open(sys.argv[1]))[sys.argv[2]]; v=g.get(sys.argv[3],[]) if len(sys.argv)<5 else g["parts"][sys.argv[4]].get(sys.argv[3],[]); print("\n".join(v if isinstance(v,list) else [str(v)]))' "$HERE/groups.json" "$GROUP" "$@"; }
app_for() {   # a new empty app with this part
  local part="$1" add=()
  rm -rf "$APP"; flutter create --platforms android --org com.example --project-name trial "$APP" >/dev/null
  cd "$APP"
  cp "$HERE/main.dart" lib/main.dart; rm -f test/widget_test.dart; mkdir -p integration_test tool
  cp "$HERE/part_test.dart" test/part_test.dart; cp "$HERE/part_test.dart" integration_test/part_test.dart; cp "$HERE/tools.dart" tool/
  sed -i "s/^void main() {/void main() {\n  IntegrationTestWidgetsFlutterBinding.ensureInitialized();/; s/^import 'package:trial/import 'package:integration_test\/integration_test.dart';\n&/" integration_test/part_test.dart
  cp "$HERE/parts/$(ask dart "$part").dart" lib/part.dart
  find android -name MainActivity.kt -exec cp "$HERE/MainActivity.kt" {} \;
  sed -i 's/minSdk = .*/minSdk = 30/' android/app/build.gradle.kts
  sed -i 's#^\( *\)<application#\1<uses-permission android:name="android.permission.INTERNET"/>\n\1<uses-permission android:name="android.permission.USE_BIOMETRIC"/>\n&#' android/app/src/main/AndroidManifest.xml
  mapfile -t add < <(ask pub "$part")
  flutter pub add 'dev:integration_test:{"sdk":"flutter"}' dev:vm_service $(printf '%s\n' "${add[@]}") >/dev/null
  if [ "$part" = fonts_files ]; then
    mkdir -p fonts; cp "$HERE"/fonts/*.ttf fonts/
    printf '  fonts:\n    - family: Inter\n      fonts: [{asset: fonts/Inter.ttf}]\n    - family: JetBrains Mono\n      fonts: [{asset: fonts/JetBrainsMono.ttf}]\n' > more
    sed -i '/^  uses-material-design: true/r more' pubspec.yaml
  fi
  local python; python="$(ask python "$part")"
  if [ -n "$python" ]; then
    mkdir -p engine; cp "$HERE"/python/_*.py "$HERE/python/main.py" engine/; cp "$HERE/python/$python.py" engine/trial.py
    { echo "-c $HERE/constraints.txt"; ask pip "$part"; } > pip.txt
    dart run serious_python:main package engine -p Android --compile-packages --cleanup-packages -r -r -r pip.txt
    du -sb build/site-packages | cut -f1 | sed "s/^/TRIAL python_bytes /" >> "$OUT/$part.txt" || true
  fi
}
measure() {   # five starts of the release app, one before that to warm up
  local part="$1" turn log
  flutter build apk --release --split-per-abi --target-platform android-arm64,android-x64
  echo "TRIAL apk_arm64 $(stat -c %s "$APKS/app-arm64-v8a-release.apk")" >> "$OUT/$part.txt"
  echo "TRIAL apk_x64 $(stat -c %s "$APKS/app-x86_64-release.apk")" >> "$OUT/$part.txt"
  adb install -r "$APKS/app-x86_64-release.apk" >/dev/null
  for turn in 0 1 2 3 4 5; do
    open_phone
    adb shell am force-stop "$ID"; sleep 3; adb logcat -c
    log="$RUNNER_TEMP/log"; echo "TURN $turn" >> "$OUT/$part.txt"
    adb shell am start -W -n "$ID/.MainActivity" | sed -n 's/^TotalTime: /TRIAL start /p' | tr -d '\r' >> "$OUT/$part.txt"
    watch_log "$log" done
    grep -oE 'TRIAL .*' "$log" | tr -d '\r' >> "$OUT/$part.txt"
  done
  adb exec-out screencap -p > "$OUT/$part.png"
  adb uninstall "$ID" >/dev/null
}
watch_log() {   # waits for "TRIAL <word>" and opens the lock when the part asks for it
  local opened="" i
  for i in $(seq 1 120); do
    adb logcat -d -s flutter:I > "$1"
    if grep -q "TRIAL $2" "$1"; then return 0; fi
    if [ -z "$opened" ] && grep -q 'TRIAL asking' "$1"; then
      sleep 3; adb exec-out screencap -p > "$OUT/lock-$GROUP.png"; adb shell input text 1234; adb shell input keyevent 66; opened=1
    fi
    sleep 1
  done
  echo "TRIAL fault no end after 120 looks" >> "$1"; adb logcat -d | tail -300 > "$OUT/logcat-$GROUP.txt"
}
open_phone() {   # with a PIN the phone may show its own lock screen in front of the app
  if [ "$GROUP" != lock ]; then return 0; fi
  for _ in 1 2 3 4 5; do
    adb shell input keyevent KEYCODE_WAKEUP
    if ! adb shell dumpsys window | grep -qE '(^| )showing=true|isKeyguardShowing=true|mDreamingLockscreen=true'; then return 0; fi
    adb shell wm dismiss-keyguard; sleep 2; adb shell input text 1234; adb shell input keyevent 66; sleep 3
  done
  echo "the phone stays locked"; adb shell dumpsys window | grep -iE 'keyguard|lockscreen' | head -20
}
opener() {   # types the PIN each time the part asks, while a test or the debugger runs
  local seen=0 now
  while sleep 1; do
    now=$(adb logcat -d -s flutter:I | grep -c 'TRIAL asking' || true)
    if [ "$now" -lt "$seen" ]; then seen=0; fi
    if [ "$now" -gt "$seen" ]; then seen=$now; sleep 3; adb shell input text 1234; adb shell input keyevent 66; fi
  done
}
tools() {   # what a developer needs with this part: widget test, test on the device, debugger, profiler
  local part="$1" uri="$RUNNER_TEMP/uri" run
  local helper=""
  open_phone
  if [ "$GROUP" = lock ]; then adb logcat -c; opener & helper=$!; fi
  if flutter test --no-pub test/part_test.dart > "$OUT/$part.unit.log" 2>&1; then echo "TRIAL widget_test passed" >> "$OUT/$part.txt"; else echo "TRIAL widget_test failed" >> "$OUT/$part.txt"; fi
  if timeout 600 flutter test --no-pub -d emulator-5554 integration_test/part_test.dart > "$OUT/$part.device.log" 2>&1; then echo "TRIAL device_test passed" >> "$OUT/$part.txt"; else echo "TRIAL device_test failed" >> "$OUT/$part.txt"; fi
  open_phone; rm -f "$uri"; adb logcat -c
  (sleep 900 | flutter run --no-pub --debug -d emulator-5554 --vmservice-out-file="$uri" > "$OUT/$part.run.log" 2>&1) & run=$!
  for _ in $(seq 1 300); do if [ -s "$uri" ]; then break; fi; sleep 1; done
  if [ -n "$helper" ]; then for _ in $(seq 1 120); do adb logcat -d -s flutter:I > "$RUNNER_TEMP/log"; if grep -q 'TRIAL done' "$RUNNER_TEMP/log"; then break; fi; sleep 1; done; else watch_log "$RUNNER_TEMP/log" done; fi
  grep -oE 'TRIAL said .*' "$RUNNER_TEMP/log" | tr -d '\r' | sed 's/TRIAL said/TRIAL debug_said/' >> "$OUT/$part.txt" || true
  timeout 120 dart run tool/tools.dart "$(cat "$uri")" 2>&1 | tee "$OUT/$part.tools.log" | grep '^TRIAL' >> "$OUT/$part.txt" || echo "TRIAL debugger failed" >> "$OUT/$part.txt"
  if [ -n "$helper" ]; then kill "$helper" 2>/dev/null || true; fi
  pkill -P "$run" 2>/dev/null || true; kill "$run" 2>/dev/null || true
  adb uninstall "$ID" >/dev/null || true
}
if [ -n "${2:-}" ]; then   # one part, in a process of its own, so that every mistake stops it
  app_for "$2"
  if [ -n "${DRY:-}" ]; then flutter analyze --no-pub lib tool test integration_test; flutter test --no-pub test/part_test.dart; exit 0; fi
  measure "$2"
  if [ "$2" != base ] && [ "$2" != python_base ]; then tools "$2"; fi
  exit 0
fi
adb shell svc power stayon true
if [ "$GROUP" = lock ]; then adb shell settings put system screen_off_timeout 1800000; adb shell settings put secure lock_screen_lock_after_timeout 1800000; adb shell locksettings set-pin 1234; fi
for part in $(python3 -c 'import json,sys; print(*json.load(open(sys.argv[1]))[sys.argv[2]]["parts"])' "$HERE/groups.json" "$GROUP"); do
  echo "::group::$part"
bash "$HERE/run.sh" "$GROUP" "$part" || echo "TRIAL fault the build or the start failed" >> "$OUT/$part.txt"
  echo "::endgroup::"; cat "$OUT/$part.txt"
done
if grep -l "TRIAL fault" "$OUT"/*.txt; then echo "a trial has no numbers"; exit 1; fi
