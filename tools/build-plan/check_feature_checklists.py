import glob, json, os, re, sys

ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else os.path.join(os.path.dirname(__file__), "..", ".."))
STATUSES = {"pass", "partial", "pending", "n/a"}
CLOSES = re.compile(r"^adapted: |\b(step \d+|(Engine|Front end|Full testing|Complete)( and (Engine|Front end|Full testing|Complete))? steps?|Stop [12]|FEAT-\d{3}|issue #?\d+)\b|(?<!\w)#\d+\b")
NAMES = {
    "build-order": "tools/checklists/implementation/06_build-order.json",
    "contract-build": "tools/checklists/implementation/07_contract-build.json",
    "db-build": "tools/checklists/implementation/08_db-build.json",
    "be-build": "tools/checklists/implementation/09_be-build.json",
    "fe-build": "tools/checklists/implementation/10_fe-build.json",
    "contract-verification": "tools/checklists/implementation/12_contract-verification.json",
    "build-gate": "tools/checklists/implementation/13_build-gate.json",
}


def points(path):
    out = []

    def walk(x, sub=None):
        if isinstance(x, dict):
            if "condition" in x and "id" in x:
                out.append((sub, x["id"], x.get("title")))
                return
            if "order" in x and "label" in x and sub is None:
                sub = x["label"]
            for v in x.values():
                walk(v, sub)
        elif isinstance(x, list):
            for v in x:
                walk(v, sub)

    walk(json.load(open(os.path.join(ROOT, path), encoding="utf-8")))
    return out


def keys(o, out):
    if isinstance(o, dict):
        out.update(str(k) for k in o)
        out.update(str(v) for k, v in o.items() if k == "id")
        for v in o.values():
            keys(v, out)
    elif isinstance(o, list):
        for v in o:
            keys(v, out)
    return out


def evidence_ok(ref):
    path, _, frag = ref.partition("#")
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return "does not exist"
    if frag:
        if os.path.isdir(full):
            return "is a folder, it has no sections"
        if path.endswith(".json"):
            if frag not in keys(json.load(open(full, encoding="utf-8")), set()):
                return f"has no '{frag}'"
        elif frag not in open(full, encoding="utf-8").read():
            return f"has no '{frag}'"
    return ""


def check(rel, problems):
    d = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    name = os.path.splitext(os.path.basename(rel))[0]
    feature = os.path.basename(os.path.dirname(rel))
    if name not in NAMES or d.get("checklist") != NAMES[name]:
        problems.append(f"{rel}: the file name and its checklist do not match {sorted(NAMES)}")
        return
    if d.get("feature") != feature or d.get("id") != f"{feature}-{name}":
        problems.append(f"{rel}: feature or id differs from the folder name")
    if not d.get("subtabs"):
        problems.append(f"{rel}: no subtabs named")
        return
    want = [p for p in points(d["checklist"]) if p[0] in d["subtabs"]]
    have = [(r["subtab"], r["id"], r["title"]) for r in d["items"]]
    if have != want:
        problems.append(f"{rel}: rows are not the points of {d['checklist']} {d['subtabs']} in order ({len(have)} rows, {len(want)} points)")
    counts = {}
    for r in d["items"]:
        where = f"{rel} {r['subtab']} {r['id']}"
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        if r["status"] not in STATUSES:
            problems.append(f"{where}: unknown status {r['status']}")
        if not str(r.get("note") or "").strip():
            problems.append(f"{where}: {r['status']} without a reason")
        elif r["status"] in ("pending", "partial") and not CLOSES.search(r["note"]):
            problems.append(f"{where}: {r['status']} does not name the step, feature or issue that closes it")
        if not r["evidence"]:
            problems.append(f"{where}: no evidence")
        for e in r["evidence"]:
            why = evidence_ok(e)
            if why:
                problems.append(f"{where}: evidence {e} {why}")
    if counts != d.get("counts"):
        problems.append(f"{rel}: counts are {counts}, file says {d.get('counts')}")


def main():
    problems = []
    files = sorted(glob.glob(os.path.join(ROOT, "docs/build/features/FEAT-[0-9][0-9][0-9]/*.json")))
    for f in files:
        check(os.path.relpath(f, ROOT), problems)
    for p in problems:
        print(p)
    print(f"feature checklists: {len(files)} records, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
