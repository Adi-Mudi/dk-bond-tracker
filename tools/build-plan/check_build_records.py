"""Checks the JSON build records in docs/build/ and docs/stack/, so that nothing is missed.

Fails (exit 1) when: an id is missing or used twice; a milestone, risk, condition or training row has no owner,
date or status; a risk score is not likelihood x impact; an evidence reference points to a file or section that
does not exist; a checklist point has no row, or a partial / pending / n/a row has no reason; the counts are wrong;
the gate and the checklist status disagree; a feature is missing from the feature order, or its MVP list differs
from the plan, or a dependency differs from the inventory; the gate decides while something is open; a signature has
no date; a new Markdown record appears where JSON is the rule. --root checks another copy (used by the tests)."""
import csv, datetime, glob, json, os, re, subprocess, sys

ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else os.path.join(os.path.dirname(__file__), "..", ".."))
MARKDOWN_ALLOWED = {"docs/build/README.md", "docs/stack/README.md", "docs/build/feature-order.md"}   # the last: a pointer, cited by a locked database document
LISTS = {"milestones", "risks", "conditions", "raci", "training", "signatures"}   # plan lists that evidence may point to
P = []
# files git knows; a file that is only on this computer is no evidence. None when the folder is a plain copy (tests)
TRACKED = set(subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, text=True).stdout.split("\0")) if os.path.exists(os.path.join(ROOT, ".git")) else None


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
    path, mark, frag = ref.partition("#")
    full = os.path.join(ROOT, path)
    if not path or os.path.isabs(path) or ".." in path.split("/") or not os.path.isfile(full):
        P.append(f"{where}: '{path}' does not exist as a file of this repository"); return
    if TRACKED is not None and os.path.normpath(path) not in TRACKED:
        P.append(f"{where}: '{path}' is only on this computer, git does not have it"); return
    if mark:
        if not path.endswith(".json"):
            P.append(f"{where}: {ref} has no section ids, only JSON records do"); return
        try:
            d = load(path)
        except ValueError:
            P.append(f"{where}: {path} is not valid JSON"); return
        if not frag or (frag not in ids(d, []) and not (frag in LISTS and isinstance(d.get(frag), list))):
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


def flow_steps(o):
    if isinstance(o, dict):
        if "step" in o and "checkpoints" in o:
            return [o]
        o = list(o.values())
    return [s for v in o for s in flow_steps(v)] if isinstance(o, list) else []


def is_date(s):
    try:
        return isinstance(s, str) and datetime.date.fromisoformat(s).isoformat() == s
    except ValueError:
        return False


def finish():
    for p in P:
        print("ERROR", p)
    print(f"build records: {len(P)} problem(s)")
    sys.exit(1 if P else 0)


for f in sorted(f for d in ("docs/build", "docs/stack") for f in glob.glob(os.path.join(ROOT, d, "**", "*.json"), recursive=True)):
    rel = os.path.relpath(f, ROOT)
    try:
        d = load(rel)
    except ValueError as e:
        P.append(f"{rel}: not valid JSON ({e})"); continue
    if not open(f, encoding="utf-8").read().endswith("}\n"):
        P.append(f"{rel}: no newline at the end")
    found = ids(d, [])
    if any(not isinstance(i, str) or not i.strip() for i in found):
        P.append(f"{rel}: an item has an empty id")
    if "checklist" in d and "items" in d:              # status rows: the id is unique inside its subtab
        found = [(r["subtab"], r["id"]) for r in d["items"]]
    for i in sorted({str(i) for i in found if found.count(i) > 1}):
        P.append(f"{rel}: id {i} used twice")
if P:
    finish()

