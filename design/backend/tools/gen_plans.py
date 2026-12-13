#!/usr/bin/env python3
"""GENERATES design/backend/api-route-plan.json, service-layer-plan.json, feature-folder-map.json
from contracts/openapi.yaml, design/db/coverage/crud-matrix.csv and docs/planning/feature-inventory.html.
Re-run after any contract or CRUD change: python3 -B design/backend/tools/gen_plans.py  (--check: fail if stale)."""
import csv, json, re, sys, collections, html as H
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[3]; D = ROOT / 'design/backend'
VER = '1.1.0+json-generated'
o = yaml.safe_load(open(ROOT / 'contracts/openapi.yaml'))
FOLDER = {t: t for t in ['dashboard','watchlist','portfolio','goals','alerts','search','settings','about','sync','oauth','feedback']}; FOLDER['system'] = 'shared/health'
PAGE = {'dashboard':'Dashboard','watchlist':'Watchlist','portfolio':'Portfolio','goals':'Goals','alerts':'Alerts','search':'Search','settings':'Settings','about':'About'}
EXEMPT = {'/gmail/connect', '/auth/google/callback'}
snake = lambda s: re.sub(r'(?<!^)(?=[A-Z])', '_', s).lower()
def gateway(p, op):
    if '502' not in op.get('responses', {}): return None
    if p.startswith('/prefs/email') or p.startswith('/gmail'): return 'Google gateway'
    if p == '/updates': return 'GitHub Releases gateway'
    if p.startswith('/feedback'): return 'Feedback desk gateway'
    return 'Source gateways'
ops = collections.OrderedDict()
for p, v in o['paths'].items():
    for m, op in v.items():
        if m in ('get','post','put','patch','delete'):
            ops.setdefault(op.get('tags',['?'])[0], []).append((m.upper(), p, op))
cm = list(csv.DictReader(open(ROOT / 'design/db/coverage/crud-matrix.csv')))
TABLES = [c for c in cm[0] if c not in ('feature_id','feature','build_order','page','note')]
def tag_tables(tag):
    feats = {f for m,p,op in ops.get(tag,[]) for f in re.findall(r'FEAT-\d{3}', json.dumps(op))}
    agg = collections.defaultdict(set)
    for r in cm:
        if r['feature_id'] in feats or r['page'] == PAGE.get(tag):
            for t in TABLES:
                agg[t].update(r[t] or '')
    return {t: ''.join(c for c in 'CRUD' if c in agg[t]) for t in TABLES if agg[t]}
def hdr(i, kind, title, stage):
    return {"id": i, "kind": kind, "title": title, "version": VER, "status": "draft", "stage": stage, "generated_by": "design/backend/tools/gen_plans.py",
            "sources": ["contracts/openapi.yaml v" + o['info']['version'], "design/db/coverage/crud-matrix.csv", "docs/planning/feature-inventory.html"]}
route = hdr('backend_api_route_plan','backend_design_route_plan','API route plan — every operation, one section per feature', 2)
route['rules'] = [
 "Request ID middleware tags the request; every log line carries it (errors-and-logs.json).",
 "Loopback nonce guard: header X-DKBT-Nonce (LoopbackNonce), single-use per run; missing or wrong -> 401 authRequired. Exempt only on /gmail/connect and /auth/google/callback. Mechanics live in the Security Plan (SEC-15/SEC-18).",
 "Idempotency-Key (UUID v4) required on every POST and PATCH write; same key + same body replays; same key + different body is refused.",
 "Schema check validates body and query against the contract before the controller runs; failure -> 400 validationError with field errors.",
 "Rate group: an operation that lists 429 checks its cooldown (SEC-18) before calling the service.",
 "The controller only maps HTTP to one service call; no business rule and no SQL. Answers go through the Response mapper."]
route['check_codes'] = {"N": "nonce", "I": "Idempotency-Key", "V": "schema check", "RL": "rate group"}
route['features'] = []
for tag, lst in ops.items():
    route['features'].append({"feature": tag, "controller": f"backend/src/features/{FOLDER[tag]}/controller.py" if tag != 'system' else "backend/src/shared/health/",
      "operations": [{"method": m, "path": p, "operationId": op['operationId'],
        "checks": [c for c, ok in (("N", p not in EXEMPT), ("I", m in ('POST','PATCH')), ("V", True), ("RL", '429' in op.get('responses',{}))) if ok],
        "service": f"{FOLDER[tag].split('/')[-1]}_service.{snake(op['operationId'])}", "gateway": gateway(p, op),
        "answers": sorted(op.get('responses', {}))} for m, p, op in lst]})
route['totals'] = {"paths": len(o['paths']), "operations": sum(len(v) for v in ops.values()), "features": len(ops)}
JOBS = {'sync': "Job scheduler: Sync on the user's auto-fetch setting (never on app start, DS-05)", 'alerts': 'Job scheduler: Alert rules after each Sync and at midnight',
        'about': 'Job scheduler: Update Check once a day', 'feedback': 'Job scheduler: Feedback Outbox retry with backoff'}
