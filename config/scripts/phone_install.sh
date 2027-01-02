# shellcheck shell=bash
# How journeys.sh and two_apps.sh speak to a phone and put an app on it. They load it (source); it does nothing alone.
# It needs DKBT_DEVICE and "set -euo pipefail" of the script that loads it.
SEEN="${RUNNER_TEMP:+$RUNNER_TEMP/seen}"   # journey-tests.yml keeps this folder, and its 12 last names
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
  within 20 shell 'for one in package_verifier_enable verifier_verify_adb_installs package_verifier_user_consent; do echo "$one: $(settings get global $one)"; done; dumpsys package verifiers | head -n 12' </dev/null || true
}
answers() {   # answers <name> <words for the phone>: does this part of Android still answer?
  if within 20 shell "$2" > /dev/null; then echo "--- $1 answers"; else echo "--- $1 gives no answer, or a fault"; fi
}
# After a command that reached its limit: is the phone silent, full, or does only its installer stand still? Each question
# has its own 20 seconds and a silent one ends nothing: the code of the command before stays the code of the script.
where() {
  local code=0 ASIDE=1   # within is asked again in here, and then it says only its own line
  echo "--- where the phone stands: memory, storage, how much of the app file is there"
  within 20 shell 'grep -E "^(MemFree|MemAvailable|SwapFree):" /proc/meminfo; uptime' || code=$?
  if [ "$code" -ge 124 ]; then echo "--- the phone answers nothing at all"; return; fi
  within 20 shell 'df -h /data; ls -l /data/local/tmp/journeys.apk' || true
  answers system_server 'am get-current-user'; answers "the package service" 'pm path android'
  if [ -z "${EMULATOR:-}" ]; then   # it can be the phone of a person: no word and no picture of its page, no list of its apps
    echo "--- this device is not known to be an emulator, so nothing of its page is shown"
    echo "--- look at the phone: a question can wait there for an answer, for example of Google Play Protect"
  else
    echo "--- who looks at an app before it is installed"; verifier
    echo "--- the words on the page"
    within 20 shell 'rm -f /data/local/tmp/page.xml; uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' | grep -oE ' (text|content-desc)="[^"]+"' | head -n 30 || true
    if [ -n "${SEEN:-}" ]; then
      mkdir -p "$SEEN"; within 20 exec-out screencap -p > "$SEEN/zz-where.png" || true
      if [ -s "$SEEN/zz-where.png" ]; then echo "--- a picture of the page is kept: zz-where.png"; else echo "--- the phone gave no picture"; fi
    fi
    echo "--- open installations"; within 20 shell 'dumpsys package installs | head -n 40' || true
    echo "--- the last lines of the package manager and of low memory"
    within 20 logcat -d -v time -s PackageManager:V PackageInstaller:V PackageInstallerSession:V PackageManagerShellCommand:V \
      installd:V dex2oat:V DefContainer:V StorageManagerService:V vold:V lowmemorykiller:V ActivityManager:W | tail -n 200 || true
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
