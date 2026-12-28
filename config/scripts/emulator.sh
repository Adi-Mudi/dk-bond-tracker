#!/usr/bin/env bash
# Starts an Android emulator with the tools of the Android SDK and waits until it is ready.
# Usage: config/scripts/emulator.sh <Android API: 28 or 36>   (needs KVM and ANDROID_HOME; made for the GitHub runner)
set -euo pipefail
API="${1:?usage: emulator.sh <Android API>}"
SDK="${ANDROID_HOME:?set ANDROID_HOME to the Android SDK}"
KIND=google_apis; if [ "$API" = 28 ]; then KIND=default; fi
IMAGE="system-images;android-$API;$KIND;x86_64"
[ -r /dev/kvm ] && [ -w /dev/kvm ] || { echo "no KVM: the emulator would be too slow"; exit 1; }
"$SDK/cmdline-tools/latest/bin/sdkmanager" --install emulator platform-tools "$IMAGE" >/dev/null
echo no | "$SDK/cmdline-tools/latest/bin/avdmanager" create avd --force --name journeys --package "$IMAGE" --device pixel_6 >/dev/null
nohup "$SDK/emulator/emulator" -avd journeys -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics \
  -gpu swiftshader_indirect -memory 4096 -cores 2 -partition-size 6144 >"${RUNNER_TEMP:-.}/emulator.log" 2>&1 &
ADB="$SDK/platform-tools/adb"
timeout 120 "$ADB" wait-for-device
timeout 300 bash -c "until [ \"\$('$ADB' shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')\" = 1 ]; do sleep 2; done"
for scale in window_animation_scale transition_animation_scale animator_duration_scale; do "$ADB" shell settings put global "$scale" 0; done
"$ADB" shell input keyevent 82
echo "Android $("$ADB" shell getprop ro.build.version.release | tr -d '\r') is ready: $("$ADB" get-serialno), $("$ADB" shell wm size | tr -d '\r')"
