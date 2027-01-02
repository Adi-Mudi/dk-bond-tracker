#!/usr/bin/env python3
"""GENERATES design/backend/api-route-plan.json, service-layer-plan.json, feature-folder-map.json
from contracts/openapi.yaml, design/db/coverage/crud-matrix.json, docs/planning/feature-inventory.html
and the Stage 1 layer decisions in design/backend/layers/layers.json (table owners, allowed service calls, gateways).
Re-run after any contract, CRUD or layer change: python3 -B tools/be-design/gen_plans.py  (--check: fail if stale).
Fails (exit 2) when a write cannot reach the owner of its table through the allowed service calls."""
import json, re, sys, collections, html as H
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt
ROOT = Path(__file__).resolve().parents[2]; D = ROOT / 'design/backend'
VER = '2.9.0+portfolio-and-goals'
VER_OF = {"backend_api_route_plan": "2.9.5+portfolio-goals-and-app-faults", "backend_service_layer_plan": "2.9.3+portfolio-goals-and-app-faults", "backend_feature_folder_map": "2.9.3+portfolio-goals-and-app-faults"}   # a plan that alone changed after the others
o = yaml.safe_load(open(ROOT / 'contracts/openapi.yaml'))
L = rt.load(D / 'layers/layers.json')
FEATURES = {f['feature']: f for f in L['features']}
PAGE = {'dashboard':'Dashboard','watchlist':'Watchlist','portfolio':'Portfolio','goals':'Goals','alerts':'Alerts','search':'Search','settings':'Settings','about':'About'}
EXEMPT = {'/gmail/connect', '/drive/connect', '/auth/google/callback'}
CROSS_CUTTING = {'FEAT-118': ('portfolio', 'Idempotency-Key middleware (no double-post) — shared/http; its table effect belongs to the owner feature only')}
# FEAT-210 is also named on the three Gmail connection calls (they make feedback by e-mail possible); only the feedback calls write feedback_outbox.
# FEAT-186 is the shared top bar: its sync button calls triggerSync, the bell and the eye have their own calls.
NOT_OWN_TABLES = {('oauth', 'FEAT-210'), ('sync', 'FEAT-186')}
snake = lambda s: re.sub(r'(?<!^)(?=[A-Z])', '_', s).lower()
cls = lambda f: ''.join(w.capitalize() for w in f.split('_'))
GATEWAY_FILE = {'sync': 'apps/backend/src/features/sync/gateways/ (one per Data Source)', 'oauth': 'apps/backend/src/features/oauth/gateway.py (Google OAuth + Gmail)',
                'about': 'apps/backend/src/features/about/gateway.py (GitHub Releases)', 'feedback': 'apps/backend/src/features/feedback/gateway.py (Feedback desk)',
                'backup': 'apps/backend/src/features/backup/gateway.py (Google Drive, hidden app folder)'}

owner, column_split = {}, {}
for f in L['features']:
    for t in f['owns_tables']:
        name = t.split(' ')[0]
        if '—' in t and 'except' not in t:
            column_split.setdefault(name, []).append(f['feature'])
        else:
            owner[name] = f['feature']
owner['change_log'] = 'shared/audit'
owner['saved_answer'] = 'shared/audit'
owner['failed_job'] = 'shared/audit'
calls = {f: [c.split(' ')[0] for c in v['calls_services']] for f, v in FEATURES.items()}
def reach(f, seen=None):
    seen = set() if seen is None else seen
    for c in calls.get(f, []):
        if c not in seen:
            seen.add(c); reach(c, seen)
    return seen
def owns(feature, table):
    return owner.get(table) == feature or feature in column_split.get(table, [])

ops = collections.OrderedDict()
for p, v in o['paths'].items():
    for m, op in v.items():
        if m in ('get','post','put','patch','delete'):
            ops.setdefault(op.get('tags',['?'])[0], []).append((m.upper(), p, op))
