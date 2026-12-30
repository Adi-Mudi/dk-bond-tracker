#!/usr/bin/env python3
"""Check the system architecture ADRs (design/architecture/adr/NNNN-*.md) for the MADR 4.0 fields.

Usage: python3 -B design/architecture/adr/check_adrs.py   (exit 1 when a record is incomplete)
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt
DIR = Path(__file__).resolve().parent
STATUS = {'proposed', 'accepted', 'rejected', 'deprecated', 'superseded'}
FRONT = ['status', 'date', 'decision-makers', 'id', 'reversibility']
HEADS = ['## Context and Problem Statement', '## Decision Drivers', '## Considered Options', '## Decision Outcome',
         '### Consequences', '### Confirmation', '## Pros and Cons of the Options', '## More Information']
bad = 0
files = sorted(p for p in DIR.glob('*.json') if re.match(r'^\d{4}-[a-z0-9-]+\.json$', p.name))
for p in files:
    t = rt.text(p)
    m = re.match(r'^---\n(.*?)\n---\n', t, re.S)
    fm = dict(l.split(':', 1) for l in m.group(1).splitlines()) if m else {}
    errs = [f'front matter {k}' for k in FRONT if k not in fm]
    st = fm.get('status', '').strip().split()[0] if fm.get('status') else ''
    if st not in STATUS: errs.append(f'status {st!r} not in {sorted(STATUS)}')
    errs += [f'heading {h}' for h in HEADS if h not in t]
    if t.count('Good, because') < 1 or t.count('Bad, because') < 1: errs.append('consequences need gains and costs')
    if len(t.split()) > 1200: errs.append('longer than about two pages')
    if errs: bad += 1; print(f'{p.name}: ' + '; '.join(errs))
print(f'{len(files)} ADR(s) checked, {bad} incomplete')
sys.exit(1 if bad or not files else 0)
