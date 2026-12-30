# Read by journeys.sh, only for an emulator: the app lock with the real unlock window of Android and false fingers.
# The emulator gets a PIN and one finger; a finger that it does not know must not open the app, the known one must.
PIN=1111; KNOWN=1; STRANGER=9
touch_with() { "${PHONE[@]}" emu finger touch "$1" >/dev/null; sleep 1; "${PHONE[@]}" emu finger remove >/dev/null; }
page() { "${PHONE[@]}" shell 'uiautomator dump /data/local/tmp/page.xml >/dev/null 2>&1; cat /data/local/tmp/page.xml' 2>/dev/null || true; }
fingers() { "${PHONE[@]}" shell dumpsys fingerprint | grep -oE '"count":[0-9]+' | head -1 | cut -d: -f2; }
place_of() {   # place_of <page> <words>: the middle of the first button with exactly one of these words
  python3 -c '
import re, sys
for node in re.findall(r"<node [^>]*>", sys.argv[1]):
    text = re.search(r" text=\"([^\"]*)\"", node)[1].strip().lower()
    box = re.search(r"bounds=\"\[(\d+),(\d+)\]\[(\d+),(\d+)\]\"", node)
    if text in sys.argv[2].split("|") and box:
        left, top, right, bottom = map(int, box.groups())
        print((left + right) // 2, (top + bottom) // 2)
        break' "$1" "$2"
}
enroll() {   # the pages of Android differ between its versions, so each page is read and answered
  local seen place
  "${PHONE[@]}" shell locksettings set-pin "$PIN"
  "${PHONE[@]}" shell am start -W -a android.settings.FINGERPRINT_ENROLL >/dev/null
  for _ in $(seq 1 60); do
    if [ "$(fingers)" = 1 ]; then "${PHONE[@]}" shell input keyevent HOME; echo "the emulator knows one finger"; return; fi
    seen="$(page)"
    if [[ "$seen" == *'password="true"'* ]]; then
      "${PHONE[@]}" shell "input text $PIN; input keyevent ENTER"
    else
      place="$(place_of "$seen" 'next|more|i agree|agree|continue|start|ok|use fingerprint|got it')"
      if [ -n "$place" ]; then "${PHONE[@]}" shell "input tap $place"; else touch_with "$KNOWN"; fi
    fi
    sleep 1
  done
  echo "the last page:"; page | grep -oE ' text="[^"]+"' | head -30
  stop "the finger could not be set up"
}
says() { [[ "$(log)" == *"JOURNEYS: $1"* ]]; }
waits_for() { for _ in $(seq 1 60); do if says "$1"; then return; fi; sleep 1; done; log; stop "the app never said: $1"; }

trap 'network enable; "${PHONE[@]}" shell locksettings clear --old "$PIN" || true' EXIT
enroll
start 7
waits_for "Android asks for the finger"
sleep 3
touch_with "$STRANGER"
sleep 3
if says "Android said true"; then stop "a finger that the phone does not know opened the app"; fi
echo "the strange finger did not open the app"
touch_with "$KNOWN"
finish 7 passed
"${PHONE[@]}" shell locksettings clear --old "$PIN"
trap 'network enable' EXIT