cm = list(rt.rows(ROOT / 'design/db/coverage/crud-matrix.json'))
TABLES = [c for c in cm[0] if c not in ('feature_id','feature','build_order','page','note')]
BYID = {r['feature_id']: r for r in cm}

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
            out[next(iter(users))] += ' ' + rt.text(ROOT / 'contracts/schemas' / f_)
    return out

OWN = owned_schema_text(o)

def op_tables(tag, op):
    agg = collections.defaultdict(set)
    for fid in set(re.findall(r'FEAT-\d{3}', json.dumps(op) + OWN[op['operationId']])):
        if fid in CROSS_CUTTING and CROSS_CUTTING[fid][0] != tag:
            continue
        if (tag, fid) in NOT_OWN_TABLES:
            continue
        r = BYID.get(fid)
        if r:
            for t in TABLES:
                agg[t].update(r[t] or '')
    return agg
def tag_tables(tag):
    agg = collections.defaultdict(set)
    for m, p, op in ops.get(tag, []):
        for t, v in op_tables(tag, op).items():
            agg[t] |= v
    return {t: ''.join(c for c in 'CRUD' if c in agg[t]) for t in TABLES if agg[t]}

problems = []
def split_access(feature, tables):
    own = {t: '' for t in TABLES if owns(feature, t)}
    read, via = [], {}
    for t, crud in tables.items():
        if owns(feature, t):
            own[t] = crud
        elif owner.get(t) == 'shared/audit':
            via[t] = 'shared audit recorder'
        else:
            if 'R' in crud:
                read.append(t)
            if set(crud) - {'R'}:
                o_ = owner.get(t) or column_split.get(t, ['?'])[0]
                if o_ in reach(feature):
                    via[t] = f"{cls(o_)}Service ({''.join(c for c in crud if c != 'R')})"
                else:
                    problems.append(f"{feature} writes {t} ({crud}) but cannot reach owner {o_}")
    return {t: (c or 'via other features or jobs') for t, c in own.items()}, sorted(read), via

def gateway(tag, p, op):
    if '502' not in op.get('responses', {}): return None
    if p.startswith('/prefs/email') or p.startswith('/gmail') or p.startswith('/drive'): return 'oauth: Google gateway'
    if p.startswith('/backups'): return 'backup: Google Drive gateway'
    if p == '/updates': return 'about: GitHub Releases gateway'
    if p.startswith('/feedback'): return 'feedback: Feedback desk gateway'
    return 'sync: Source gateways'

def hdr(i, kind, title, stage):
    return {"id": i, "kind": kind, "title": title, "version": VER_OF.get(i, VER), "status": "draft", "stage": stage, "generated_by": "tools/be-design/gen_plans.py",
            "sources": ["contracts/openapi.yaml v" + re.match(r'\d+\.\d+\.\d+', str(o['info']['version'])).group(), "design/db/coverage/crud-matrix.json", "docs/planning/feature-inventory.html",
                        "design/backend/layers/layers.json " + re.sub(r"-dev\.\d+", "", rt.rv.joined(L))]}

route = hdr('backend_api_route_plan','backend_design_route_plan','API route plan — every operation, one section per feature', 2)
route['rules'] = [
 "Request ID middleware tags the request; every log line carries it (errors-and-logs.json).",
 "Loopback nonce guard: header X-DKBT-Nonce (LoopbackNonce), single-use per run; missing or wrong -> 401 authRequired. Exempt only on /gmail/connect, /drive/connect and /auth/google/callback. Mechanics live in the Security Plan (SEC-15/SEC-18).",
 "Idempotency-Key (UUID v4) required on every POST and PATCH write; same key + same body replays; same key + different body is refused.",
 "Schema check validates body and query against the contract before the controller runs; failure -> 400 validationError with field errors.",
 "Rate group: an operation that lists 429 checks its cooldown (SEC-18) before calling the service.",
 "The controller only maps HTTP to one service call of its own feature; no business rule and no SQL. Answers go through the Response mapper."]
