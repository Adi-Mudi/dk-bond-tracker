"""Writes docs/adr/NNNN-*.json (one decision per stack area) from docs/stack/decision-matrix.json and computes totals
and sensitivity. --check exits 1 when a record is stale or the chosen option does not have the highest total."""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_library_marks as marks
import gen_library_options as others
import gen_part_pages as pages

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
m = json.load(open(os.path.join(ROOT, "docs/stack/decision-matrix.json"), encoding="utf-8"))
C = m["criteria"]
W = [c["weight"] for c in C]
REG = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "docs/stack/stack-register.json"), encoding="utf-8"))["components"]}
SPIKE = {i["id"]: i for s in json.load(open(os.path.join(ROOT, "docs/stack/engine-spike.json"), encoding="utf-8"))["sections"] for i in s["items"]}
OPTIONS = marks.load(others.HAND)["areas"]
ROWS = others.options(m, {"areas": OPTIONS}, marks.load(others.OUT), marks.load(marks.OUT))
TRIALS = marks.load(pages.TRIALS)
KNOWN = {r["ID"] for r in rt.rows(os.path.join(ROOT, "docs/planning/traceability-matrix.json"))}


def requirements(area):
    """The numbers of the requirements that need this area: those of its parts in the register."""
    return sorted({i for part in area["component"].split(", ") for i in REG.get(part, {}).get("requirements", [])})


def measured(area):
    """What the trial on the phone and the trials beside the other options measured, with the place where it stands."""
    out = []
    for i in area.get("measured", []):
        one = SPIKE[i]
        out.append({"record": f"docs/stack/engine-spike.json {i}", "result": one.get("result") or one.get("text") or f"Android 9: {one['android_9']}; Android 16: {one['android_16']}"})
    for part in area["component"].split(", "):
        said = pages.tried(part, TRIALS)
        if said and not any(one["record"].startswith(pages.TRIALS) for one in out):
            out.append({"record": f"{pages.TRIALS} {part}", "result": "; ".join(said[k]["why"].replace(f" ({pages.TRIALS})", "") for k in ("6.1", "6.2", "6.3"))})
    if any(REG.get(part, {}).get("scope") == "app" for part in area["component"].split(", ")):
        return out or "not measured in the trial; its tests and the checks of every pull request prove that it works"
    return out or "not in the app, so it has no size and no start time there; its real use runs in our work on GitHub or in the design"


def facts(area, option):
    """Who makes an option and what the public pages say of it (docs/stack/library-option-facts.json)."""
    one = OPTIONS.get(area["adr"], {}).get("options", {}).get(option, {})
    rows = ROWS[area["adr"]][option]
    if not one:
        return {}
    said = {"way_of_calling": {"mark": one["api"][0], "line": one["api"][1]}}
    if not rows:
        return {**said, "no_public_facts": one.get("own") or "its parts stand in without_marks of docs/stack/library-judgements.json"}
    return {**said, "marks": others.as_option(rows, one), "packages": [
        {"name": r["name"], "version": r["version"], "page": r["source"]["page"], "maker": r.get("package", {}).get("publisher") or r["source"]["owner"],
         "safety_score": r["source"]["scorecard"], "brings": r["brings"]} for r in rows]}


def total(s, w):
    return round(sum(a * b for a, b in zip(s, w)) / 100, 3)


def input_errors():
    out = [] if sum(W) == 100 and all(0 < w < 100 for w in W) else ["weights must each lie between 1 and 99 and add up to 100"]
    for c in C:
        numbers = [i for i in str(c.get("trace") or "").split(", ") if i]
        out += [f"weight {c['id']}: {i} is no known requirement" for i in numbers if i not in KNOWN]
        out += [] if numbers else [f"weight {c['id']}: no requirement"]
    ids = [a["adr"] for a in m["areas"]]
    out += [f"ADR-{i} is used twice" for i in sorted(set(ids)) if ids.count(i) > 1]
    for a in m["areas"]:
        out += [f"ADR-{a['adr']}: {k} is empty" for k in ("area", "component", "chosen", "why", "risk", "revisit") if not str(a.get(k) or "").strip()]
        out += [f"ADR-{a['adr']}: {i} is no measurement of the trial" for i in a.get("measured", []) if i not in SPIKE]
        if not requirements(a):
            out.append(f"ADR-{a['adr']}: no requirement needs it")
        if len(a["options"]) < 2:
            out.append(f"ADR-{a['adr']}: at least two options are needed")
        out += [f"ADR-{a['adr']}: scores of {o} must be {len(C)} whole numbers from 1 to 5" for o, s in a["options"].items()
                if len(s) != len(C) or any(type(x) is not int or not 1 <= x <= 5 for x in s)]
        if a["chosen"] not in a["options"]:
            out.append(f"ADR-{a['adr']}: the chosen option is not in the list")
    return out