plan, order = load("docs/build/build-plan.json"), load("docs/build/feature-order.json")
for name, need in (("milestones", ("owner", "status")), ("risks", ("owner", "treatment", "due", "status")),
                   ("conditions", ("owner", "due", "closes_at", "status")), ("training", ("role", "topics", "when", "status")),
                   ("raci", ("responsible", "accountable", "consulted", "informed")), ("signatures", ("who", "what", "status"))):
    if not plan.get(name):
        P.append(f"build-plan: list {name} is empty")
    for r in plan.get(name, []):
        for k in need:
            v = r.get(k)
            if not v or (isinstance(v, str) and re.fullmatch(r"\s*(tbd|todo|\?+|-|—|n/?a)?\s*", v, re.I)):
                P.append(f"build-plan {name} {r.get('id') or r.get('tab')}: no {k}")
            elif k == "due" and not is_date(v):
                P.append(f"build-plan {name} {r['id']}: due '{v}' is not a date (YYYY-MM-DD)")
for name, allowed in (("milestones", {"not started", "pending", "in progress", "done", "missed"}), ("risks", {"open", "closed"}),
                      ("conditions", {"open", "closed"}), ("training", {"open", "done"})):
    for r in plan[name]:
        if r["status"] not in allowed:
            P.append(f"build-plan {name} {r['id']}: unknown status {r['status']}")
for m in plan["milestones"]:
    if is_date(m["due"]) and m["date_kind"] != "fixed":
        P.append(f"milestone {m['id']}: a date is fixed or a forecast, not both")
    if not is_date(m["due"]) and not (m["due"] is None and m["date_kind"].startswith("forecast")):
        P.append(f"milestone {m['id']}: no date (YYYY-MM-DD) and not a forecast")
for s in plan["signatures"]:
    if not re.match(r"(pending|signed)\b", s["status"]):
        P.append(f"signature {s['id']}: status must start with pending or signed")
    if s["status"].startswith("signed") != is_date(s["date"]):
        P.append(f"signature {s['id']}: signed needs a date, pending has none")
for r in plan["risks"]:
    if any(type(r[k]) is not int or not 1 <= r[k] <= 5 for k in ("likelihood", "impact")):
        P.append(f"{r['id']}: likelihood and impact must be whole numbers from 1 to 5"); continue
    if r["score"] != r["likelihood"] * r["impact"]:
        P.append(f"{r['id']}: score {r['score']} is not {r['likelihood']} x {r['impact']}")
tabs = {os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "tools/workshop-kit/checklists/06_implementation/[0-9]*.json"))}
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
        if r["status"] != "pass" and not str(r.get("note") or "").strip():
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
    step = next(s for s in flow_steps(load("tools/workshop-kit/sequence/implementation-flow-checklist.json")) if s["step"] == int(n))
    if [(g["id"], g["title"]) for g in gate["checkpoints"]] != [(g["id"], g["title"]) for g in step["checkpoints"]]:
        P.append(f"step{n}-gate: checkpoints are not those of tools/workshop-kit/sequence/implementation-flow-checklist.json step {n}")
    signed = any(s["status"].startswith("signed") for s in plan["signatures"])
    waiting = any("pending" in v.lower() for v in gate["auditors"].values())
    if n == "1" and waiting and signed:
        P.append("step1-gate: a signature is there while a reviewer is pending")
    for g in gate["checkpoints"]:
        if g["status"] != "pass" and not str(g.get("note") or "").strip():
            P.append(f"step{n}-gate {g['id']}: {g['status']} without a reason")
        if g["status"] == "pass" and re.search(r"APPROVED|SIGNED", g["title"]) and (waiting or not signed):
            P.append(f"step{n}-gate {g['id']}: pass before the reviewers and the signature")
    if not gate["conditions"]:
        P.append(f"step{n}-gate: no conditions list")
    for e in gate["conditions"]:
        ref_ok(e, f"step{n}-gate conditions")
    for t, s in state.items():
        if s not in ("pass", "partial", "pending", "n/a"):
            P.append(f"step{n}-gate: unknown status {s} for {t}")
    if not re.match(r"(pending|go|conditional go|hold|recycle)\b", gate["decision"]):
        P.append(f"step{n}-gate: decision must be pending, go, conditional go, hold or recycle")
    if re.match(r"(go|conditional go)\b", gate["decision"]) and any(s in ("pending", "partial") for s in state.values()):
        P.append(f"step{n}-gate: decision is '{gate['decision']}' while a checkpoint is open")
    if not gate["decision"].startswith("pending") and any("pending" in v.lower() for v in gate["auditors"].values()):
        P.append(f"step{n}-gate: decided while a reviewer is pending")
    for r in rows:
        if r["status"] == "pass" and gate["decision"].startswith("pending") and r["title"] in ("DECISION RECORDED", "DECISION SHARED", "SIGN-OFF RECORDED"):
            P.append(f"{rel} {r['subtab']} {r['id']}: pass while the gate decision is pending")
        if r["title"] == "DOR AND DOD PUBLISHED" and "DEFINITION OF READY AND DONE PUBLISHED" in state:
            state[r["title"]] = state["DEFINITION OF READY AND DONE PUBLISHED"]
        if r["title"] in state and r["status"] != state[r["title"]]:
            P.append(f"{rel} {r['subtab']} {r['id']}: {r['status']}, but the gate says {state[r['title']]} for {r['title']}")