route['check_codes'] = {"N": "nonce", "I": "Idempotency-Key", "V": "schema check", "RL": "rate group"}
route['features'] = []
for tag, lst in ops.items():
    feat = tag if tag != 'system' else None
    route['features'].append({"feature": tag, "controller": f"apps/backend/src/features/{tag}/controller.py ({cls(tag)}Controller)" if feat else "apps/backend/src/shared/health/ (ops door, not a layer)",
      "operations": [{"method": m, "path": p, "operationId": op['operationId'],
        "checks": [c for c, ok in (("N", p not in EXEMPT), ("I", m in ('POST','PATCH')), ("V", True), ("RL", '429' in op.get('responses',{}))) if ok],
        "service": f"{cls(tag)}Service.{snake(op['operationId'])}" if feat else None, "gateway": gateway(tag, p, op),
        "answers": sorted(op.get('responses', {}))} for m, p, op in lst]})
route['totals'] = {"paths": len(o['paths']), "operations": sum(len(v) for v in ops.values()), "features": len(ops)}

JOBS = [
 {"job": "Midnight Job Run", "door": "maintenance/jobs.py", "calls": ["PortfolioService (mark missed payment dates)", "SyncService (clear Source Snapshots older than one day)", "AlertsService (alert retention)"], "writes_own": "job_run (job_type rawDataClear)", "does": "one Job Run row per date; incremental vacuum through the shared DB writer"},
 {"job": "Watchlist expiry", "door": "maintenance/jobs.py", "calls": ["WatchlistService"], "writes_own": "job_run (job_type watchlistExpiry)", "does": "OFF in version 1: not scheduled, nothing is deleted automatically (DBC-11; WL-X7 and ST-X5 superseded); returns as DBC-H2 (coming soon), which asks the owner before any watching-only entry is deleted"},
 {"job": "Alert rules", "door": "maintenance/jobs.py", "calls": ["AlertsService"], "writes_own": "— (no job_run row: the DB allows job_run only for rawDataClear and watchlistExpiry; this job writes job log lines — errors-and-logs job_logs)", "does": "raise Danger, Mismatch and Reminder alerts after each Sync and at midnight"},
 {"job": "Sync on the auto-fetch setting", "door": "maintenance/jobs.py", "calls": ["SyncService"], "writes_own": "— (no job_run row: the DB allows job_run only for rawDataClear and watchlistExpiry; this job writes job log lines — errors-and-logs job_logs)", "does": "never on app start (DS-05)"},
 {"job": "Update Check", "door": "maintenance/jobs.py", "calls": ["AboutService"], "writes_own": "— (no job_run row: the DB allows job_run only for rawDataClear and watchlistExpiry; this job writes job log lines — errors-and-logs job_logs)", "does": "once a day"},
 {"job": "Feedback Outbox retry", "door": "maintenance/jobs.py", "calls": ["FeedbackService"], "writes_own": "— (no job_run row: the DB allows job_run only for rawDataClear and watchlistExpiry; this job writes job log lines — errors-and-logs job_logs)", "does": "retry with backoff"},
 {"job": "First start", "door": "app.py start-up (composition root) → MaintenanceService", "calls": ["legacy import (features/maintenance/legacy_import.py: the old app's file, one transaction, before the migrations; FEAT-236 FR-003…FR-012)", "SyncService (seed the 17 Data Sources)", "SettingsService (default settings)", "AboutService (update_check row)"], "writes_own": "— (no job_run row: the DB allows job_run only for rawDataClear and watchlistExpiry; this job writes job log lines — errors-and-logs job_logs)", "does": "one-shot at first start, before the engine opens its port (FEAT-236)", "contract_door": "start-up door apps/backend/src/app.py (composition root) → MaintenanceService.first_start; not a scheduled job", "inputs": ["the engine settings (Settings.from_env: the data folder DKBT_DATA_DIR and the database path)", "files/bonds.db when it is there (the old app's file, opened read-only), a left-over bonds.new.db, legacy-bonds.db", "run date (injected clock)"], "output": "our database file with every old row that fits and the starting rows; one job_finished log event (jobType firstStart, a count per table and notBroughtOver; no ISIN, name or amount — FR-010, XC-4); then the nonce is made and the port opens", "errors": ["server error (the engine stops; no client is connected yet), each shown as the fault screen copy (spec §5 error path):", "step 1: the start environment lacks a value — Settings.from_env raises; startup_failed", "step 1: the files folder cannot be written — the settings check refuses it before the log or the database opens; startup_failed with the key DKBT_DATA_DIR, exit code 2", "step 2: a foreign file — files/bonds.db holds neither our id nor the old tables; no file is changed", "step 3: a disk or SQLite error while copying — the write raises; the old file is unchanged", "step 4: the count or paise check fails — rolled back; the old file is unchanged", "step 7: a migration fails — migrate.MigrationError; our file is unchanged (migrate rolls back)", "step 8: the port is taken — the web server cannot bind", "no error: a row that does not fit stays in legacy-bonds.db and one Alert names it (FR-006, FR-007); a start killed between the two renames or before the old Google keys are removed is finished by the next start (steps 5, 6)"], "transaction": "the import: one write transaction over bonds.new.db with the count and paise check before COMMIT; the starting rows: data_source seed by INSERT … ON CONFLICT (source_code) DO NOTHING, app_settings and update_check by INSERT … WHERE NOT EXISTS inside BEGIN IMMEDIATE; no outside call", "side_effects": ["calls the legacy import, SyncService (seed the 17 Data Sources), SettingsService (default settings), AboutService (update_check row)", "files: deletes a left-over bonds.new.db, renames bonds.db to legacy-bonds.db and bonds.new.db to bonds.db (a second start finishes a half-done rename)", "removes every old Google key (gmail_*) from legacy-bonds.db with secure_delete and VACUUM", "writes one Alert per old row that does not fit (FR-006) and one per bought bond brought over as a Watchlist Entry for a missing detail (FR-007)", "one-shot at first start, before the engine opens its port (FEAT-236)"]}]  # FEAT-236 step 8: its own door, inputs, output, errors, transaction and side effects (spec §5)

