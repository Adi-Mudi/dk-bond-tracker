"""A phone with the real app and the TEST app behind `adb`, as config/scripts/two_apps.sh sees it: pages that are tapped and
typed on, processes, ports and the log of Android. FAULT names the one thing that is wrong with it (FEAT-118 XC-9 TC-50)."""

import json
import os
import re
import sys
from pathlib import Path

TEST, REAL = "com.dkbondtracker.app.test", "com.dkbondtracker.app"
USER = {TEST: 10085, REAL: 10086}
COMPANY = {"INE000X07011": "EXAMPLE FINANCE LIMITED", "INE000Z07016": "EXAMPLE POWER LIMITED"}
FILE, FAULT = Path(os.environ["PHONE_STATE"]), os.environ.get("FAULT", "")
s = json.loads(FILE.read_text()) if FILE.exists() else {"front": None, "locked": False, "next": 100, "log": [], "ends": 0, "apps": {}}
for name in USER:
    s["apps"].setdefault(name, {"pid": 0, "port": 0, "bonds": [], "page": "list", "isin": "", "found": False, "focus": None, "yield": ""})


def other(name):
    return REAL if name == TEST else TEST


def start(name):
    app = s["apps"][name]
    if not app["pid"]:
        s["next"] += 1
        app |= {"pid": s["next"], "port": 5000 if FAULT == "one port" else 40000 + s["next"], "page": "list"}


def dies(name, *lines):
    """The process ends without a word of the script; `lines` are what Android writes about it."""
    app = s["apps"][name]
    s["log"] += [one.format(pid=app["pid"], name=name) for one in lines]
    app |= {"pid": 0, "port": 0}


WAYS = {
    "crash": [],  # nobody tells why
    "crash told": ["I am_crash: [0,{pid},{name},0,java.lang.Error]", "I am_kill : [0,{pid},{name},900,crash]"],
    "crash, then tidied": ["I am_crash: [0,{pid},{name},0,java.lang.Error]", "I am_kill : [0,{pid},{name},900,empty #17]"],
    "hangs": ["I am_anr  : [0,{pid},{name},0,Input dispatching timed out]", "I am_kill : [0,{pid},{name},900,bg anr]"],
    "another is ended": ["I am_kill : [0,1{pid},{name},900,empty #17]", "I am_kill : [0,{pid},org.else,900,empty #17]"],
    "too much used": ["I am_kill : [0,{pid},{name},900,too many file descriptors]"],
    "android once": ["I am_kill : [0,{pid},{name},900,empty #17]"],
    "crash after an end": ["I am_kill : [0,{pid},{name},900,empty #17]", "I am_crash: [0,1{pid},{name},0,java.lang.Error]"],
    "android always": ["I am_kill : [0,{pid},{name},906,cached #33]"],
    "little memory once": ["I lowmemorykiller: Killing 'bondtracker.app.test' ({pid}), uid 10085, adj 900"],
}


def front(name):
    reopened = not s["apps"][name]["pid"] and s["apps"][name]["bonds"]
    start(name)
    s["front"], s["locked"] = name, name == REAL
    away = other(name)
    if s["apps"][away]["pid"] and (FAULT == "never together" or (FAULT == "never again together" and reopened)):
        dies(away)
    if FAULT == "foreign bond, then ended" and name == TEST and s["apps"][REAL]["pid"] and s["apps"][REAL]["bonds"]:
        dies(REAL, *WAYS["android once"])
    if FAULT in WAYS and name == REAL and s["apps"][REAL]["bonds"] == [] and s["apps"][TEST]["pid"] and not (FAULT.endswith("once") and s["ends"]):
        s["ends"] += 1
        dies(TEST, *WAYS[FAULT])


def moves():
    """Something changes between two looks of the script, while both pages stay as good as before."""
    test, real = s["apps"][TEST], s["apps"][REAL]
    if FAULT == "another process" and test["pid"] and real["bonds"]:
        test["pid"] = 999
    if FAULT == "another port" and test["pid"] and real["bonds"]:
        test["port"] = 49999
    if FAULT == "another port when alone" and test["pid"] and test["bonds"] and real["bonds"] and not real["pid"]:
        test["port"] = 49999


