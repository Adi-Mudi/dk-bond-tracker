"""Proves the app for the walk by hand (apps/frontend/integration_test/walk_test.dart) on an emulator with a PIN.

walk_test.py prove <walk apk> <older apk>   on this branch only: 20 swipes without and 20 after a reading of the screen
walk_test.py number <apk>                   what the finished file says of itself stands beside its sum in walk-files.txt

Only adb touches the phone: real touches, real keys. Every fault ends the run with code 1. DKBT_DEVICE names the device.
"""

import hashlib
import html
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from pathlib import Path

APP = "com.dkbondtracker.app.test"  # never the original app
PAGE = "/data/local/tmp/page.xml"
NUMBER = "5211"  # of the app before, of ours and of the app that comes back
PIN = "1111"
NODE = re.compile(r'<node((?:[^">]|"[^"]*")*)>')
OURS = "files/journeys/"
# What may change outside: what each app unpacks for itself (the engine; the pages of a debug build), what Android writes,
# and a new copy of the public certificate list, which the engine makes at every start, the older app too.
CERTIFICATES = re.compile(r"files/data/tmp\w+cacert\.pem")
UNPACKED, ANDROID = (
    "files/flet/",
    ("app_flutter/", "cache/", "code_cache/", "files/profileInstalled", "files/profileinstaller"),
)
ASKS = re.compile(r"biometric|credential|confirmlock|confirmdevice|keyguard|bouncer|fingerprint", re.IGNORECASE)
LOCK_WORDS = ("Unlock to view your bonds", "Use PIN", "Enter your PIN", "Confirm your PIN", "Verify it")
BOND, ISIN, GOAL = "EXAMPLE GARDEN HOUSING LIMITED", "INE000B07017", "House by the sea"


def say(text):
    sys.stdout.write(f"{text}\n")
    sys.stdout.flush()


def stop(text):
    raise SystemExit(f"STOP: {text}")


def adb(*words, limit=60, check=True, binary=False):
    asked = ["adb", "-s", os.environ["DKBT_DEVICE"], *words]
    ran = subprocess.run(asked, capture_output=True, timeout=limit, check=False)
    if check and ran.returncode:
        stop(f"adb {' '.join(words)[:200]}: {ran.stderr.decode()[-300:]} {ran.stdout.decode()[-300:]}")
    return ran.stdout if binary else ran.stdout.decode(errors="replace").replace("\r", "")


def inside(order):
    return adb("shell", f"run-as {APP} sh -c '{order}'")


def files():
    """{file of the app: its sum}, every file in its private folder."""
    lines = inside("find . -type f -exec sha256sum {} +").splitlines()
    return {line[66:].removeprefix("./"): line[:64] for line in lines if line.strip()}


class Watch(threading.Thread):
    """Writes down every window in front, several times a second: a question of Android cannot hide between two looks."""

    def __init__(self):
        super().__init__(daemon=True)
        self.seen = []
        self.asked = []

    def run(self):
        while True:
            try:
                said = adb("shell", "dumpsys window | grep -E mCurrentFocus", check=False)
            except subprocess.TimeoutExpired:
                continue
            for name in re.findall(r"mCurrentFocus=Window\{\S+ \S+ ([^}]+)\}", said):
                if name not in self.seen:
                    self.seen.append(name)
                if ASKS.search(name):
                    self.asked.append(name)
            time.sleep(0.2)


WATCH = Watch()