svc = hdr('backend_service_layer_plan','backend_design_service_plan','Service layer plan — functions, own tables, projections, called services and gateways per service', 1)
svc['rules'] = [
 "A service is the only place for business rules; it never builds SQL and never opens a network connection itself.",
 "A service writes only its own tables (layers.json table owners) through its own repository; another feature's table is changed only by calling that feature's service (writes_via_service).",
 "Reads of another feature's tables are named SELECT-only projections in the reader's own repository (reads_by_projection).",
 "The first service called by a door owns the unit of work (BEGIN IMMEDIATE, short commit, single DB writer); called services join it.",
 "Outside work goes through the feature's own gateway. A gateway failure keeps last-known data and returns 502 fetchFailed (IF-EXT-001); it never rolls back unrelated saved data.",
 "Fetched facts merge in DS-03 order, each value keeps its provenance (DS-06), and a user-edited value is never overwritten by a fetch.",
 "Money is integer minor units; dates are YYYY-MM-DD; no floating point."]
svc['cross_cutting_features'] = {k: v[1] for k, v in CROSS_CUTTING.items()}
svc['services'] = []
for tag, lst in ops.items():
    if tag == 'system': continue
    own, read, via = split_access(tag, tag_tables(tag))
    svc['services'].append({"service": f"{cls(tag)}Service", "file": f"apps/backend/src/features/{tag}/service.py", "level": FEATURES[tag]['level'],
        "functions": [snake(op['operationId']) for m,p,op in lst], "owns_tables": own, "reads_by_projection": read, "writes_via_service": via,
        "calls_services": [f"{cls(c)}Service" for c in calls[tag]], "gateway": GATEWAY_FILE.get(tag)})