def parts():
    """What stands on the page: words, place, kind."""
    name = s["front"]
    if s["locked"]:
        return [("", 900, "password")]
    app = s["apps"][name]
    if FAULT == "fault page" and name == REAL and s["apps"][TEST]["pid"]:
        return [("The app could not start", 100, ""), ("Try again", 200, "")]
    tabs = [("Watchlist&#10;Tab 2 of 5", 1000, "")]
    if app["page"] == "list":
        bonds = list(app["bonds"])
        if FAULT.startswith("foreign bond") and s["apps"][other(name)]["bonds"] and app["bonds"]:
            bonds += s["apps"][other(name)]["bonds"]
        shown = [] if FAULT == "bond unseen" and len(s["apps"][REAL]["bonds"]) else [COMPANY[one] + ", 1 bond" for one in bonds]
        return [(f"All {len(app['bonds'])}", 100, ""), ("Add bond", 200, ""), *((one, 300 + 10 * i, "") for i, one in enumerate(shown)), *tabs]
    found = [("Found", 400, "")] if app["found"] else []
    boxes = [(app["isin"], 300, "box0"), (app["yield"], 500, "box1")]
    return [*boxes, ("Fetch", 350, ""), *found, ("Save to Watchlist", 600, ""), *tabs]


def page():
    for words, at, kind in parts():
        sort = "android.widget.EditText" if kind else "android.view.View"
        on = str(kind != "" and s["apps"][s["front"]]["focus"] == kind).lower()
        lock = str(kind == "password").lower()
        name = "com.android.systemui" if kind == "password" else s["front"]
        yield f'<node package="{name}" class="{sort}" text="{words if kind else ""}" content-desc="{"" if kind else words}" password="{lock}" focused="{on}" bounds="[0,{at}][100,{at}]"/>'


def tap(at):
    app = s["apps"][s["front"]]
    words, _, kind = next(one for one in parts() if one[1] == at)
    if kind.startswith("box"):
        app["focus"] = kind
    elif words == "Add bond":
        app |= {"page": "form", "isin": "", "yield": "", "found": False, "focus": None}
    elif words == "Fetch":
        alone = not s["apps"][other(s["front"])]["pid"] and s["apps"][other(s["front"])]["bonds"]
        app["found"] = not (FAULT == "lone app is dead" and alone)
    elif words == "Save to Watchlist" and not app["yield"]:
        app["focus"] = "box1"
    elif words == "Save to Watchlist":
        app["page"] = "list"
        app["bonds"] += [] if FAULT == "not saved" else [app["isin"]]
    elif words.startswith("Watchlist"):
        app["page"] = "list"


def shell(line):
    if "uiautomator" in line:
        print('<hierarchy rotation="0">' + "".join(page()) + "</hierarchy>")
    elif line.startswith("getprop"):
        print("1")
    elif line.startswith("logcat") and "-d" in line:
        print("\n".join(one for one in s["log"] if re.search("am_|lowmem", one)))
    elif line.startswith("am start"):
        front(line.split(" -n ")[1].split("/")[0])
    elif line.startswith("am force-stop"):
        s["apps"][line.split()[-1]] |= {"pid": 0, "port": 0}
    elif line.startswith("pm clear"):
        s["apps"][line.split()[-1]]["bonds"] = []
    elif line.startswith("pm list"):
        print(*(f"package:{name} uid:{user}" for name, user in USER.items()), sep="\n")
    elif line.startswith("pidof"):
        print("" if FAULT == "no process" else s["apps"][line.split()[-1]]["pid"] or "")
    elif line.startswith("cat /proc/net/tcp"):
        for i, (name, app) in enumerate(s["apps"].items()):
            if app["port"]:
                print(f"  {i}: 0100007F:{app['port']:04X} 00000000:0000 0A 00000000:00000000 00:00000000 00000000 {USER[name]} 0 1")
    elif line.startswith("input tap"):
        tap(int(line.split()[-1]))
    elif line.startswith("input text") and s["locked"]:
        s["locked"] = False
    elif line.startswith("input text"):
        app = s["apps"][s["front"]]
        app["isin" if app["focus"] == "box0" else "yield"] = line.split()[-1]
    elif line == "input keyevent BACK":
        s["apps"][s["front"]]["page"] = "list"


def main(words):
    moves()
    if words[0] == "shell":
        shell(" ".join(words[1:]))
    elif words[0] in ("install", "uninstall"):
        s.setdefault("installed", []).append(" ".join([words[0], words[-1].split("/")[-1].removesuffix(".apk")]))
    elif words[:2] == ["forward", "tcp:0"]:
        print(words[2].removeprefix("tcp:"))
    FILE.write_text(json.dumps(s))


if __name__ == "__main__":
    main(sys.argv[3:])  # after: -s <device>
