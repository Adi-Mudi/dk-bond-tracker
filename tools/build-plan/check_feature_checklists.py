import csv, glob, hashlib, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else os.path.join(os.path.dirname(__file__), "..", ".."))
STATUSES = {"pass", "partial", "pending", "n/a"}
CLOSES = re.compile(r"^adapted: \S|\b(step \d+|(Engine|Front end|Full testing|Complete)( and (Engine|Front end|Full testing|Complete))? steps?|Stop [12]|FEAT-\d{3}|issue #?\d+)\b|(?<!\w)#\d+\b")
NAMES = {
    "build-order": "tools/workshop-kit/checklists/06_implementation/06_build-order.json",
    "contract-build": "tools/workshop-kit/checklists/06_implementation/07_contract-build.json",
    "db-build": "tools/workshop-kit/checklists/06_implementation/08_db-build.json",
    "be-build": "tools/workshop-kit/checklists/06_implementation/09_be-build.json",
    "fe-build": "tools/workshop-kit/checklists/06_implementation/10_fe-build.json",
    "contract-verification": "tools/workshop-kit/checklists/06_implementation/12_contract-verification.json",
    "build-gate": "tools/workshop-kit/checklists/06_implementation/13_build-gate.json",
}

# Finished before kit 2.5.788: these records stay as they were answered on kit 2.5.682. The number is the hash of their
# rows with answer, note and evidence, so nothing changes without a new number here. A new feature never joins this list.
FINISHED_KIT = "2.5.682"
FINISHED = {
    "FEAT-009": "750de305a17d2f35866778f59300ef0ff7827aaa065ad43f63e20e338c9f3c9e",
    "FEAT-236": "b760959143a1e8b09e13811eba4601565c97cf3f9b4e119d16e69fdc6e4c50ea",
}

# Done before one record for each checklist was asked for (2026-12-23), or part of the frame of all pages.
DONE_WITHOUT_ALL_RECORDS = {"FEAT-001", "FEAT-218", "FEAT-236"}
MODEL = "FEAT-009"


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
        if path.endswith(".json") and not rt.is_record(json.load(open(full, encoding="utf-8"))):
            if frag not in keys(json.load(open(full, encoding="utf-8")), set()):
                return f"has no '{frag}'"
        elif frag not in rt.text(full):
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
    if feature in FINISHED:
        if d.get("kit") != FINISHED_KIT:
            problems.append(f"{rel}: a finished record names its kit, {FINISHED_KIT}")
    elif "kit" in d:
        problems.append(f"{rel}: only {sorted(FINISHED)} may stay on an old kit")
    elif have != want:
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


def finished(problems):
    for feature, known in FINISHED.items():
        rows = []
        for f in sorted(glob.glob(os.path.join(ROOT, "docs/build/features", feature, "*.json"))):
            for r in json.load(open(f, encoding="utf-8"))["items"]:
                rows.append([os.path.basename(f), r["subtab"], r["id"], r["title"], r["status"], r["note"], r["evidence"]])
        if hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest() != known:
            problems.append(f"docs/build/features/{feature}: the rows of a finished feature changed")


def read_json(path):
    with rt.opened(os.path.join(ROOT, path)) as f:
        return json.load(f)


def complete(problems):
    """A feature that is done has all seven records, each with at least the parts that FEAT-009 answered. Size S has none."""
    with rt.opened(os.path.join(ROOT, "docs/planning/feature-inventory.json")) as f:
        small = {r["Feature ID"] for r in csv.DictReader(f) if r["Size"] == "S"}
    done = {x["feature"] for x in read_json("docs/build/feature-order.json")["features"] if x["status"] == "done"}
    for feature in sorted(done - small - DONE_WITHOUT_ALL_RECORDS):
        for name, checklist in NAMES.items():
            rel = f"docs/build/features/{feature}/{name}.json"
            if not os.path.exists(os.path.join(ROOT, rel)):
                problems.append(f"{rel}: missing, but the feature is done")
                continue
            asked = set(read_json(f"docs/build/features/{MODEL}/{name}.json")["subtabs"]) & {p[0] for p in points(checklist)}
            for part in sorted(asked - set(read_json(rel)["subtabs"])):
                problems.append(f"{rel}: the part {part} is not answered, but the feature is done")


def main():
    problems = []
    files = sorted(glob.glob(os.path.join(ROOT, "docs/build/features/FEAT-[0-9][0-9][0-9]/*.json")))
    for f in files:
        check(os.path.relpath(f, ROOT), problems)
    finished(problems)
    complete(problems)
    for p in problems:
        print(p)
    print(f"feature checklists: {len(files)} records, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