svc['services'].append({"service": "MaintenanceService", "file": "apps/backend/src/features/maintenance/service.py", "level": FEATURES['maintenance']['level'],
    "functions": [re.sub(r'[^a-z0-9]+', '_', j['job'].lower()).strip('_') for j in JOBS], "owns_tables": {"job_run": "CRU"}, "reads_by_projection": [], "writes_via_service": {},
    "calls_services": sorted({f"{cls(c)}Service" for c in calls['maintenance']} | {w for j in JOBS for c in j['calls'] for w in re.findall(r'[A-Z][a-z]+Service', c)}), "gateway": None})
svc['engine_jobs'] = JOBS

h = rt.text(ROOT / 'docs/planning/feature-inventory.html')
pages = collections.Counter()
for r in re.findall(r'<tr>(.*?)</tr>', h, re.S)[1:]:
    c = [re.sub(r'\s+', ' ', H.unescape(re.sub('<[^>]+>', '', x))).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
    if len(c) >= 4: pages[c[3]] += 1
fm = hdr('backend_feature_folder_map','backend_design_feature_folders','Feature-folder map — one folder per feature, three layers inside', 1)
fm['layout'] = {"feature_folder": L['feature_folder_rule']['path'], "files_inside": L['feature_folder_rule']['files'], "rule": L['feature_folder_rule']['rule'],
  "tests": L['feature_folder_rule']['tests'], "gateways": "inside the feature that owns the outside system (sync, oauth, about, feedback, backup)", "job_door": "apps/backend/src/features/maintenance/jobs.py"}
fm['folders'] = []
for t, l in ops.items():
    if t == 'system':
        fm['folders'].append({"folder": "apps/backend/src/shared/health/", "contract_tag": t, "api_calls": len(l), "role": "ops door, not a layer"}); continue
    own, read, via = split_access(t, tag_tables(t))
    fm['folders'].append({"folder": f"apps/backend/src/features/{t}/", "contract_tag": t, "api_calls": len(l), "page_features": pages.get(PAGE.get(t, ''), 0), "page": PAGE.get(t),
       "files": ["controller.py", "service.py", "repository.py"] + (["gateways/" if t == 'sync' else "gateway.py"] if t in GATEWAY_FILE else []), "owns_tables": own})
fm['folders'].append({"folder": "apps/backend/src/features/maintenance/", "contract_tag": None, "api_calls": 0, "page": None,
   "files": ["jobs.py (job door)", "service.py", "repository.py"], "owns_tables": {"job_run": "CRU"}})
fm['shared_folders'] = {"apps/backend/src/shared/": L['shared_kernel']['holds'], "rule": L['shared_kernel']['rule']}
fm['composition_root'] = L['composition_root']['path']
fm['not_owned_by_one_page'] = {"front_end_shell_features": pages['App shell (all pages)'] + pages['Essentials'] + pages['App frame (contract)'],
  "note": "App shell, Essentials and App frame features are front-end; their backend needs are covered by the shared middleware, sync and health. sync, oauth, feedback, backup and maintenance have no page of their own."}
fm['totals'] = {"features_on_list": sum(pages.values()), "api_calls": route['totals']['operations'], "tables": len(TABLES), "feature_folders": len(fm['folders']) - 1}

if problems:
    print('OWNERSHIP PROBLEMS:'); [print(' -', x) for x in problems]; sys.exit(2)
out = {'api-route-plan.json': route, 'service-layer-plan.json': svc, 'feature-folder-map.json': fm}
stale = []
for name, doc in out.items():
    text = json.dumps(rt.headed(D / name, doc), indent=2, ensure_ascii=False) + '\n'
    if '--check' in sys.argv:
        if not (D / name).exists() or rt.text(D / name) != text: stale.append(name)
    else: rt.save(D / name, text)
if '--check' in sys.argv: print('stale: ' + (', '.join(stale) or 'none')); sys.exit(1 if stale else 0)
print('written:', ', '.join(out), '| operations', route['totals']['operations'], '| ownership problems 0')
