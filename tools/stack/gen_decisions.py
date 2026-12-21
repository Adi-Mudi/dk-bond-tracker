"""Writes docs/adr/NNNN-*.json (one decision per stack area) from docs/stack/decision-matrix.json and computes totals
and sensitivity. --check exits 1 when a record is stale or the chosen option does not have the highest total."""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
m = json.load(open(os.path.join(ROOT, "docs/stack/decision-matrix.json"), encoding="utf-8"))
C = m["criteria"]
W = [c["weight"] for c in C]


def total(s, w):
    return round(sum(a * b for a, b in zip(s, w)) / 100, 3)


bad = [] if sum(W) == 100 else ["weights do not add up to 100"]
for a in m["areas"]:
    t = {o: total(s, W) for o, s in a["options"].items()}
    best = max(t, key=t.get)
    if best != a["chosen"] or list(t.values()).count(t[best]) > 1:
        bad.append(f"ADR-{a['adr']}: chosen {a['chosen']}, best total {best}")
    flips = []
    for i, c in enumerate(C):
        for d in (10, -10):
            k = (100 - W[i] - d) / (100 - W[i])
            w = [W[j] + d if j == i else W[j] * k for j in range(len(W))]
            win = max(a["options"], key=lambda o: total(a["options"][o], w))
            if win != a["chosen"]:
                flips.append(f"{c['id']} {d:+d}: {win}")
    rec = {"id": f"ADR-{a['adr']}", "title": f"Stack: {a['area']}", "version": re.sub(r"-dev\.\d+", "", m["version"]), "format": "MADR 4.0 fields in JSON",
           "status": "accepted (PROVISIONAL; the Developer signs at the end)", "date": m["date"], "decision_makers": "Claude (tech lead), delegated 2026-12-17",
           "consulted": "AGY (security), OpenCode (developer)", "register_component": a["component"], "decision_outcome": a["chosen"], "reason": a["why"],
           "considered_options": [{"option": o, "scores": dict(zip([c["id"] for c in C], s)), "total": t[o], "result": "chosen" if o == a["chosen"] else "rejected: lower total"} for o, s in a["options"].items()],
           "sensitivity": flips or "the choice stays the same when any weight moves by 10 points", "accepted_risk": a["risk"], "revisit_when": a["revisit"],
           "matrix": "docs/stack/decision-matrix.json", "generated_by": "tools/stack/gen_decisions.py"}
    p = os.path.join(ROOT, "docs/adr", f"{a['adr']}-{a['slug']}.json")
    text = json.dumps(rec, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p, encoding="utf-8").read() != text:
            bad.append(f"{os.path.relpath(p, ROOT)} is stale")
    else:
        open(p, "w", encoding="utf-8").write(text)
    print(a["adr"], a["area"], t, "FLIPS " + str(flips) if flips else "stable")
print("decisions:", len(m["areas"]), "areas,", len(bad), "problem(s)", *bad)
sys.exit(1 if bad else 0)
