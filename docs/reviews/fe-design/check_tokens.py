#!/usr/bin/env python3
"""Check tokens.proposed.json: DTCG shape, every alias resolves, tiers respected, contrast of every text pair (WCAG 2.2 AA)."""
import json, re, sys
from pathlib import Path
T = json.loads((Path(__file__).resolve().parent / "tokens.proposed.json").read_text(encoding="utf-8"))
TYPES = {"color", "dimension", "fontFamily", "duration", "cubicBezier", "number", "typography", "shadow"}
flat, bad = {}, []


def walk(n, path, typ):
    typ = n.get("$type", typ)
    if "$value" in n:
        flat[".".join(path)] = (typ, n["$value"])
        if typ not in TYPES: bad.append(f"{'.'.join(path)}: no type")
        return
    for k, v in n.items():
        if not k.startswith("$"):
            if re.search(r"[.{}]", k): bad.append(f"{k}: name not allowed")
            walk(v, path + [k], typ)


def get(name, seen=()):
    if name not in flat or name in seen: raise KeyError(name)
    t, v = flat[name]
    m = isinstance(v, str) and re.fullmatch(r"\{(.+)\}", v)
    if m:
        t2, v2 = get(m.group(1), seen + (name,))
        if t2 != t: bad.append(f"{name}: type {t} points to {t2}")
        return t, v2
    return t, v


def lum(c): return sum(w * (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), c["components"]))


walk(T, [], None)
for name, (t, v) in flat.items():
    for r in re.findall(r"\{([a-z][\w.-]+)\}", json.dumps(v)):
        try: get(r)
        except KeyError: bad.append(f"{name}: {r} does not exist")
        if name.startswith("component.") and r.startswith("palette."): bad.append(f"{name}: component uses a raw colour")
    rv = get(name)[1]
    if t == "color" and not (isinstance(rv, dict) and len(rv["components"]) == 3 and [round(int(rv["hex"][i:i + 2], 16) / 255, 4) for i in (1, 3, 5)] == rv["components"]): bad.append(f"{name}: colour value")
    if t in ("dimension",) and rv.get("unit") not in ("px", "rem"): bad.append(f"{name}: unit")
PAIRS = [("text", b) for b in ("background", "content", "surface")] + [("text-muted", b) for b in ("background", "content", "surface")] + [("on-primary", "primary"), ("primary", "surface"), ("primary", "background")] + [
    (s, s + "-surface") for s in ("danger", "due", "paid", "scheduled", "matured")] + [("danger", "surface"), ("due", "surface"), ("paid", "surface")]
UI = [("border-field", "surface"), ("border-field", "content"), ("primary", "surface"), ("primary", "background")]  # 3:1, WCAG 1.4.11; card borders are decoration
low = []
for f, b in PAIRS:
    a, c = sorted((lum(get("color." + x)[1]) for x in (f, b)), reverse=True); r = (a + .05) / (c + .05); low.append((r, f, b))
    if r < 4.5: bad.append(f"contrast {f} on {b}: {r:.2f}")
for f, b in UI:
    a, c = sorted((lum(get("color." + x)[1]) for x in (f, b)), reverse=True)
    if (a + .05) / (c + .05) < 3: bad.append(f"contrast {f} on {b}: {(a + .05) / (c + .05):.2f}, needs 3")
print("\n".join(bad) or f"tokens: {len(flat)} values, all aliases resolve, {len(PAIRS)} text pairs and {len(UI)} edges, lowest contrast {min(low)[0]:.2f} ({min(low)[1]} on {min(low)[2]})")
sys.exit(1 if bad else 0)
