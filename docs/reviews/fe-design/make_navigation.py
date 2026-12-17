#!/usr/bin/env python3
"""Check docs/planning/app-navigation.yaml and write docs/planning/app-navigation.html from it (--check: fail if stale)."""
import html, json, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/planning/app-navigation.html"
d = yaml.safe_load((ROOT / "docs/planning/app-navigation.yaml").read_text(encoding="utf-8"))
reqs = {r["id"] for r in json.loads((ROOT / "docs/requirements/dk_bond_tracker_global_prd_20261130.json").read_text(encoding="utf-8"))["requirements"]}
S = {s["id"]: (l, s) for l in d["lanes"] for s in l["screens"]}
bad = []
if len(S) != sum(len(l["screens"]) for l in d["lanes"]): bad.append("a screen id is used twice")
for r in d["rules"]:
    if "src" not in r and r["req"] not in reqs: bad.append(f"unknown requirement {r['req']}")
for i, (_, s) in S.items():
    for r in [s["req"]] + [o["req"] for o in s.get("opens", []) if "req" in o]:
        if r not in reqs: bad.append(f"{i}: unknown requirement {r}")
    for o in s.get("opens", []):
        if "outside" not in o and o.get("to") not in S: bad.append(f"{i}: opens unknown screen {o.get('to')}")
first = {l["screens"][0]["id"] for l in d["lanes"]}
seen, todo = set(first), list(first)
while todo:
    for o in S[todo.pop()][1].get("opens", []):
        if o.get("to") in S and o["to"] not in seen: seen.add(o["to"]); todo.append(o["to"])
bad += [f"{i}: no way to reach it" for i in S if i not in seen]
for f in d["flows"]:
    for a, b in zip(f["path"], f["path"][1:]):
        if a not in S or b not in [o.get("to") for o in S[a][1].get("opens", [])]: bad.append(f"flow '{f['task']}': no way from {a} to {b}")
    if len(f["path"]) > 4: bad.append(f"flow '{f['task']}': more than three steps")
    for k in ("end", "fail", "slow", "cancel", "offline"):
        for q in __import__("re").findall(r"\b[A-Z]{2}-[A-Z]?\d+", f[k]):
            if q not in reqs: bad.append(f"flow '{f['task']}': unknown requirement {q}")
if bad: sys.exit("app-navigation.yaml:\n - " + "\n - ".join(bad))
e = html.escape
W, GAP, BX, HEAD = 268, 22, 30, 34            # lane width, gap, left gutter for the arrows, top
pos, boxes, arrows, height = {}, [], [], 0
for li, l in enumerate(d["lanes"]):
    y = 70
    for s in l["screens"]:
        out = s.get("opens", []); h = 50 + 17 * len(out) + (17 if s.get("also_from") or s.get("state") else 0)
        pos[s["id"]] = (li * (W + GAP) + BX, y, W - BX, h); y += h + 20
    height = max(height, y)
for li, l in enumerate(d["lanes"]):
    x = li * (W + GAP)
    boxes.append(f'<rect class="lane" x="{x}" y="4" width="{W + 6}" height="{height - 8}" rx="12"/><text class="lane-t" x="{x + 14}" y="34">{e(l["name"])}</text>')
    n = 0
    for s in l["screens"]:
        bx, by, bw, bh = pos[s["id"]]
        t = [f'<rect class="box {s["kind"]}{" miss" if s.get("state") else ""}" x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8"/>',
             f'<text class="name" x="{bx + 12}" y="{by + 21}">{e(s["name"])}</text><text class="meta" x="{bx + 12}" y="{by + 38}">{s["kind"]} · {s["req"]}</text>']
        ty = by + 55
        extra = s["state"] if s.get("state") else ("also from the " + s["also_from"]) if s.get("also_from") else ""
        if extra: t.append(f'<text class="meta warn" x="{bx + 12}" y="{ty}">{e(extra)}</text>'); ty += 17
        for o in s.get("opens", []):
            tl, ts = S[o["to"]] if "to" in o else (None, {"name": o["outside"]}); far = tl is not l
            t.append(f'<text class="go{" far" if far else ""}" x="{bx + 12}" y="{ty}">→ {e(o["by"])}{e(": " + ts["name"]) if far else ""}</text>')
            if not far:
                _, y2, _, _ = pos[o["to"]]; y1 = ty - 4; y2 += 18; off = 8 + 5 * (n % 4); n += 1
                arrows.append(f'<path class="flow" marker-end="url(#a)" d="M{bx} {y1} C{bx - off - 6} {y1} {bx - off - 6} {y2} {bx - 2} {y2}"/>')
            ty += 17
        boxes.append("".join(t))