def look():
    """The page as Android tells it: [(words, left, top, right, bottom, can be tapped, class)]."""
    for _ in range(8):
        said = adb("shell", f"rm -f {PAGE}; uiautomator dump {PAGE} 2>&1; cat {PAGE}", check=False)
        found = re.search(r"<\?xml.*</hierarchy>", said, re.DOTALL)
        if not found:
            time.sleep(1)
            continue
        nodes, packages = [], set()
        for written in NODE.findall(found[0]):
            node = {name: html.unescape(told) for name, told in re.findall(r'([\w-]+)="([^"]*)"', written)}
            box = [int(one) for one in re.findall(r"-?\d+", node.get("bounds"))]
            words = node.get("text") or node.get("content-desc") or ""
            packages.add(node.get("package"))
            nodes.append((words, *box, node.get("clickable") == "true", node.get("class")))
        everything = "\n".join(one[0] for one in nodes)
        if "t responding" in everything and "Bond Alert" not in everything:  # the late System UI of a new emulator
            tap(next(one for one in nodes if one[0] == "Wait"))
            continue
        if "keeps stopping" in everything or "t responding" in everything:
            stop(f"Android says: {everything}")
        if lock := [one for one in LOCK_WORDS if one in everything]:
            stop(f"a lock page or a question of Android: {lock} in {packages}")
        return nodes
    return stop(f"no page of the phone: {said[-300:]}")


def tap(node):
    x, y = (node[1] + node[3]) // 2, (node[2] + node[4]) // 2
    adb("shell", f"input tap {x} {y}")
    time.sleep(0.8)


def find(words, exact=True):
    def good(said):
        return said == words or words in said.split("\n") if exact else words in said

    found = [one for one in look() if good(one[0]) and one[3] > one[1] and one[4] > one[2]]
    return sorted(found, key=lambda one: (not one[5], (one[3] - one[1]) * (one[4] - one[2])))


def texts():
    return [one[0].replace("\n", " | ") for one in look() if one[0]]


def see(words, limit=60, exact=True):
    end = time.monotonic() + limit
    while True:
        if found := find(words, exact):
            return found[0]
        if time.monotonic() > end:
            stop(f"never on the page: {words!r}. There is: {texts()}")
        time.sleep(0.5)


def gone(words, limit=30):
    end = time.monotonic() + limit
    while find(words, exact=False):
        if time.monotonic() > end:
            stop(f"still on the page: {words!r}")
        time.sleep(0.5)


def size():
    return [int(one) for one in re.findall(r"(\d+)x(\d+)", adb("shell", "wm size"))[-1]]


def reach(words, exact=True, turns=25, touch=False):
    """Moves the page with a finger until the words stand in the middle part, or stay where they are: a fixed button."""
    wide, high = size()
    before = None
    for turn in range(turns):
        close_keyboard()  # a finger on the keyboard moves no page
        found = [one for one in find(words, exact) if one[5] or not touch]  # the title of a page is no button
        for node in found:
            if high * 0.14 < (node[2] + node[4]) // 2 < high * 0.80 or node[:5] == before:
                return node
        before = found[0][:5] if found else None
        up = turn < turns * 0.6
        start, end = (0.68, 0.42) if up else (0.42, 0.68)
        adb("shell", f"input swipe {wide // 2} {int(high * start)} {wide // 2} {int(high * end)} 600")
        time.sleep(0.6)
    return stop(f"not reached: {words!r}. There is: {texts()}")


def tap_on(words, exact=True):
    reach(words, exact, touch=True)
    time.sleep(1)  # a touch on a list that still glides only stops it
    tap(find(words, exact)[0])


def press(words, exact=True):
    tap(see(words, exact=exact))


def tab(name):
    """An entry of the menu at the bottom: the lowest one with that name."""
    see(name)
    tap(max(find(name), key=lambda one: one[2]))


def typed(text):
    adb("shell", f"input text '{text.replace(' ', '%s')}'")
    time.sleep(0.8)


def keyboard():
    return "mInputShown=true" in adb("shell", "dumpsys input_method | grep mInputShown", check=False)


def close_keyboard():
    if keyboard():
        adb("shell", "input keyevent BACK")
        for _ in range(20):
            time.sleep(0.5)
            if not keyboard():
                return
        stop("the keyboard of Android does not close")


def field(above):
    """The box to type into that comes first after these words: Android 9 does not tell the name of an empty box."""
    top = reach(above, exact=False)[2]
    boxes = [one for one in look() if one[6].endswith("EditText") and one[2] >= top]
    return min(boxes, key=lambda one: (one[2], one[1])) if boxes else stop(f"no box after {above!r}: {texts()}")


