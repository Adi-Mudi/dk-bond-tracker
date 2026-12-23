import glob, json, os, subprocess, sys

ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else os.path.join(os.path.dirname(__file__), "..", ".."))
STATUSES = {"pass", "partial", "pending", "n/a"}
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


def check(rel, problems):
    d = json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    name = os.path.splitext(os.path.basename(rel))[0]
    feature = os.path.basename(os.path.dirname(rel))
    if name not in NAMES or d.get("checklist") != NAMES[name]:
        problems.append(f"{rel}: the file name and its checklist do not match {sorted(NAMES)}")
        return
    if d.get("feature") != feature or d.get("id") != f"{feature}-{name}":
        problems.append(f"{rel}: feature or id differs from the folder name")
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
        if r["status"] != "pass" and not str(r.get("note") or "").strip():
            problems.append(f"{where}: {r['status']} without a reason")
        if not r["evidence"]:
            problems.append(f"{where}: no evidence")
        for e in r["evidence"]:
            if not os.path.exists(os.path.join(ROOT, e.split("#")[0])):
                problems.append(f"{where}: evidence {e} does not exist")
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