bad = input_errors()
if bad:
    print("decisions:", len(bad), "problem(s) in the matrix", *bad, sep="\n")
    sys.exit(1)
expected = {f"{a['adr']}-{a['slug']}.json" for a in m["areas"]}
for f in sorted(os.listdir(os.path.join(ROOT, "docs/adr"))):
    if f.endswith(".json") and f not in expected:
        if json.load(open(os.path.join(ROOT, "docs/adr", f), encoding="utf-8")).get("generated_by") == "tools/stack/gen_decisions.py":
            bad.append(f"docs/adr/{f} has no area in the matrix")
for a in m["areas"]:
    t = {o: total(s, W) for o, s in a["options"].items()}
    best = max(t, key=t.get)
    if best != a["chosen"] or list(t.values()).count(t[best]) > 1:
        bad.append(f"ADR-{a['adr']}: chosen {a['chosen']}, best total {best}")
    after = {o: total(s, W) for o, s in others.later(OPTIONS.get(a["adr"])).items()}
    bad += [f"ADR-{a['adr']}: {o}, looked at later, has {x} and the chosen one {t[a['chosen']]}; write a new decision" for o, x in after.items() if x >= t[a["chosen"]]]
    flips = []
    for i, c in enumerate(C):
        for d in (10, -10):
            k = (100 - W[i] - d) / (100 - W[i])
            w = [W[j] + d if j == i else W[j] * k for j in range(len(W))]
            win = max(a["options"], key=lambda o: total(a["options"][o], w))
            if win != a["chosen"]:
                flips.append(f"{c['id']} {d:+d}: {win}")
    rec = {"id": f"ADR-{a['adr']}", "title": f"Stack: {a['area']}", "version": re.sub(r"-dev\.\d+", "", rt.rv.joined(m)), "format": "MADR 4.0 fields in JSON",
           "status": "accepted (PROVISIONAL; the Developer signs at the end)", "date": a.get("date", m["date"]), "decision_makers": "Claude (tech lead), delegated 2026-12-17",
           "consulted": "AGY (security), OpenCode (developer)" if a.get("date", m["date"]) <= "2026-12-22" else "nobody before the decision", "register_component": a["component"], "requirements": requirements(a), "needs": OPTIONS.get(a["adr"], {}).get("needs"), "what_we_already_have": OPTIONS.get(a["adr"], {}).get("built_in"),
           "decision_outcome": a["chosen"], "reason": a["why"], **({"kept_although_the_facts_speak_for": OPTIONS[a["adr"]]["kept"]} if OPTIONS.get(a["adr"], {}).get("kept") else {}),
           "considered_options": [{"option": o, "scores": dict(zip([c["id"] for c in C], s)), "total": t[o], "result": "chosen" if o == a["chosen"] else "rejected: lower total", **facts(a, o)} for o, s in a["options"].items()],
           **({"looked_at_later": {"read_on": marks.load(others.HAND)["date"], "options": [
               {"option": o, "scores": dict(zip([c["id"] for c in C], others.later(OPTIONS[a["adr"]])[o])), "total": x, **facts(a, o)} for o, x in after.items()]}} if after else {}),
           "sensitivity": flips or "the choice stays the same when any weight moves by 10 points", "measured": measured(a), "accepted_risk": a["risk"], "exit_plan": f"cost of a change: {a['options'][a['chosen']][-1]} of 5 (5 = cheap); then the next option of this list", "revisit_when": a["revisit"],
           "matrix": "docs/stack/decision-matrix.json", "generated_by": "tools/stack/gen_decisions.py"}
    p = os.path.join(ROOT, "docs/adr", f"{a['adr']}-{a['slug']}.json")
    text = json.dumps(rt.headed(p, rec), indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        if not os.path.exists(p) or rt.text(p) != text:
            bad.append(f"{os.path.relpath(p, ROOT)} is stale")
    else:
        rt.save(p, text)
    print(a["adr"], a["area"], t, "FLIPS " + str(flips) if flips else "stable")
print("decisions:", len(m["areas"]), "areas,", len(bad), "problem(s)", *bad)
sys.exit(1 if bad else 0)
