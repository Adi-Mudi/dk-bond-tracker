#!/usr/bin/env python3
"""Check that the documented checkpoint totals match the checklist and the records (checklist S11 2.5).

Per subtab: the count in tools/checklists/05_design/06_back-end.json, the count stages.json documents,
and the number of checkpoint ids answered by id in design/backend records. Ids answered without
their own key (pass 1 records written by topic; the lock-discipline ids x.3 / x.4 that
tools/check_locks.py verifies) are listed with where they are answered.

Usage: python3 -B tools/be-design/check_counts.py
"""
import glob
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASE = ROOT / "design/backend"
# Where ids without their own key are answered.
BY_TOPIC = {
    3: "layers/layers.json (pass 1 written by topic) + layers/pass1-walkthrough.json",
}
LOCK_IDS = "lock discipline — locks/ + tools/check_locks.py (pass 2 after lock; changes only by CR)"
GATE_FILE = {3: "layers", 4: "api", 5: "data-access", 6: "async-jobs", 7: "auth-security",
             8: "integrations", 9: "errors-logs", 10: "runtime-config"}


def checklist_ids(subtab):
    out = subprocess.run([sys.executable, "-B", str(ROOT / "docs/reviews/be-design/show_batch.py"), str(subtab)],
                         capture_output=True, text=True, check=True).stdout
    return re.findall(r"^(S\d+-L\d+-\d+\.\d+)", out, re.M)


def main():
    stages = json.loads((BASE / "stages.json").read_text())["stages"]
    documented = {}
    for st in stages:
        m = re.search(r"subtab (\d+) \((\d+)", st["checklist"])
        if m:
            documented[int(m.group(1))] = int(m.group(2))
    text = "".join(open(f).read() for f in glob.glob(str(BASE / "**/*.json"), recursive=True))
    keyed = set(re.findall(r'"(S\d+-L\d+-\d+\.\d+)"', text))
    bad = 0
    for subtab in range(1, 12):
        ids = checklist_ids(subtab)
        missing = [i for i in ids if i not in keyed]
        lock_ids = [i for i in missing if re.search(r"-L1-\d+\.[34]$", i) and subtab in GATE_FILE]
        rest = [i for i in missing if i not in lock_ids]
        gate = ""
        if subtab in GATE_FILE:
            g = json.loads((BASE / GATE_FILE[subtab] / "pass2-review.json").read_text()).get("gate", {})
            n = re.search(r"(\d+) checkpoints", g.get("met", ""))
            gate = f"gate says {n.group(1) if n else '?'}"
            if not n or int(n.group(1)) != len(ids):
                bad += 1
                gate += " MISMATCH"
        ok = documented.get(subtab) == len(ids)
        bad += 0 if ok else 1
        note = []
        if lock_ids:
            note.append(f"{len(lock_ids)} by {LOCK_IDS}")
        if rest:
            note.append(f"{len(rest)} {BY_TOPIC.get(subtab, 'not yet written')}")
        print(f"subtab {subtab:>2}: checklist {len(ids):>3} · stages.json {documented.get(subtab)} "
              f"{'ok' if ok else 'MISMATCH'} · keyed {len(ids) - len(missing):>3} {gate} {'· ' + '; '.join(note) if note else ''}")
    print("counts: " + ("match" if not bad else f"{bad} mismatch(es)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
