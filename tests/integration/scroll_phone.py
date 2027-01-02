#!/usr/bin/env python3
"""An invented phone for tools/scroll-look/scroll-look.sh (test_scroll_look.py): it knows the few commands of that script and
keeps its state in $INVENTED. Its saved files lie in files/, and only the reader file shows them.

FAULT: install | lock | real | cable | cable-back | secrets | bonds | crash | idle | clock | copy | warm | slow; $FAULT_AT: at which start
of a measuring file."""

import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

HOME = Path(os.environ["INVENTED"])
FAULT, AT = os.environ.get("FAULT", ""), int(os.environ.get("FAULT_AT", "4"))
STATE = HOME / "state.json"
TEST, REAL = "com.dkbondtracker.app.test", "com.dkbondtracker.app"
state = json.loads(STATE.read_text()) if STATE.exists() else {"starts": 0, "part": "", "on": False, "gone": 0, "warmed": 0}
words = sys.argv[3:]
line = " ".join(words)
with (HOME / "asked.txt").open("a") as f:
    f.write(line.split("\n")[0][:200] + "\n")


def keep():
    new = STATE.with_suffix(f".{os.getpid()}")
    new.write_text(json.dumps(state))
    new.replace(STATE)


def out(text="", code=0):
    if text:
        print(text)
    sys.exit(code)


def struck(name):
    return name == FAULT and state["starts"] >= AT


def kind():
    """Which of the four files is installed: the name of the folder it came from."""
    return state.get("app", "app-5212")


if struck("cable") or (struck("cable-back") and state["gone"] < 8):
    if words[0] == "wait-for-device" and FAULT == "cable-back":
        state["gone"] = 99
        keep()
        out()
    state["gone"] += 1
    keep()
    if words[0] == "wait-for-device":
        time.sleep(30)
    print("adb: device 'invented' not found", file=sys.stderr)
    sys.exit(1)

ms = time.time_ns() // 10**6
if words[0] == "get-state":
    out("device")
if words[0] in ("wait-for-device",):
    out()
if words[0] == "install":
    kind_now = Path(words[-1]).stem
    if FAULT == "install" and kind_now == "B":
        print("adb: failed to install: INSTALL_FAILED_UPDATE_INCOMPATIBLE", file=sys.stderr)
        sys.exit(1)
    (HOME / "installed.apk").write_bytes(Path(words[-1]).read_bytes())
    state["app"] = kind_now
    keep()
    out("Success")
if words[0] == "push":
    (HOME / "pushed.db").write_bytes(Path(words[1]).read_bytes())
    out()
if words[0] == "exec-out":
    assert kind() == "reader", "only the reader lets us read"
    found = (HOME / words[-1]).read_bytes()
    sys.stdout.buffer.write(found[:-1] if FAULT == "copy" else found)
    sys.exit()
if words[0] == "logcat":
    if "-c" in words:
        out()
    sys.stdout.write((HOME / "log.txt").read_text())
    sys.stdout.flush()
    time.sleep(20)  # a stream stays open until somebody ends it
    sys.exit()
assert words[0] == "shell", line
if "time_in_state" in line and "echo =" in line:
    slow = struck("slow")  # the phone holds its fast cores at 1113 MHz, as the real one did
    out("1113600 10\n2400000 50\n=\n" + ("1113600 110\n2400000 50" if slow else "1113600 15\n2400000 145"))
if "set -- " in line:  # the looker; what it sees belongs to the scrolls that the app is going to tell
    seconds = int(re.search(r"set -- (\d+)", line)[1])
    time.sleep(0.3)
    print("gpu speed " + ("not readable" if FAULT == "noread" else "/sys/class/kgsl/kgsl-3d0/gpuclk") + " most x busy x")
    plan = json.loads((HOME / "plan.json").read_text())
    print(f"E 1000.00 {plan['begin']}")
    for n in range(int(plan["length"] * 5)):
        at = plan["begin"] + n * 200
        bad = any(b <= at <= e and is_bad for b, e, is_bad in plan["scrolls"])
        cores = " ".join(f"c{c}={1800000 + random.randrange(9) * 1000},2400000" for c in range(8))
        gpu = "-,-,-" if FAULT == "noread" else f"{(250 if bad else 500) + random.randrange(20)}000000,800000000,{random.randrange(30, 60)}"
        names = [("7001.main", 5), ("7002.1.raster", 9 if bad else 8), ("7003.py-main", 1), ("7004.DartWorker", 1)]
        threads = "".join(f"{name}:{random.randrange(8)}:{n * ticks}," for name, ticks in names)
        print(f"S {1000 + n / 5:.2f} {cores} gpu={gpu} heat=0=34000,1=-,2={36000 + random.randrange(900)}, threads={threads}")
    print(f"E {1000 + plan['length']:.2f} {plan['begin'] + int(plan['length'] * 1000) + (5000 if FAULT == 'clock' else 0)}\nlooks 9")
    sys.exit()
if "sha256sum $(pm path" in line:
    out(hashlib.sha256((HOME / "installed.apk").read_bytes()).hexdigest() + "  base.apk")
