"""Checks the JSON build records in docs/build/ and docs/stack/, so that nothing is missed.

Fails (exit 1) when: an id is missing or used twice; a milestone, risk, condition or training row has no owner,
date or status; a risk score is not likelihood x impact; an evidence reference points to a file or section that
does not exist; a checklist point has no row, or a partial / pending / n/a row has no reason; the counts are wrong;
the gate and the checklist status disagree; a feature is missing from the feature order, or its MVP list differs
from the plan; a new Markdown record appears where JSON is the rule."""
import csv, glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MARKDOWN_ALLOWED = {"README.md", "feature-order.md"}   # feature-order.md: pointer, cited by a locked database document
P = []


def load(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def ids(o, out):
    if isinstance(o, dict):
        if "id" in o:
            out.append(o["id"])
        for v in o.values():
            ids(v, out)
    elif isinstance(o, list):
        for v in o:
            ids(v, out)
    return out


def ref_ok(ref, where):
    path, _, frag = ref.partition("#")
    if not os.path.exists(os.path.join(ROOT, path)):
        P.append(f"{where}: {path} does not exist"); return
    if frag:
        d = load(path)
        if frag not in d and frag not in ids(d, []):
            P.append(f"{where}: {path} has no '{frag}'")


def checklist_points(path):
    out = []

    def walk(x, sub=None):
        if isinstance(x, dict):
            if "condition" in x and "id" in x:
                out.append((sub, x["id"])); return
            if "order" in x and "label" in x and sub is None:
                sub = x["label"]
            for v in x.values():
                walk(v, sub)
        elif isinstance(x, list):
            for v in x:
                walk(v, sub)
    walk(load(path)); return out


plan, order = load("docs/build/build-plan.json"), load("docs/build/feature-order.json")
allids = ids(plan, [])
for i in {i for i in allids if allids.count(i) > 1}:
    P.append(f"build-plan: id {i} used twice")
if None in allids or "" in allids:
    P.append("build-plan: an item has an empty id")
for name, need in (("milestones", ("owner", "status")), ("risks", ("owner", "treatment", "due", "status")),
                   ("conditions", ("owner", "due", "closes_at", "status")), ("training", ("role", "topics", "when", "status")),
                   ("raci", ("responsible", "accountable", "consulted", "informed")), ("signatures", ("who", "what", "status"))):
    if not plan.get(name):
        P.append(f"build-plan: list {name} is empty")
    for r in plan.get(name, []):
        for k in need:
            if not r.get(k):
                P.append(f"build-plan {name} {r.get('id') or r.get('tab')}: no {k}")
for m in plan["milestones"]:
    if not m["due"] and not m["date_kind"].startswith("forecast"):
        P.append(f"milestone {m['id']}: no date and not a forecast")
for r in plan["risks"]:
    if r["score"] != r["likelihood"] * r["impact"]:
        P.append(f"{r['id']}: score {r['score']} is not {r['likelihood']} x {r['impact']}")
tabs = {os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "tools/checklists/implementation/[0-9]*.json"))}
for f in tabs ^ {r["checklist"] for r in plan["raci"]}:
    P.append(f"raci: tab {f} missing or unknown")

for sf in sorted(glob.glob(os.path.join(ROOT, "docs/build/step*-checklist-status.json"))):
    rel = os.path.relpath(sf, ROOT); d = load(rel); n = re.search(r"step(\d+)-", rel).group(1); rows = d["items"]
    if [(r["subtab"], r["id"]) for r in rows] != checklist_points(d["checklist"]):
        P.append(f"{rel}: rows are not the points of {d['checklist']}")
    c = {}
    for r in rows:
        w = f"{rel} {r['subtab']} {r['id']}"; c[r["status"]] = c.get(r["status"], 0) + 1
        if r["status"] not in ("pass", "partial", "pending", "n/a"):
            P.append(f"{w}: unknown status {r['status']}")
        if r["status"] != "pass" and not r.get("note"):
            P.append(f"{w}: {r['status']} without a reason")
        if not r["evidence"]:
            P.append(f"{w}: no evidence")
        for e in r["evidence"]:
            ref_ok(e, w)
    gate = load(f"docs/build/step{n}-gate.json")
    if d["counts"] != c or gate["counts"] != c:
        P.append(f"{rel}: counts are {c}, file says {d['counts']}, gate says {gate['counts']}")
    state = {}
    for g in gate["checkpoints"]:
        state[g["title"]] = g["status"]
        for e in g["evidence"]:
            ref_ok(e, f"step{n}-gate {g['id']}")
    for r in rows:
        if r["title"] in state and (r["status"] == "pass") != state[r["title"]].startswith("pass"):
            P.append(f"{rel} {r['subtab']} {r['id']}: {r['status']}, but the gate says {state[r['title']]} for {r['title']}")

inv = [x["Feature ID"] for x in csv.DictReader(open(os.path.join(ROOT, "docs/planning/feature-inventory.csv"), encoding="utf-8"))]
got = [f["feature"] for f in order["features"]]
if sorted(got) != sorted(inv):
    P.append(f"feature-order: differs from the inventory: {sorted(set(got) ^ set(inv))}")
if [f["seq"] for f in order["features"]] != list(range(1, len(got) + 1)):
    P.append("feature-order: seq is not 1..n")
for f in order["features"]:
    if f["status"] not in order["status_values"]:
        P.append(f"feature-order {f['feature']}: unknown status {f['status']}")
mvp = sum(f["group"].startswith("MVP") for f in order["features"])
if order["counts"] != {"mvp": mvp, "all": len(got)} or f"hold {mvp} features; the rest of version 1 is {len(got) - mvp}" not in json.dumps(plan, ensure_ascii=False):
    P.append(f"feature-order: MVP {mvp} / all {len(got)} differ from the counts or the plan")

for folder in ("docs/build", "docs/stack"):
    for f in glob.glob(os.path.join(ROOT, folder, "**", "*.md"), recursive=True):
        if os.path.basename(f) not in MARKDOWN_ALLOWED:
            P.append(f"{os.path.relpath(f, ROOT)}: records are JSON, not Markdown")

for p in P:
    print("ERROR", p)
print(f"build records: {len(P)} problem(s)")
sys.exit(1 if P else 0)