rows = list(csv.DictReader(open(os.path.join(ROOT, "docs/planning/feature-inventory.csv"), encoding="utf-8")))
inv, src = [x["Feature ID"] for x in rows], {x["Feature ID"]: x for x in rows}
got = [f["feature"] for f in order["features"]]
if sorted(got) != sorted(inv):
    P.append(f"feature-order: differs from the inventory: {sorted(set(got) ^ set(inv))}")
if [f["seq"] for f in order["features"]] != list(range(1, len(got) + 1)):
    P.append("feature-order: seq is not 1..n")
for f in order["features"]:
    if f["status"] not in order["status_values"]:
        P.append(f"feature-order {f['feature']}: unknown status {f['status']}")
    x = src.get(f["feature"])
    if x and (x["Status"] == "Deferred") != (f["status"] == "deferred"):
        P.append(f"feature-order {f['feature']}: deferred here and in the inventory do not agree")
    if x and (x["Status"] == "Retired") != (f["status"] == "retired"):
        P.append(f"feature-order {f['feature']}: retired here and in the inventory do not agree")
    for k, col in (("depends_on", "Depends On"), ("name", "Feature Name"), ("page", "Page"), ("release_slice", "Release slice")):
        if x and f[k] != x[col]:
            P.append(f"feature-order {f['feature']}: {k} differs from the inventory")
groups = [f["group"] for i, f in enumerate(order["features"]) if not i or f["group"] != order["features"][i - 1]["group"]]
parts = [p["id"] for p in order["mvp_parts"]]
for f in order["features"]:
    if not f["group"].startswith("MVP") and f["group"] != f["page"]:
        P.append(f"feature-order {f['feature']}: group {f['group']} is not its page")
if not parts or groups[:len(parts)] != parts or len(groups) != len(set(groups)):
    P.append("feature-order: the MVP parts are not first, in order and unbroken, or a page is split")
deps = {i: [d for d in re.findall(r"FEAT-\d+", x["Depends On"]) if d != i] for i, x in src.items()}
done, left = set(), set(inv)
while True:
    ready = {i for i in left if all(d in done or d not in src for d in deps[i])}
    if not ready:
        break
    done |= ready; left -= ready
if left:
    P.append(f"feature inventory: dependency circle in {sorted(left)}")
mvp = sum(f["group"].startswith("MVP") for f in order["features"])
if order["counts"] != {"mvp": mvp, "all": len(got)} or f"hold {mvp} features; the rest of version 1 is {len(got) - mvp}" not in json.dumps(plan, ensure_ascii=False):
    P.append(f"feature-order: MVP {mvp} / all {len(got)} differ from the counts or the plan")

for folder in ("docs/build", "docs/stack"):
    for f in glob.glob(os.path.join(ROOT, folder, "**", "*.md"), recursive=True):
        if os.path.relpath(f, ROOT) not in MARKDOWN_ALLOWED:
            P.append(f"{os.path.relpath(f, ROOT)}: records are JSON, not Markdown")

finish()