if "shared_prefs/*" in line:
    assert kind() == "reader", "only the reader lets us read"
    for name in ("bonds.db", "bonds.db-wal", "bonds.db-shm", "bonds.before-v8.db"):
        file = HOME / "files" / name
        print(f"{hashlib.sha256(file.read_bytes()).hexdigest()}  files/{name}" if file.is_file() else f"absent files/{name}")
    out("beef" + ("0" if FAULT == "secrets" and state["starts"] else "1") + "  shared_prefs/a.xml")
if "rm -rf files/journeys" in line:
    assert kind() == "reader"
    if FAULT == "bonds":
        with (HOME / "files/bonds.db-wal").open("ab") as f:
            f.write(b"one change")
    out()
if "dumpsys battery" in line:
    heat = 300
    if struck("warm") and state["warmed"] < 1:  # once, in the middle of a visit
        state["warmed"] += 1
        keep()
        heat = 391
    out(f"  USB powered: true\n  temperature: {heat}")
if "dumpsys power" in line:
    out("mWakefulness=Awake")
if "dumpsys window" in line:
    out("isKeyguardShowing=" + ("true" if struck("lock") else "false"))
if "dumpsys package" in line:
    out("    versionCode=11 minSdk=28\n    lastUpdateTime=2026-12-30 10:00:00")
if "settings get global" in line:
    out("0" if "low_power" in line else "3")
if "pidof" in line:
    if line.endswith(REAL):
        out("4242", 0) if struck("real") else out(code=1)
    out("7001", 0) if state["on"] else out(code=1)
if "force-stop" in line:
    state["on"] = False
    keep()
    out()
if "/part" in line and "echo " in line:
    state["part"] = re.search(r"echo (.*) >", line)[1]
    part, *rest = state["part"].split()
    length, plan = 2, []
    if part == "scroll":
        state["openings"] = state.get("openings", 0) + 1
        length = 75
        plan = [(ms + 9000 + n * 21000, ms + 23000 + n * 21000, (state["openings"] * 3 + n) % 4 == 0) for n in range(3)]
    (HOME / "plan.json").write_text(json.dumps({"begin": ms, "length": length, "scrolls": plan}))
    keep()
    out()
if "am start" in line:
    state["starts"] += 1
    state["on"] = not struck("crash")
    keep()
    part, size, *times = state["part"].split()
    tell = ["SPEED mode release"]
    assert kind() in ("A", "B"), "only a measuring file is started"
    faster = kind() == "A"
    if part == "start":
        wait = random.randrange(1, 40) if faster else random.randrange(150, 199)
        wanted = ms + 400
        run = wanted + (1 if faster else 60)
        ready = run + 722 + wait
        answered = ready + 10 + int(size) * 3
        marks = {"dart": ms + 300, "wanted": wanted, "run": run, "asked": run + 700 + wait, "answered": ready - 2, "ready": ready, "listAsked": ready + 2, "listAnswered": answered, "asks": 1}
        engine = {"python": run + 200, "ssl": run + 210, "main": run + 400, "build": run + 401, "built": run + 690, "server": run + 691, "open": run + 700}
        tell += [f"SPEED menuAt {wanted + 300}", f"SPEED cardAt {answered + random.randrange(20, 40)}"]
        tell += [f"SPEED marks {json.dumps(marks)}", f"SPEED engineMarks {json.dumps(engine)}"]
    if part == "scroll":
        for n, (begin, end, bad) in enumerate(json.loads((HOME / "plan.json").read_text())["scrolls"], 1):
            late = random.randrange(70, 86) if bad else random.randrange(8, 13)
            say = {"start": begin, "turn": begin + 7000, "end": end, "rate": 120, "frames": 140, "late": late, "lateBuild": 2, "lateRaster": late - 1}
            tell.append(f"SPEED scroll {n} {json.dumps(say)}")
            for name, middle in (("build", 4), ("raster", 20.5 if bad else 7), ("vsync", 1), ("step", 20.5 if bad else 8.3), ("queue", 1)):
                spread = {"middle": round(middle + random.randrange(9) / 10, 2), "p90": middle * 2, "p99": middle * 3, "worst": middle * 4}
                tell.append(f"SPEED {name} {n} {json.dumps(spread)}")
            tell.append(f"SPEED cache {n} " + json.dumps({"layers": 0, "layerBytes": 0, "pictures": 0, "pictureBytes": 0}))
            tell += [f"SPEED each {n} " + " ".join(["40/70"] * 70)] * 2
    if part == "put":
        tell.append("SPEED put 3026944")
    if struck("idle"):
        tell = []  # the app could not read its words: no test was declared, and the library says passed
    tell.append("00:09 +1: All tests passed!")
    (HOME / "log.txt").write_text("\n".join(tell) + "\n")
    print(f"TAPPED {ms}")
    out()
if re.search(r"date \+%s%3N'?$", line):
    out(str(ms))
if "mkdir -p" in line or line.startswith(("shell chmod 644 /data/local/tmp/bond-measure/", "shell rm -rf /data/local/tmp/bond-measure")):
    out()
sys.exit(f"the invented phone does not know: {line[:200]}")