def write(above, text):
    """A tap brings the real keyboard, and the typed keys arrive in the box."""
    tap(field(above))
    for _ in range(20):
        if keyboard():
            break
        time.sleep(0.5)
    else:
        stop(f"the keyboard of Android did not come after {above!r}")
    typed(text)
    close_keyboard()
    if field(above)[0].replace(",", "") != text:
        stop(f"the box after {above!r} holds {field(above)[0]!r}, not {text!r}")


def start():
    adb("logcat", "-c", check=False)
    adb("shell", f"am start -W -n {APP}/com.dkbondtracker.app.MainActivity", limit=300)


def force_stop():
    adb("shell", f"am force-stop {APP}")


def log():
    return adb("logcat", "-d", "-v", "raw", "-s", "flutter:V")


def ready(limit=300):
    end = time.monotonic() + limit
    while "WALK: ready" not in (said := log()):
        if "WALK: no start" in said or time.monotonic() > end:
            stop(f"the app is not ready: {said[-3000:]}")
        time.sleep(1)


def watchlist(count=13):
    ready()
    tab("Watchlist")
    see(f"All, {count} bonds")


def install(apk):
    force_stop()
    say(f"install -r {apk}: {adb('install', '-r', apk, limit=300).split()[-1]}")
    found = re.search(r"versionCode=(\d+)", adb("shell", f"dumpsys package {APP}"))[1]
    say(f"app number on the phone: {found}")
    if found != NUMBER:
        stop(f"the number must be {NUMBER}")


def saved(folder, name):
    """The database in files/ of the stopped app: its version and the rows of its bonds."""
    for end in ("", "-wal"):
        if f"files/bonds.db{end}" in files():
            data = adb("exec-out", f"run-as {APP} cat files/bonds.db{end}", binary=True, limit=300)
            (folder / f"{name}.db{end}").write_bytes(data)
    with closing(sqlite3.connect(folder / f"{name}.db")) as conn:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        asked = "SELECT b.isin, p.*, w.* FROM watchlist_entry w JOIN bond_position p ON p.id = w.bond_position_id "
        asked += "JOIN bond_instrument b ON b.id = p.bond_instrument_id ORDER BY 1"
        return version, conn.execute(asked).fetchall()


def older_app(apk, folder):
    install(apk)
    inside("rm -rf files databases shared_prefs")
    start()
    watchlist()
    force_stop()
    version, bonds = saved(folder, "before")
    say(f"the older app: database version {version}, {len(bonds)} bonds")
    if (version, len(bonds)) != (7, 13):
        stop("the older app must hold 13 bonds in version 7")
    kept = files()
    if not [one for one in kept if one.startswith("shared_prefs/")]:
        stop("the older app has no secret: nothing would be proved")
    return kept, bonds


def same(kept, now, when):
    """Every file of the older app outside its unpacked engine is the same, and nothing of ours lies beside."""
    other = sorted(one for one in {*kept, *now} if kept.get(one) != now.get(one) and not one.startswith(OURS))
    fault = [one for one in other if not one.startswith((UNPACKED, *ANDROID))]
    fault = [one for one in fault if one in kept or not CERTIFICATES.fullmatch(one)]
    unpacked = [one for one in other if one.startswith(UNPACKED)]
    say(f"{when}: outside {OURS} changed: {len(unpacked)} files of the unpacked engine in {UNPACKED}, and:")
    for one in other:
        if one not in unpacked:
            kind = "new" if one not in kept else "gone" if one not in now else "changed"
            say(f"  {kind}: {one}")
    for one in sorted(kept):
        if not one.startswith((UNPACKED, *ANDROID)):
            say(f"  {'same' if kept[one] == now.get(one) else 'NOT THE SAME'}: {one} {kept[one][:16]}")
    if fault:
        stop(f"{when}: these files must stay as they were: {fault}")


