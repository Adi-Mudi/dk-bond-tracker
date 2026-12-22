#!/usr/bin/env python3
"""Check shared-components.proposed.json: every E1-E22 and kit 1-40 is placed exactly once, every inventory id exists,
every inventory row marked shared is covered, at most 10 first components, unique names."""
import collections, html, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
d = json.loads((Path(__file__).resolve().parent / "shared-components.proposed.json").read_text(encoding="utf-8"))
rows = d["shared"] + d["not_shared"]
bad = []
for key, want in (("element", [f"E{i}" for i in range(1, 23)]), ("kit", list(range(1, 41)))):
    c = collections.Counter(x for r in rows for x in r[key])
    bad += [f"{key} {x} is missing" for x in want if not c[x]] + [f"{key} {x} appears {n} times" for x, n in c.items() if n > 1 or x not in want]
s = (ROOT / "docs/planning/component-inventory.html").read_text(encoding="utf-8")
inv = {}
for r in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
    c = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", x))).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
    if len(c) > 2: inv[c[0].split(" · ")[0]] = (c[2], c[3])
known = set(inv) | {v for _, t in inv.values() for v in re.findall(r"\b([A-Z]+\d+) \(", t)}
used = [x for r in d["shared"] for x in r["inventory"]]
bad += [f"inventory id {x} does not exist" for x in used if x not in known]
placed = set(used) | {x for r in d["not_shared"] for x in r["element"]}
bad += [f"inventory row {k} is shared but not placed" for k, (v, _) in inv.items() if v == "shared" and k not in placed]
names = [r["name"] for r in d["shared"]]
if len(set(names)) != len(names): bad.append("a name is used twice")
if sum(bool(r.get("first")) for r in d["shared"]) > 10: bad.append("more than 10 first components")
print("\n".join(bad) or f"shared components: {len(names)}, first {sum(bool(r.get('first')) for r in d['shared'])}; all 22 elements, 40 kit types and {sum(v == 'shared' for v, _ in inv.values())} inventory rows placed once")
sys.exit(1 if bad else 0)
