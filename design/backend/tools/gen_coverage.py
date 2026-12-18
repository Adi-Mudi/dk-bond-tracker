#!/usr/bin/env python3
"""Backend coverage check (GENERATED outputs: design/backend/coverage/coverage.csv, coverage/coverage-report.md).

Traces every feature (docs/planning/feature-inventory.html) and every requirement
(RTM, via design/db/coverage/requirement-extraction.csv) to the API call(s), service
and gateway that serve it.

Status:
  linked     - the contract names the feature on the operation (x-feature-ids / FEAT ref)
  inferred   - no contract link, but an operation on the same page serves the same
               tables with the needed action (read, or the write letter) -> should be
               confirmed by adding the FEAT id to the contract
  no-backend - every acceptance row is presentation / prohibition / parked (no data)
  gap        - needs data the backend has no operation for
Re-run: python3 -B design/backend/tools/gen_coverage.py   (--check: fail if outputs are stale or any gap)
"""
import csv, io, json, re, sys, collections, html as H
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT_CSV = ROOT / 'design/backend/coverage/coverage.csv'
OUT_MD = ROOT / 'design/backend/coverage/coverage-report.md'
ENGINE = {'fetch_run', 'source_snapshot', 'instrument_change', 'job_run'}
PAGE_FOLDERS = {
    'Watchlist': ['watchlist'], 'Portfolio': ['portfolio'], 'Goals': ['goals'], 'Dashboard': ['dashboard'],
    'Search': ['search'], 'Settings': ['settings', 'oauth', 'feedback'], 'Alerts': ['alerts'], 'About': ['about', 'feedback'],
    'App shell (all pages)': ['dashboard', 'sync', 'alerts', 'settings'], 'App frame (contract)': ['dashboard', 'sync', 'alerts', 'settings'],
    'App frame': ['dashboard', 'sync', 'alerts', 'settings'], 'Essentials': ['dashboard', 'sync', 'settings', 'system'],
    'Data Sources': ['sync', 'watchlist', 'portfolio'],
}
TABLES = None

def gateway(path, op):
    if '502' not in op.get('responses', {}): return ''
    if path.startswith('/prefs/email'): return 'Google gateway'
    if path == '/updates': return 'GitHub Releases gateway'
    if path.startswith('/gmail'): return 'Google gateway'
    if path.startswith('/feedback'): return 'Feedback desk gateway'
    return 'Source gateways'

STOP = set('the a an of to and or for on in with is be shall system user bond bonds page app card row rows field fields by as at from it its this that when then'.split())
VERB = {'C': ('create', 'add', 'send', 'move', 'apply', 'trigger', 'consent', 'start'),
        'U': ('update', 'set', 'mark', 'dismiss', 'archive', 'apply', 'move', 'refresh', 'consent', 'sync', 'trigger', 'test', 'retry', 'disconnect', 'oauth'),
        'D': ('delete', 'remove', 'clear', 'dismiss', 'disconnect')}
CANON = {('app_settings', 'U'): 'updatePrefs', ('monthly_payment', 'U'): 'updatePayment'}  # the operation whose job is this update
def words(t):
    t = re.sub(r'([a-z])([A-Z])', r'\1 \2', t)
    return {w for w in re.findall(r'[a-z]{3,}', t.lower()) if w not in STOP}

def pick(c, text, ops, L='R'):
    w = words(text)
    def score(o):
        v = re.sub(r'([A-Z]).*', '', o)
        bonus = 0 if L == 'R' else (2 if v == VERB[L][0] else 1 if v in VERB[L][:2] else 0)
        return len(w & ops[o]['words']) * 3 + bonus
    return max(sorted(c), key=score)

def owned_schema_text(spec):
    """$ref'd contracts/schemas files used by exactly one operation count as that operation's own text
    (contract 0.3.0 moved 5 inline response schemas into files; their ids must still trace to the operation)."""
    refs = collections.defaultdict(set)
    for p_, v_ in spec['paths'].items():
        for m_, op_ in v_.items():
            if m_ in ('get', 'post', 'put', 'patch', 'delete'):
                for r_ in set(re.findall(r'"\$ref": "\./schemas/([a-z0-9-]+\.json)"', json.dumps(op_))):
                    refs[r_].add(op_['operationId'])
    out = collections.defaultdict(str)
    for f_, users in refs.items():
        if len(users) == 1:
            out[next(iter(users))] += ' ' + (ROOT / 'contracts/schemas' / f_).read_text()
    return out