def pin_is_set():
    """Without a PIN Android has nothing to ask, and the walk would prove nothing."""
    adb("shell", f"locksettings set-pin {PIN}")
    said = adb("shell", f"locksettings verify --old {PIN}")
    wrong = adb("shell", "locksettings verify --old 9999", check=False)
    say(f"the PIN is set: right one: {said.strip()} / wrong one: {wrong.strip()}")
    if "success" not in said or "success" in wrong:
        stop("the emulator has no PIN")
    adb("shell", "am start -a android.app.action.CONFIRM_DEVICE_CREDENTIAL", check=False)
    for _ in range(40):
        if WATCH.asked:
            break
        time.sleep(0.5)
    else:
        stop(f"the control question of Android was not seen: {WATCH.seen}")
    say(f"control: Android asks for the PIN when it is told to, and it is seen: {sorted(set(WATCH.asked))}")
    adb("shell", "input keyevent BACK; input keyevent HOME")
    time.sleep(3)
    WATCH.asked.clear()
    WATCH.seen.clear()


def nobody_asked():
    if WATCH.asked:
        stop(f"Android asked: {WATCH.asked}")
    if "WALK: the lock asked" in log():
        stop("the lock of the app asked")
    if faults := re.findall(r"WALK: fault.*|EXCEPTION CAUGHT.*", log()):
        stop(f"a fault in the app: {faults} {log()[-3000:]}")


def choose_day(said):
    """Goes back in the calendar of the form, a tap for each month, and takes the day."""
    tap_on("Purchase Date", exact=False)
    for _ in range(40):
        if day := find(said, exact=False):
            tap(day[0])
            press("OK")
            return time.sleep(2)  # Android 16 brings the keyboard back for the box that was open before
        press("Previous month")
    return stop(f"no day {said}: {texts()}")


def real_keyboard():
    """A touch on the keyboard of Android itself, not a sent key, writes a letter into the box."""
    tap(field("YOUR GOAL"))
    wide, high = size()
    for _ in range(20):
        if keyboard():
            break
        time.sleep(0.5)
    time.sleep(2)
    for part in (0.80, 0.77, 0.84, 0.74):  # the rows of letters, whatever keyboard this Android has
        adb("shell", f"input tap {wide // 2} {int(high * part)}")
        time.sleep(1)
        boxes = [one for one in look() if one[6].endswith("EditText")]  # the page stays as it is, the keyboard open
        if letters := min(boxes, key=lambda one: one[2])[0]:
            break
    else:
        stop("no touch on the keyboard wrote a letter")
    say(f"a touch on the keyboard of Android wrote {letters!r}")
    for _ in range(len(letters) + 2):
        adb("shell", "input keyevent DEL")
    close_keyboard()


def choose(box, value):
    """Opens a list of months or years and moves it with a finger to the value."""
    tap_on(box)
    kind = re.compile(r"\d{4}" if value.isdigit() else r"[A-Z][a-z]{2}")
    for _ in range(30):
        if find(value):
            time.sleep(0.5)
            return press(value)
        rows = [one for one in look() if kind.fullmatch(one[0]) and one[4] > one[2]]  # the list itself has no name
        if rows:
            across, high, low = (rows[0][1] + rows[0][3]) // 2, min(one[2] for one in rows), max(one[4] for one in rows)
            part = (low - high) // 5
            adb("shell", f"input swipe {across} {low - part} {across} {high + part} 600")
        time.sleep(0.8)
    return stop(f"{value} is not in the list {box!r}: {texts()}")


def make_goal():
    tab("Goals")
    press("FORM (", exact=False)
    real_keyboard()
    write("YOUR GOAL", GOAL)
    choose("Start date, month", "Jan")
    choose("Start date, year", "2027")
    choose("End date, month", "Dec")
    choose("End date, year", "2029")
    write("End date, year", "5000")
    tap_on("Save goal")
    gone("Save goal")
    see(GOAL, exact=False)
    say(f"the goal is saved: {texts()}")


def move_bond():
    watchlist()
    tap_on(f"Details of {ISIN}", exact=False)
    tap_on("Move to Portfolio")
    write("YOUR PURCHASE", "5")
    write("Maximum ₹", "50000")
    write("Purchase Date", "Grip")
    choose_day("November 3, 2025")
    tap_on("Move to Portfolio")
    see("Did you get these payouts?")
    press("Received on 20 Sep 2026")
    press("Move with 1 payout")
    gone("Move with 1 payout")  # the message "Moved to Portfolio" goes away before a slow phone is read
    watchlist(12)
    say("the bond is moved to the Portfolio, its payout of 20 Sep 2026 stays Due")


