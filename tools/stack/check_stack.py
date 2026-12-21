"""Compares docs/stack/stack-register.json with the real manifest, lock and CI files (stack lock 2.5, versions 2.10).

A difference is: a file that names another version, a range, or no version. Exit 1 on any difference.
--lock also fails while a component is still pending (used when the stack is locked)."""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
reg = json.load(open(os.path.join(ROOT, "docs/stack/stack-register.json"), encoding="utf-8"))
diff, pending, seen = [], [], set()
for c in reg["components"]:
    if c["id"] in seen:
        diff.append(f"{c['id']}: id used twice")
    seen.add(c["id"])
    for k in ("name", "version", "licence", "owner", "decision"):
        if not c[k]:
            diff.append(f"{c['id']}: no {k}")
    if c["status"] == "pending":
        pending.append(c["id"])
    elif c["status"] != "selected":
        diff.append(f"{c['id']}: unknown status {c['status']}")
    for w in c["found_in"]:
        p = os.path.join(ROOT, w["file"])
        if not os.path.exists(p):
            diff.append(f"{c['id']} {c['name']}: {w['file']} does not exist"); continue
        found = {m.group(1) for m in re.finditer(w["pattern"], open(p, encoding="utf-8").read())}
        for v in found or {None}:
            if v != c["version"]:
                diff.append(f"{c['id']} {c['name']}: register {c['version']}, {w['file']} {v or 'has no exact version'}")
for d in diff:
    print("DIFF", d)
print(f"stack: {len(reg['components'])} components, {len(diff)} difference(s), {len(pending)} pending")
sys.exit(1 if diff or ("--lock" in sys.argv and pending) else 0)
