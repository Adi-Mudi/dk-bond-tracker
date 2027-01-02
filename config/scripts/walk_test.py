"""Proves the app for the walk by hand (apps/frontend/integration_test/walk_test.dart) on an emulator with a PIN.

walk_test.py prove <walk apk> <older apk>   the older app with 13 bonds, the walk over it, the older app back
walk_test.py numbers <5210 apk> <5211 apk>  makes the second file from the first: nothing but the app number differs

Only adb touches the phone: real touches, real keys. Every fault ends the run with code 1. DKBT_DEVICE names the device.
"""

import hashlib
import html
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from contextlib import closing
from pathlib import Path

APP = "com.dkbondtracker.app.test"  # never the original app
PAGE = "/data/local/tmp/page.xml"
PIN = "1111"
NODE = re.compile(r'<node((?:[^">]|"[^"]*")*)>')
OURS = "files/journeys/"
# What may change outside: the engine that each app unpacks for itself, and what Android writes.
UNPACKED, ANDROID = "files/flet/", ("cache/", "code_cache/", "files/profileInstalled", "files/profileinstaller")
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


def reach(words, exact=True, turns=25):
    """Moves the page with a finger until the words stand in the middle part, or stay where they are: a fixed button."""
    wide, high = size()
    before = None
    for turn in range(turns):
        found = find(words, exact)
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
    tap(reach(words, exact))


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
        time.sleep(1)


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


def install(apk, number="5210"):
    force_stop()
    say(f"install -r {apk}: {adb('install', '-r', apk, limit=300).split()[-1]}")
    found = re.search(r"versionCode=(\d+)", adb("shell", f"dumpsys package {APP}"))[1]
    say(f"app number on the phone: {found}")
    if found != number:
        stop(f"the number must be {number}")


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
            return press("OK")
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
        if letters := field("YOUR GOAL")[0]:
            break
    else:
        stop("no touch on the keyboard wrote a letter")
    say(f"a touch on the keyboard of Android wrote {letters!r}")
    for _ in range(len(letters) + 2):
        adb("shell", "input keyevent DEL")
    close_keyboard()


def choose(box, value):
    """Opens a list and moves it with a finger to the value."""
    tap_on(box)
    for _ in range(30):
        if find(value):
            time.sleep(0.5)
            return press(value)
        _, left, top, right, bottom = see("Popup menu")[:5]
        across, part = (left + right) // 2, (bottom - top) // 5
        adb("shell", f"input swipe {across} {bottom - part} {across} {top + part} 600")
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
    see("Moved to Portfolio", exact=False)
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
    tap_on("Reconciled")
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


def prove(walk_apk, older_apk):
    if "1" not in adb("shell", "getprop ro.kernel.qemu; getprop ro.boot.qemu"):
        stop("this is no emulator")
    adb("shell", "svc power stayon true; settings put secure show_ime_with_hard_keyboard 1")
    adb("shell", "input keyevent WAKEUP; input keyevent 82")
    WATCH.start()
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        pin_is_set()
        say("=== a: the older app")
        kept, bonds = older_app(older_apk, folder)
        say("=== b: the walk")
        install(walk_apk)
        start()
        walk()
        nobody_asked()
        home_and_back()
        nobody_asked()
        force_stop()
        start()
        after_restart()
        nobody_asked()
        force_stop()
        same(kept, files(), "after the walk")
        say("=== c: the older app comes back")
        install(older_apk)
        same(kept, files(), "the older app is back, not yet opened")
        start()
        watchlist()
        if "value: invented" not in log():
            stop(f"the secret of the older app is lost: {log()[-500:]}")
        say("the older app still reads its secret")
        force_stop()
        version, later = saved(folder, "after")
        if (version, later) != (7, bonds):
            stop(f"the older app has other bonds now: version {version}, {len(later)} bonds")
        say("the older app opened with the same 13 bonds in version 7")
        say(f"=== d: what lies in {OURS}")
        for one in sorted(files()):
            if one.startswith(OURS):
                say(f"  {one}")
        nobody_asked()
        say("=== the same app with the number 5211")
        renumber(walk_apk, str(folder / "walk-5211.apk"))
        install(str(folder / "walk-5211.apk"), "5211")
        start()
        after_restart()
        nobody_asked()
        say(f"every window that was in front: {WATCH.seen}")
    say("the walk is proved")