def open_bond():
    tab("Portfolio")
    if not find("Sync this bond"):
        press(f"Open {BOND}", exact=False)
    see("Sync this bond")


def save_payment():
    open_bond()
    tap_on("Enter payment")
    press("After TDS", exact=False)
    reach("Reconciled")
    tap_on("On time")
    tap_on("Save payment")
    see("It cannot be changed later.")
    press("Save payment")
    gone("It cannot be changed later.")
    reach("Paid ₹", exact=False)
    say(f"the payment is saved: {texts()}")


def look_around():
    """The eye, Payout Details, Settings and the list that is left."""
    press("Hide amounts")
    see("••••", exact=False)
    press("Show amounts")
    gone("••••")
    say("the eye hides and shows the amounts")
    press("Back")
    press("Payout Details")
    see("Cashflow Matrix", exact=False)
    tab("More")
    press("Settings")
    time.sleep(2)
    say(f"Settings: {texts()}")
    watchlist(12)


def walk():
    """Watchlist, goal, move, payment, Payout Details, eye and settings, as the tester does it."""
    watchlist()
    say(f"the Watchlist: {texts()}")
    make_goal()
    move_bond()
    save_payment()
    look_around()


def home_and_back():
    adb("shell", "input keyevent HOME")
    time.sleep(3)
    start()
    time.sleep(3)
    see("Watchlist")
    say("after Home and back the pages are there at once")


def after_restart():
    """The goal, the bought bond, its payment and the 12 other bonds are there again."""
    watchlist(12)
    tab("Goals")
    see(GOAL, exact=False)
    open_bond()
    reach("20 Sep 2026\nLatest\nPaid ₹", exact=False)
    say(f"after a new start everything is there: {texts()}")


SEEN = Path(os.environ.get("RUNNER_TEMP", "build")) / "seen"  # the workflow keeps this folder
STOPPED = 5.0  # a swipe that takes longer is a stop
TURNS = 20  # of A and of B each
LONGEST = 24 * 60  # the job of GitHub ends after 40 minutes, the two builds before this take ten
PICTURES = (  # when the app drew last, in nanoseconds, beside the clock of the phone: does Flutter still get frames?
    "cat /proc/uptime; dumpsys SurfaceFlinger --list | grep dkbond | while read -r one; do "
    'echo "$one"; dumpsys SurfaceFlinger --latency "$one" | grep -v "^0\\|^$" | tail -n 3; done'
)
LOOKS = (  # first what only reads; the signal to the app comes last, because a signal can wake a thread that sleeps
    ("input", "dumpsys input"),
    ("accessibility", "dumpsys accessibility"),
    ("processor", "top -b -n 1 -H -p PID"),
    ("vsync", "dumpsys SurfaceFlinger | grep -i -A4 vsync"),
    ("pictures", PICTURES),
    ("logcat", "logcat -d -v threadtime -t 400"),
    ("gfxinfo", f"dumpsys gfxinfo {APP}"),
    ("signal", f"run-as {APP} kill -3 PID || su 0 kill -3 PID"),
    ("threads", "sleep 2; su 0 sh -c 'cat $(ls -t /data/anr/* | head -n 1)'"),
)
SHORT = {  # what of each is printed; the whole answer lies in the kept folder
    "input": re.compile(
        r"WaitQueue|OutboundQueue|PendingEvent|FocusedWindow|FocusedApplication|ANR|age=|wait=", re.IGNORECASE
    ),
    "accessibility": re.compile(
        r"Service\[|UiAutomation|touchExploration|isEnabled|Bound services|attributes", re.IGNORECASE
    ),
    "processor": re.compile(r"cpu|%|" + APP[:12] + r"|raster|\.ui|\.io", re.IGNORECASE),
    "vsync": re.compile(r"vsync|phase|enabled|pending", re.IGNORECASE),
    "logcat": re.compile(
        r"injection|not responding|Skipped|viewport|InputDispatcher|ViewRoot|Choreographer|flutter", re.IGNORECASE
    ),
    "gfxinfo": re.compile(r"Total frames|Janky|ViewRootImpl|views", re.IGNORECASE),
    "threads": re.compile(r'^"(main|1\.|Signal)|^  (at|native:)|^  \| (state|sysTid)', re.IGNORECASE),
}