svc = hdr('backend_service_layer_plan','backend_design_service_plan','Service layer plan — functions, repositories, gateways and timed work per service', 1)
svc['rules'] = [
 "A service is the only place for business rules; it never builds SQL and never opens a network connection itself.",
 "Database work goes through repositories inside one unit of work (one transaction, BEGIN IMMEDIATE, short commit) through the single DB writer; reads use the shared connection (WAL).",
 "Outside work goes through gateways. A gateway failure keeps last-known data and returns 502 fetchFailed (IF-EXT-001); it never rolls back unrelated saved data.",
 "Fetched facts merge in DS-03 order, each value keeps its provenance (DS-06), and a user-edited value is never overwritten by a fetch.",
 "Money is integer minor units; dates are YYYY-MM-DD; no floating point."]
svc['services'] = [{"service": f"{tag}_service", "functions": [snake(op['operationId']) for m,p,op in lst],
    "repositories": tag_tables(tag), "gateways": sorted({gateway(p, op) for m,p,op in lst} - {None}), "timed_work": JOBS.get(tag)}
    for tag, lst in ops.items() if tag != 'system']
svc['engine_jobs'] = [
 {"job": "Midnight Job Run", "tables": "job_run CRU", "does": "marks missed payment dates, clears Source Snapshots older than one day, runs incremental vacuum, writes one Job Run row"},
 {"job": "Fetch merge", "tables": "bond_instrument RU, source_snapshot RD, instrument_change C, fetch_run RU", "does": "the Sync service merge step"},
 {"job": "Alert rules", "tables": "alert CD, holding R, monthly_payment R", "does": "raise Danger, Mismatch and Reminder alerts; 90-day retention"},
 {"job": "First start", "tables": "data_source, app_settings, update_check C", "does": "seeds the 11 Data Sources and default settings"}]
h = (ROOT / 'docs/planning/feature-inventory.html').read_text()
pages = collections.Counter()
for r in re.findall(r'<tr>(.*?)</tr>', h, re.S)[1:]:
    c = [re.sub(r'\s+', ' ', H.unescape(re.sub('<[^>]+>', '', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
    if len(c) >= 4: pages[c[3]] += 1
fm = hdr('backend_feature_folder_map','backend_design_feature_folders','Feature-folder map — one folder per feature, three layers inside', 1)
fm['layout'] = {"feature_folder": "backend/src/features/<feature>/ (closed list, tools/structure/structure.json)",
  "files_inside": {"controller.py": "communication", "service.py": "service", "repository.py": "database", "schemas.py": "contract models"},
  "tests": "backend/tests/features/<feature>/", "gateways": "backend/src/shared/gateways/ (shared by several features)"}
fm['folders'] = [{"folder": f"backend/src/features/{FOLDER[t]}/" if t != 'system' else "backend/src/shared/health/", "contract_tag": t,
   "api_calls": len(l), "page_features": pages.get(PAGE.get(t, ''), 0), "page": PAGE.get(t), "tables": tag_tables(t) if t != 'system' else {}} for t, l in ops.items()]
fm['shared_folders'] = {"backend/src/shared/config/": "Settings loading (port, data folder, timeouts)", "backend/src/shared/logging/": "JSON log lines",
  "backend/src/shared/health/": "GET /health", "backend/src/shared/metrics/": "Counters for requests, fetches and jobs",
  "backend/src/shared/ (middleware)": "Request ID, Nonce guard, Idempotency-Key, Schema check, Response mapper, Job scheduler",
  "backend/src/shared/ (data)": "Connection, DB writer, Transaction (unit of work)",
  "backend/src/shared/gateways/": "Source gateways (one per Data Source), Fetch policy, Google, GitHub Releases, Feedback desk gateways"}
fm['not_owned_by_one_page'] = {"front_end_shell_features": pages['App shell (all pages)'] + pages['Essentials'] + pages['App frame (contract)'],
  "note": "App shell, Essentials and App frame features are front-end; their backend needs are covered by the shared middleware, sync and health. sync, oauth and feedback have no page; they serve Settings, About and the app bar."}
fm['totals'] = {"features_on_list": sum(pages.values()), "api_calls": route['totals']['operations'], "tables": len(TABLES)}
out = {'api-route-plan.json': route, 'service-layer-plan.json': svc, 'feature-folder-map.json': fm}
stale = []
for name, doc in out.items():
    text = json.dumps(doc, indent=2, ensure_ascii=False) + '\n'
    if '--check' in sys.argv:
        if not (D / name).exists() or (D / name).read_text() != text: stale.append(name)
    else: (D / name).write_text(text)
if '--check' in sys.argv: print('stale: ' + (', '.join(stale) or 'none')); sys.exit(1 if stale else 0)
print('written:', ', '.join(out), '| operations', route['totals']['operations'])
