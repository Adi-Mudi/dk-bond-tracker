#!/usr/bin/env bash
# Starts an Android emulator with the tools of the Android SDK and waits until it is ready.
# Usage: config/scripts/emulator.sh <Android API: 28 or 36>   (needs KVM and ANDROID_HOME; made for the GitHub runner)
set -euo pipefail
API="${1:?usage: emulator.sh <Android API>}"
SDK="${ANDROID_HOME:?set ANDROID_HOME to the Android SDK}"
KIND=google_apis; if [ "$API" = 28 ]; then KIND=default; fi
IMAGE="system-images;android-$API;$KIND;x86_64"
LOG="${RUNNER_TEMP:-.}/emulator.log"
ADB="$SDK/platform-tools/adb"
export ANDROID_AVD_HOME="$HOME/.android/avd"   # one folder for avdmanager and emulator, whatever XDG_CONFIG_HOME says
mkdir -p "$ANDROID_AVD_HOME"; : > "$LOG"
tell() { local code=$?; if [ "$code" != 0 ]; then echo "the emulator is not ready (code $code); its log:"; tail -40 "$LOG"; fi; }
trap tell EXIT
if [ ! -r /dev/kvm ] || [ ! -w /dev/kvm ]; then echo "no KVM: the emulator would be too slow"; exit 1; fi
for try in 1 2 3; do   # a package of Google sometimes arrives broken: fetch it again, at most 3 times
  if { yes || true; } | "$SDK/cmdline-tools/latest/bin/sdkmanager" --install emulator platform-tools "$IMAGE" >>"$LOG" 2>&1; then break; fi
  echo "the Android packages did not arrive whole, try $try of 3"
  if [ "$try" = 3 ]; then exit 1; fi
  sleep 10
done
echo no | "$SDK/cmdline-tools/latest/bin/avdmanager" create avd --force --name journeys --package "$IMAGE" --device pixel_6 >>"$LOG" 2>&1
sed -i '/^disk.dataPartition.size/d' "$ANDROID_AVD_HOME/journeys.avd/config.ini"
echo "disk.dataPartition.size=6G" >> "$ANDROID_AVD_HOME/journeys.avd/config.ini"
nohup "$SDK/emulator/emulator" -avd journeys -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics \
  -gpu swiftshader_indirect -memory 4096 -cores 2 >>"$LOG" 2>&1 &
PHONE=$!
for _ in $(seq 1 150); do
  kill -0 "$PHONE" 2>/dev/null || { echo "the emulator has stopped"; exit 1; }
  if [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then break; fi
  sleep 2
done
[ "$("$ADB" shell getprop sys.boot_completed | tr -d '\r')" = 1 ]
for scale in window_animation_scale transition_animation_scale animator_duration_scale; do "$ADB" shell settings put global "$scale" 0; done
"$ADB" shell input keyevent 82
echo "Android $("$ADB" shell getprop ro.build.version.release | tr -d '\r') is ready: $("$ADB" get-serialno), $("$ADB" shell wm size | tr -d '\r')"