def tool(name):
    return str(max(Path(os.environ["ANDROID_HOME"]).glob(f"build-tools/*/{name}")))


def debug_key():
    """The debug key that Gradle made for this machine; Gradle follows XDG_CONFIG_HOME."""
    homes = [os.environ.get(name) for name in ("ANDROID_USER_HOME", "XDG_CONFIG_HOME", "HOME")]
    places = [Path(home) / more for home in homes if home for more in ("debug.keystore", ".android/debug.keystore")]
    return next((str(one) for one in places if one.is_file()), None) or stop(f"no debug key in {places}")


def signer(apk):
    said = subprocess.run(
        [tool("apksigner"), "verify", "--print-certs", apk], capture_output=True, text=True, check=True
    )
    return re.findall(r"certificate SHA-256 digest: (\w+)", said.stdout)


def renumber(one, two):
    """A second build packs its inner files anew, so the second file is the first with one number changed."""
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(one) as old:
        raw = Path(work) / "raw.apk"
        with zipfile.ZipFile(raw, "w") as new:
            for entry in old.infolist():
                data = old.read(entry)
                if entry.filename == "AndroidManifest.xml":
                    number, other = (b"\x08\x00\x00\x10" + code.to_bytes(4, "little") for code in (5210, 5211))
                    if data.count(number) != 1:
                        stop(f"the number stands {data.count(number)} times in the manifest")
                    data = data.replace(number, other)
                new.writestr(entry, data)
        key = ["--ks", debug_key(), "--ks-pass", "pass:android"]
        for order in (
            [tool("zipalign"), "-P", "16", "-f", "4", str(raw), two],
            [tool("apksigner"), "sign", *key, two],
        ):
            subprocess.run(order, check=True)
    if not signer(one) or signer(one) != signer(two):
        stop(f"the two files are signed by different keys: {signer(one)} {signer(two)}")


def numbers(one, two):
    """The two files hold the same, only the manifest tells another number; what they say stands beside their sums."""
    renumber(one, two)
    sums = []
    for name in (one, two):
        with zipfile.ZipFile(name) as app:
            sums.append({entry: hashlib.sha256(app.read(entry)).hexdigest() for entry in app.namelist()})
    other = sorted(entry for entry in {*sums[0], *sums[1]} if sums[0].get(entry) != sums[1].get(entry))
    say(f"{len(sums[0])} files in each app, different: {other}")
    beside = []
    for name, number in ((one, 5210), (two, 5211)):
        told = subprocess.run(
            [tool("aapt2"), "dump", "badging", name], capture_output=True, text=True, check=True
        ).stdout
        what = re.match(r"package: name='([^']*)' versionCode='(\d+)' versionName='([^']*)'", told)
        if not what or what.groups()[:2] != (APP, str(number)):
            stop(f"{name} must be {APP} {number}, but it says: {told[:200]}")
        code = hashlib.sha256(Path(name).read_bytes()).hexdigest()
        beside.append(f"{code}  {Path(name).name}  {' '.join(what.groups())}")
        say(beside[-1])
    Path(one).with_name("walk-files.txt").write_text("\n".join(beside) + "\n", encoding="utf-8")
    asked = [[tool("aapt2"), "dump", "xmltree", "--file", "AndroidManifest.xml", name] for name in (one, two)]
    told = [subprocess.run(ask, capture_output=True, text=True, check=True).stdout.splitlines() for ask in asked]
    lines = [pair for pair in zip(*told, strict=True) if pair[0] != pair[1]]
    say(f"different lines in the manifest: {lines}")
    # The signature names the sum of the manifest, so its three files follow the number; nothing else may differ.
    signed = {name for name in other if re.fullmatch(r"META-INF/(MANIFEST\.MF|[A-Z0-9_]+\.(SF|RSA))", name)}
    if set(other) - signed != {"AndroidManifest.xml"} or len(lines) != 1 or "versionCode" not in lines[0][0]:
        stop("the two files differ in more than the number")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("prove", "numbers"):
        stop(__doc__)
    {"prove": prove, "numbers": numbers}[sys.argv[1]](*sys.argv[2:])