def load():
    global TABLES
    o = yaml.safe_load(open(ROOT / 'contracts/openapi.yaml'))
    ops = {}
    own = owned_schema_text(o)
    for p, v in o['paths'].items():
        for m, op in v.items():
            if m in ('get', 'post', 'put', 'patch', 'delete'):
                tag = op.get('tags', ['?'])[0]
                txt = ' '.join([op['operationId'], p, op.get('summary', '')])  # not the description: its wording is general and misled the choice
                ops[op['operationId']] = dict(method=m.upper(), path=p, folder=tag, gw=gateway(p, op), words=words(txt),
                    reqs=set(re.findall(r'\b(?:WL|GL|PF|DB|ST|SE|AL|AB|AF|DS|ES)-[A-Z]?\d{1,2}\b', json.dumps(op) + own[op['operationId']])),
                    feats=set(re.findall(r'FEAT-\d{3}', json.dumps(op) + own[op['operationId']])), crud=collections.defaultdict(set))
    cm = {r['feature_id']: r for r in csv.DictReader(open(ROOT / 'design/db/coverage/crud-matrix.csv'))}
    TABLES = [c for c in next(iter(cm.values())) if c not in ('feature_id', 'feature', 'build_order', 'page', 'note')]
    for oid, d in ops.items():  # op-level CRUD = union of the features the contract links to it
        for f in d['feats']:
            for t in TABLES:
                for L in (cm.get(f, {}).get(t) or ''): d['crud'][t].add(L)
    h = (ROOT / 'docs/planning/feature-inventory.html').read_text()
    feats = []
    for r in re.findall(r'<tr>(.*?)</tr>', h, re.S)[1:]:
        c = [re.sub(r'\s+', ' ', H.unescape(re.sub('<[^>]+>', '', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        if len(c) >= 4: feats.append(c[:4])
    rtm = json.load(open(ROOT / 'docs/requirements/dk_bond_tracker_global_rtm_20261130.json'))['rows']
    rx = collections.defaultdict(list)
    for r in csv.DictReader(open(ROOT / 'design/db/coverage/requirement-extraction.csv')): rx[r['requirement_id']].append(r)
    return ops, cm, feats, rtm, rx

def serve(needs, folders, ops, linked=(), text=''):
    """needs: {table: set(letters)} -> (status, ops, missing)"""
    if linked: return 'linked', sorted(linked), []
    chosen, missing = set(), []
    local = [o for o, d in ops.items() if d['folder'] in folders]
    for t, Ls in sorted(needs.items()):
        for L in sorted(Ls):
            if t in ENGINE and L in 'CUD':
                chosen.update(o for o in ('triggerSync',) if o in ops); continue
            if L == 'R':
                c = [o for o in local if ops[o]['method'] == 'GET' and 'R' in ops[o]['crud'].get(t, ())]
                c = c or [o for o in local if ops[o]['method'] == 'GET']
            else:
                verb = lambda o: re.sub(r'([A-Z]).*', '', o) in VERB[L]
                c = [o for o in local if verb(o) and L in ops[o]['crud'].get(t, ())]
                c = c or [o for o, d in ops.items() if verb(o) and L in d['crud'].get(t, ())]
                c = c or [o for o in local if verb(o) and t in ops[o]['crud']]
                c = c or [o for o, d in ops.items() if verb(o) and t in d['crud']]
            prim = [o for o in c if folders and ops[o]['folder'] == folders[0]]
            if CANON.get((t, L)) in c: chosen.add(CANON[(t, L)])
            elif c: chosen.add(pick(prim or c, text + ' ' + t, ops, L))
            else: missing.append(f'{t}:{L}')
    if missing: return 'gap', sorted(chosen), missing
    return ('inferred' if chosen else 'gap'), sorted(chosen), missing

SUPERSEDED_BY = {r['id']: r['superseded_by'] for r in json.loads((ROOT / 'docs/requirements/dk_bond_tracker_global_prd_20261130.json').read_text())['requirements'] if r.get('superseded_by')}


def main():
    ops, cm, feats, rtm, rx = load()
    rows = []
    for fid, name, desc, page in feats:
        r = cm.get(fid, {})
        needs = {t: set(r.get(t) or '') for t in TABLES if (r.get(t) or '').strip()}
        linked = [o for o, d in ops.items() if fid in d['feats']]
        if not needs and not linked:
            st, oo, miss = 'no-backend', [], ['presentation or layout only: no table in crud-matrix']
        else:
            st, oo, miss = serve(needs, PAGE_FOLDERS.get(page, []), ops, linked, name + ' ' + desc)
        rows.append(['feature', fid, name, page, ' '.join(f'{t}:{"".join(sorted(v))}' for t, v in needs.items()), st, ' '.join(oo),
                     ' '.join(sorted({ops[o]['folder'] + '_service' for o in oo})), ' '.join(sorted({ops[o]['gw'] for o in oo} - {''})), ' '.join(miss)])
    for q in rtm:
        rid, area = q['requirement_id'], q['area']
        acs, ci = rx.get(rid, []), q.get('contract_items') or ''
        if q.get('status') == 'superseded':  # replaced by a newer rule (RTM status): not built, no operation serves it
            by = SUPERSEDED_BY.get(rid, 'a newer rule')
            rows.append(['requirement', rid, q['requirement_text'][:110], area, '', 'superseded', '', '', '', f'superseded by {by}: not built; the replacing rule is traced'])
            continue
        needs = collections.defaultdict(set)
        for a in acs:
            for tok in a['verbs_crud'].split():
                t, _, L = tok.partition(':'); needs[t].update(L)
        if acs and all(a['data'] == 'no' for a in acs):
            st, oo, miss, note = 'no-backend', [], [], acs[0]['no_data_reason']
        elif not acs and str(q.get('contract_items', '')).startswith('none — presentation only'):  # screen-only requirement added after the extraction
            st, oo, miss, note = 'no-backend', [], [], q['contract_items']
        elif area == 'Core data rules':  # the audited RTM names the operation or the engine rule of every DBC row
            txt = ' '.join(ci) if isinstance(ci, list) else ci
            oo = sorted(o for o in ops if re.search(rf'\b{o}\b', txt))
            st, miss, note = ('linked' if oo else 'inferred' if txt else 'gap'), [], txt
        elif isinstance(ci, list) and set(ci) & set(ops):  # the audited RTM names the operations: no guessing
            oo, miss, note = sorted(set(ci) & set(ops)), [], ''
            st = 'linked' if any(rid in ops[o]['reqs'] for o in oo) else 'inferred'
        else:
            rl = [o for o, d in ops.items() if rid in d['reqs']]
            st, oo, miss = serve(dict(needs), PAGE_FOLDERS.get(area, []), ops, rl, q['requirement_text']); note = ' '.join(miss)
            if area == 'Data Sources':  # DS rules are engine behaviour: Sync service + source gateways + fetch policy
                st, oo, note = 'inferred', sorted(set(oo) | {'triggerSync', 'refreshBondFacts', 'lookupIsin'}), 'engine rule: Sync service, source gateways, fetch policy (layers.md)'
        rows.append(['requirement', rid, q['requirement_text'][:110], area, ' '.join(f'{t}:{"".join(sorted(v))}' for t, v in needs.items()), st,
                     ' '.join(oo), ' '.join(sorted({ops[o]['folder'] + '_service' for o in oo})), ' '.join(sorted({ops[o]['gw'] for o in oo} - {''})), note])
    HOLD = re.compile(r'google drive|drive backup|drive-only|backup to google|restore', re.I)
    for r in rows:  # contract hold: Drive backup/restore ops deferred behind SEC-P7 (openapi.yaml header, ruling 2026-12-08)
        if HOLD.search(r[2] + ' ' + r[9]) and r[5] in ('inferred', 'gap'):
            r[5], r[6], r[7], r[8], r[9] = 'deferred', '', '', 'Google gateway (Drive)', 'contract defers Drive backup/restore ops behind SEC-P7 encryption spec (ruling 2026-12-08)'
    buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n')
    w.writerow(['kind', 'id', 'name', 'page_or_area', 'needs_tables', 'status', 'operations', 'services', 'gateways', 'note']); w.writerows(rows)
    csv_text = buf.getvalue()
    cnt = collections.Counter((r[0], r[5]) for r in rows)
    def line(k):
        tot = sum(v for (kk, _), v in cnt.items() if kk == k)
        return f"| {k}s | {tot} | {cnt[(k,'linked')]} | {cnt[(k,'inferred')]} | {cnt[(k,'no-backend')]} | {cnt[(k,'deferred')]} | {cnt[(k,'superseded')]} | {cnt[(k,'gap')]} |"
    used = {o for r in rows for o in r[6].split()}
    unused = sorted(set(ops) - used)
    gaps = [r for r in rows if r[5] == 'gap']
    md = ['# Backend coverage report', '',
          'GENERATED by `design/backend/tools/gen_coverage.py` (script output, not hand counts). Re-run: `python3 -B design/backend/tools/gen_coverage.py`; check: `--check`.', '',
          f'Inputs: feature list ({len(feats)}), RTM ({len(rtm)} requirements), `design/db/coverage/crud-matrix.csv`, `requirement-extraction.csv`, `contracts/openapi.yaml`. Full rows: `coverage.csv`.', '',
          '| Kind | Total | Linked (contract names it) | Inferred (same page, same tables) | No backend need | Deferred (contract hold) | Superseded | Gap |', '|---|---|---|---|---|---|---|---|', line('feature'), line('requirement'), '',
          '- **Linked**: the contract operation carries the FEAT id; fully traced.',
          '- **Inferred**: an operation on the same page serves the same tables with the needed action. The design covers it; the contract should name the FEAT id to make it linked. For a core data rule (DBC) it means an engine or database rule without its own operation; the note names it (from the RTM).',
          '- **No backend need**: presentation, layout, prohibition or parked (v1.1) items; nothing stored, so the front end handles them.',
          '- **Deferred**: the contract holds the operation back on purpose (Google Drive backup/restore, behind the SEC-P7 encryption spec, ruling 2026-12-08).',
          '- **Superseded**: the RTM marks the requirement as replaced by a newer rule; it is not built, and the replacing rule carries the trace.',
          '- **Gap**: needs data and no operation serves it.', '',
          f'Operations used by at least one feature or requirement: {len(used & set(ops))} of {len(ops)}' + (f'; not used: {", ".join(unused)}.' if unused else '.'), '']
    md += ['## Deferred (contract hold)', ''] + ([f'- **{r[1]}** {r[2]} ({r[3]})' for r in rows if r[5] == 'deferred'] or ['None.']) + ['']
    md += ['## Gaps', ''] + ([f'- **{r[1]}** {r[2]} ({r[3]}): missing {r[9] or "an operation"}' for r in gaps] or ['None.']) + ['']
    by = collections.defaultdict(collections.Counter)
    for r in rows: by[r[3]][r[5]] += 1
    md += ['## By page or area', '', '| Page / area | Linked | Inferred | No backend | Deferred | Superseded | Gap |', '|---|---|---|---|---|---|---|']
    md += [f'| {k} | {v["linked"]} | {v["inferred"]} | {v["no-backend"]} | {v["deferred"]} | {v["superseded"]} | {v["gap"]} |' for k, v in sorted(by.items())]
    md_text = '\n'.join(md) + '\n'
    if '--check' in sys.argv:
        stale = (not OUT_CSV.exists() or OUT_CSV.read_text() != csv_text or not OUT_MD.exists() or OUT_MD.read_text() != md_text)
        print('stale' if stale else 'fresh', '| gaps:', len(gaps)); sys.exit(1 if stale or gaps else 0)
    OUT_CSV.write_text(csv_text); OUT_MD.write_text(md_text)
    print(dict(cnt)); print('gaps', len(gaps), '| unused ops', unused)

if __name__ == '__main__':
    main()