def no_pin():
    """With a PIN a lock page of Android could take the touches."""
    said = adb("shell", "locksettings verify", check=False)
    if "success" not in said:
        stop(f"a PIN is set, or Android does not tell: {said[-300:]}")
    say(f"no PIN is set: {said.strip()}")


def quiet():
    """Ends the pictures that the step before takes every 5 seconds: the phone of the case had none of them."""
    for _ in range(20):  # between two sleeps it takes the picture
        for folder in Path("/proc").glob("[0-9]*"):
            try:
                words = (folder / "cmdline").read_bytes().split(b"\0")
                parent = int((folder / "stat").read_text().rsplit(")", 1)[1].split()[1])
                if words[:2] == [b"sleep", b"5"] and b"_temp/" in Path(f"/proc/{parent}/cmdline").read_bytes():
                    os.kill(parent, 15)
                    return say("the pictures every 5 seconds are ended")
            except (OSError, IndexError):
                continue
        time.sleep(0.5)
    return say("no pictures every 5 seconds are taken, or they were not found")


def evidence(name, going):
    """Everything of LOOKS in turn; before and after each stands whether the touch still waits."""
    began = time.monotonic()
    process = adb("shell", f"pidof {APP}", check=False).strip()
    say(f"--- STOP {name}, process {process}")
    for what, order in LOOKS:
        before = going.poll() is None
        try:
            told = adb("shell", order.replace("PID", process), limit=20, check=False)
        except subprocess.TimeoutExpired:
            told = "no answer in 20 seconds"
        (SEEN / f"stop-{name}-{what}.txt").write_text(told, encoding="utf-8")
        waits = f"waits before: {before}, after: {going.poll() is None}"
        say(f"--- {what}, {time.monotonic() - began:.1f} s after the stop was seen, the touch {waits}")
        for line in [one for one in told.splitlines() if what not in SHORT or SHORT[what].search(one)][-45:]:
            say(f"    {line[:220]}")