total = len(d["lanes"]) * (W + GAP)
page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>App navigation</title><style>
:root{{--bg:#eff2f5;--card:#fff;--ink:#18212c;--mute:#525f70;--line:#cfd7e2;--teal:#28595b;--amber:#8c5409}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}main{{max-width:1480px;margin:0 auto;padding:24px 16px 50px}}
h1{{font-size:25px;margin:0 0 4px}}p{{color:var(--mute);margin:0 0 14px}}.wrap{{overflow-x:auto}}svg{{min-width:1180px;width:100%;height:auto;display:block}}
.lane{{fill:#e6ebf0}}.lane-t{{font-weight:700;font-size:17px;fill:var(--teal)}}.box{{fill:var(--card);stroke:var(--line)}}.box.page{{stroke:var(--teal);stroke-width:1.6}}.box.miss{{stroke:var(--amber);stroke-dasharray:5 4}}
.name{{font-weight:650;font-size:13.5px;fill:var(--ink)}}.meta{{font-size:11px;fill:var(--mute)}}.warn{{fill:var(--amber)}}.go{{font-size:11.5px;fill:var(--ink)}}.go.far{{fill:var(--teal);font-weight:600}}
.flow{{fill:none;stroke:var(--teal);stroke-width:1.5;stroke-dasharray:5 5;animation:m 1.1s linear infinite}}@keyframes m{{to{{stroke-dashoffset:-20}}}}@media (prefers-reduced-motion:reduce){{.flow{{animation:none}}}}
h2{{font-size:19px;margin:26px 0 8px}}.tw{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;min-width:900px;background:var(--card);font-size:13.5px}}th,td{{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}}th{{background:#e6ebf0}}ul{{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:16px 0 0;padding:12px 18px 12px 34px}}</style></head><body><main>
<h1>App navigation</h1><p>{len(S)} screens, sheets and dialogs under the five items of the bottom bar. Made from app-navigation.yaml; change that file, never this page.
An arrow leads to the screen it opens; text in green opens a screen under another item.</p>
<div class="wrap"><svg viewBox="0 0 {total} {height}" role="img" aria-label="Map of all screens and how they connect"><defs><marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="#28595b"/></marker></defs>
{"".join(boxes)}{"".join(arrows)}</svg></div>
<h2>The main tasks, step by step</h2><div class="tw"><table><tr><th>Task</th><th>Steps</th><th>Ends with</th><th>If it fails</th><th>If it takes too long</th><th>If you cancel</th><th>Offline</th></tr>
{"".join("<tr><td><b>" + e(f["task"]) + "</b></td><td>" + " → ".join(e(S[i][1]["name"]) for i in f["path"]) + "</td>" + "".join(f"<td>{e(f[k])}</td>" for k in ("end", "fail", "slow", "cancel", "offline")) + "</tr>" for f in d["flows"])}</table></div>
<h2>Rules for every screen</h2><ul>{"".join(f'<li>{e(r["text"])} <small>({e(r.get("req") or r["src"])})</small></li>' for r in d["rules"])}</ul></main></body></html>
"""
if "--check" in sys.argv:
    ok = OUT.exists() and OUT.read_text(encoding="utf-8") == page; print("fresh" if ok else "stale"); sys.exit(0 if ok else 1)
OUT.write_text(page, encoding="utf-8"); print(f"app-navigation.html: {len(S)} screens, {sum(len(s.get('opens', [])) for _, s in S.values())} ways between them, all reachable, all requirements exist")
