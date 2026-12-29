#!/usr/bin/env python3
"""Print one audit batch of the system architecture design checklist (read-only).

Plan: 6 batches, one per subtab of tools/workshop-kit/checklists/05_design/02_system-architecture.json (system architecture design).
Ids are printed as S<subtab>-L<level>-<id>, unique across the checklist.
Usage: python3 -B docs/reviews/arch-design/show_batch.py <batch 1-N>   (no argument: the plan)
"""
import json, sys, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CL = ROOT / 'tools/workshop-kit/checklists/05_design/02_system-architecture.json'
d = json.loads(CL.read_text())
def items(sub):
    for lv in sub['levels']:
        for g in lv['groups']:
            for c in g['checkpoints']:
                yield lv['level'], g, c
if len(sys.argv) < 2:
    print(f"checklist {CL.name} v{d['checklistVersion']} · {d['checkpointCount']} checkpoints · md5 {hashlib.md5(CL.read_bytes()).hexdigest()}")
    for i, s in enumerate(d['subtabs'], 1):
        print(f"batch {i:2}: S{i} {s['title']} ({sum(1 for _ in items(s))})")
    sys.exit()
b = int(sys.argv[1]); s = d['subtabs'][b - 1]
print(f"# Batch {b}: S{b} {s['title']} — {sum(1 for _ in items(s))} checkpoints\n{s.get('lead','')}\n")
cur = None
for lv, g, c in items(s):
    if (lv, g['title']) != cur:
        cur = (lv, g['title']); print(f"\n## Level {lv} · {g['title']}")
    print(f"S{b}-L{lv}-{c['id']} {c['title']}: {c['condition']}" + (f"  [{c['citation']}]" if c.get('citation') else ''))