def touch(order, name):
    """Seconds of one order of the finger. Nothing else is asked of the phone unless it takes longer than STOPPED."""
    began = time.monotonic()
    asked = ["adb", "-s", os.environ["DKBT_DEVICE"], "shell", f"input {order}"]
    with subprocess.Popen(asked, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as going:
        try:
            going.wait(STOPPED)
        except subprocess.TimeoutExpired:
            evidence(name, going)
            try:
                going.wait(150)
            except subprocess.TimeoutExpired:
                going.kill()
                say(f"{name}: the touch never came back")
        took = time.monotonic() - began
        said = going.stdout.read().decode(errors="replace").strip()
    if said:
        say(f"{name}: input says: {said[:300]}")
    return took


def form_filled():
    """The form as it was on the phone: name, dates and 5000; nothing is saved."""
    tab("Goals")
    press("FORM (", exact=False)
    write("YOUR GOAL", GOAL)
    choose("Start date, month", "Jan")
    choose("Start date, year", "2027")
    choose("End date, month", "Dec")
    choose("End date, year", "2029")
    write("End date, year", "5000")


def to_the_end(wide, high, name):
    """The end of the page is always the same place, so the box is found again without reading the screen."""
    return [touch(f"swipe {wide // 2} {int(high * 0.7)} {wide // 2} {int(high * 0.25)} 250", name) for _ in range(2)]


def box_of_amount():
    boxes = [one for one in look() if one[6].endswith("EditText") and one[0].replace(",", "") == "5000"]
    return boxes[0] if boxes else stop(f"the box with 5000 is not on the page: {texts()}")


def came():
    for _ in range(12):
        if keyboard():
            time.sleep(1)
            return True
        time.sleep(0.25)
    return False


def opened(spot):
    """A touch on the box brings the keyboard; only dumpsys is asked. Gives the seconds and whether the page was read."""
    took = touch(f"tap {spot[0]} {spot[1]}", "tap")
    if came():
        return took, False
    box = box_of_amount()  # a reading, so it is counted in the table; it shows why the touch missed
    now = ((box[1] + box[3]) // 2, (box[2] + box[4]) // 2)
    say(f"the touch at {spot} brought no keyboard; the box is at {now}, the page: {texts()}")
    took = max(took, touch(f"tap {now[0]} {now[1]}", "second tap"))
    return (took, True) if came() else stop("the keyboard did not open, also not after a second touch")


def no_answer_window():
    """Takes Android's "is not responding" away, or the next turn would touch that window."""
    if "Not Responding" in adb("shell", "dumpsys window | grep mCurrentFocus", check=False):
        said = adb("shell", f"uiautomator dump {PAGE} 2>&1; cat {PAGE}", check=False)
        found = re.search(r'text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', said)
        if not found:
            stop(f"Android says the app does not respond, and there is no Wait: {said[-500:]}")
        left, top, right, low = map(int, found.groups())
        adb("shell", f"input tap {(left + right) // 2} {(top + low) // 2}")
        say("Android said: not responding. Wait was tapped")
        time.sleep(3)


def prepared():
    """Gives the place of the box at the end of the page and the swipe of the phone, in the size of this screen."""
    wide, high = size()
    close_keyboard()
    to_the_end(wide, high, "before")
    time.sleep(2)
    box = box_of_amount()
    spot = ((box[1] + box[3]) // 2, (box[2] + box[4]) // 2)
    opened(spot)
    page = [one for one in look() if one[6].endswith("ScrollView")]
    low = max(one[4] for one in page) if page else high
    start, end = int(high * 1450 / 2340), int(high * 700 / 2340)  # the phone has 1080 x 2340
    if start > low - 20:  # the finger of the phone touched the app, not the keyboard
        start, end = low - 20, low - 20 - (start - end)
    across = int(wide * 1060 / 1080)
    swipe = f"swipe {across} {start} {across} {max(end, int(high * 0.1))} 500"
    say(f"screen {wide}x{high}, box at {spot}, the page ends at {low} with the keyboard open, the finger: {swipe}")
    top = box_of_amount()[2]
    took = touch(swipe, "trial")
    time.sleep(1)
    later = [one[2] for one in look() if one[6].endswith("EditText") and one[0].replace(",", "") == "5000"]
    shown = keyboard()
    say(f"trial: {took:.1f} s, keyboard after it: {shown}, the box was at {top} and is at {later}")
    if later == [top] and shown:  # a closed keyboard shows too that the app got the finger, and the page may jump back
        stop("the swipe did not reach the page: nothing would be measured")
    return wide, high, spot, swipe


def turn(number, kind, wait, place):
    """One line of the table."""
    wide, high, spot, swipe = place
    name = f"{number:02d}{kind}"
    close_keyboard()
    before = [*to_the_end(wide, high, f"{name}-before")]
    time.sleep(1)
    tapped, helped = opened(spot)
    before.append(tapped)
    read = None
    if kind == "A":
        time.sleep(wait)
    else:
        began = time.monotonic()
        said = adb("shell", f"rm -f {PAGE}; uiautomator dump {PAGE} 2>&1", check=False)
        read = time.monotonic() - began
        if "dumped to" not in said:
            say(f"{name}: the reading failed: {said.strip()[-200:]}")
        time.sleep(wait)
    if not keyboard():
        stop(f"{name}: the keyboard is not open before the swipe")
    clock = adb("shell", "date +%H:%M:%S.%N").strip()[:12]
    took = touch(swipe, name)
    after = keyboard()
    no_answer_window()
    return number, kind, wait, read, clock, took, after, max(before), helped


def table(rows):
    say("turn kind wait  reading  phone time    swipe s  keyboard after  longest touch before  read before")
    for number, kind, wait, read, clock, took, after, before, helped in rows:
        reading = "-" if read is None else f"{read:.1f}"
        told = " STOP" if took > STOPPED else ""
        told += " STOP BEFORE" if before > STOPPED else ""
        shown = "open" if after else "closed"
        say(
            f"{number:4d} {kind:4} {wait:4d} {reading:>8}  {clock:12} {took:8.1f}  {shown:14} {before:8.1f}{'  yes' if helped else ''}{told}"
        )
    counted = {}
    for kind in "AB":
        mine = [row for row in rows if row[1] == kind]
        counted[kind] = sum(row[5] > STOPPED for row in mine)
        longest = max((row[5] for row in mine), default=0)
        say(f"{kind}: {len(mine)} swipes, {counted[kind]} stops, the longest {longest:.1f} s")
    early = sum(row[7] > STOPPED for row in rows)
    say(f"stops of a touch before the measured swipe: {early}")
    return sum(counted.values()) + early


def prove(walk_apk, _older_apk):
    """Only the question of this branch: does a swipe stand still after a reading of the screen (B), or without one (A)?"""
    if "1" not in adb("shell", "getprop ro.kernel.qemu; getprop ro.boot.qemu"):
        stop("this is no emulator")
    adb("shell", "svc power stayon true; settings put secure show_ime_with_hard_keyboard 1")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", f"settings put global {scale} 1")  # emulator.sh sets 0, and then the title of the app never moves
    adb("shell", "input keyevent WAKEUP; input keyevent 82")
    SEEN.mkdir(parents=True, exist_ok=True)
    no_pin()
    quiet()
    adb("logcat", "-G", "16M", check=False)
    force_stop()
    say(f"install -r {walk_apk}: {adb('install', '-r', walk_apk, limit=300).split()[-1]}")
    start()
    ready()
    form_filled()
    place = prepared()
    rows, began = [], time.monotonic()
    try:
        for number in range(1, 2 * TURNS + 1):
            if time.monotonic() - began > LONGEST:
                break
            kind = "A" if number % 2 else "B"
            wait = 10 if kind == "A" else (1, 3, 7)[(number // 2 - 1) % 3]
            rows.append(turn(number, kind, wait, place))
            say(f"turn {number} {kind}: {rows[-1][5]:.1f} s")
    finally:  # also after a fault the lines so far are shown
        (SEEN / "logcat-of-the-turns.txt").write_text(adb("logcat", "-d", "-v", "threadtime"), encoding="utf-8")
        stops = table(rows)
    close_keyboard()
    see("Save goal")
    box_of_amount()
    say("the form still stands there, no goal was saved")
    if stops:
        stop(f"{stops} stops, see the table")
    if len(rows) < 2 * TURNS:
        stop(f"only {len(rows)} of {2 * TURNS} turns in {LONGEST} seconds")
    say("no stop in these swipes. This emulator is not the phone: that is NO proof that the app is good")


def tool(name):
    return str(max(Path(os.environ["ANDROID_HOME"]).glob(f"build-tools/*/{name}")))


def number(apk):
    """The name and the number stand in the finished file itself, or the run is red."""
    asked = [tool("aapt2"), "dump", "badging", apk]
    told = subprocess.run(asked, capture_output=True, text=True, check=True).stdout
    what = re.match(r"package: name='([^']*)' versionCode='(\d+)' versionName='([^']*)'", told)
    if not what or what.groups()[:2] != (APP, NUMBER):
        stop(f"{apk} must be {APP} {NUMBER}, but it says: {told[:200]}")
    code = hashlib.sha256(Path(apk).read_bytes()).hexdigest()
    line = f"{code}  {Path(apk).name}  {' '.join(what.groups())}"
    Path(apk).with_name("walk-files.txt").write_text(line + "\n", encoding="utf-8")
    say(line)


if __name__ == "__main__":
    if [sys.argv[1:2], len(sys.argv)] not in ([["prove"], 4], [["number"], 3]):
        stop(__doc__)
    {"prove": prove, "number": number}[sys.argv[1]](*sys.argv[2:])
