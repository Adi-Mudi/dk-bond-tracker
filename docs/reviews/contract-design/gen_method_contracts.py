#!/usr/bin/env python3
"""Build the per-method service contracts (layer_contract 2_service_rules.2_method_contracts).

One row per public service method: inputs, output, errors raised, transaction, side effects, auth rule
(contract checklist S5-L2-6.8). Generated from the existing design so nothing is retyped by hand:
  contracts/openapi.yaml                          inputs, output, error statuses
  design/backend/data-access/service-notes.json   function ↔ operation, transaction
  design/backend/service-layer-plan.json          owned tables, gateway, engine jobs
Usage: python3 -B docs/reviews/contract-design/gen_method_contracts.py   (writes into contracts/layer_contract.json)
"""
import json, re
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[3]
spec = yaml.safe_load((ROOT / 'contracts/openapi.yaml').read_text())
notes = json.loads((ROOT / 'design/backend/data-access/service-notes.json').read_text())
plan = json.loads((ROOT / 'design/backend/service-layer-plan.json').read_text())
by_service = {s['service']: s for s in plan['services']}

ops = {}
for path, item in spec['paths'].items():
    for m, op in item.items():
        if m in ('get', 'post', 'patch', 'put', 'delete'):
            op = dict(op, parameters=list(item.get('parameters', [])) + list(op.get('parameters', [])))
            ops[op['operationId']] = (m.upper(), path, op)

# statuses the SERVICE raises (the rest are raised by middleware before the service runs)
SERVICE_RAISES = {
    '404': 'NotFound → 404 notFound',
    '409': 'Conflict → 409 conflict',
    '412': 'Conflict (stale If-Match) → 412 conflict',
    '422': 'RuleViolated → 422 validationError',
    '502': 'UpstreamFailed → 502 fetchFailed',
}
MIDDLEWARE = '400 / 413 / 415 schema and size checks, 401 nonce guard, 429 rate group, 500 central handler — raised before or around the service, never by it'


def ref_name(schema):
    if not isinstance(schema, dict):
        return None
    if '$ref' in schema:
        return schema['$ref'].split('/')[-1].replace('.json', '')
    if schema.get('type') == 'object':
        return 'inline object (' + ', '.join(list(schema.get('properties', {}))[:6]) + ')'
    return schema.get('type')


def inputs_of(op):
    parts = []
    for p in op.get('parameters', []):
        if '$ref' in p:
            name = p['$ref'].split('/')[-1]
            if name in ('IdempotencyKey', 'IfMatch'):
                continue
            parts.append(name)
        elif p.get('in') in ('path', 'query'):
            parts.append(f"{p['name']} ({p['in']})")
    rb = op.get('requestBody')
    if rb:
        mt = rb.get('content', {}).get('application/json', {})
        parts.append('body ' + (ref_name(mt.get('schema')) or 'object'))
    return parts or ['none']


def output_of(op):
    for code in ('200', '201', '202', '204', '302'):
        r = op['responses'].get(code)
        if r is None:
            continue
        if code in ('204', '302'):
            return f'{code} (no body)'
        if '$ref' in r:
            return f"{code} {r['$ref'].split('/')[-1]}"
        mt = (r.get('content') or {}).get('application/json')
        return f"{code} {ref_name(mt.get('schema')) if mt else '(no body)'}"
    return 'none'


def side_effects(service, method, op):
    out = []
    s = by_service[service]
    writes = {t: v for t, v in (s.get('owns_tables') or {}).items() if any(c in v for c in 'CUD')}
    if method != 'GET' and writes:
        out.append('writes its own tables (' + ', '.join(f'{t} {v}' for t, v in writes.items()) + ') + change_log through the shared audit recorder, all inside the unit of work')
    if method != 'GET' and s.get('writes_via_service'):
        out.append('other tables only through their owning service (' + ', '.join(s['writes_via_service']) + ')')
    if '502' in op['responses'] and s.get('gateway'):
        out.append('outside call through ' + s['gateway'] + ' — before BEGIN or after COMMIT, never inside the transaction')
    elif '502' in op['responses']:
        out.append('outside fetch through the owning service\'s gateway (SyncService gateways) — outside the transaction')
    return out or ['none (read only)' if method == 'GET' else 'none']


def auth_of(op):
    if op.get('security') == []:
        return 'public on purpose (browser redirect, no nonce); state + PKCE checked by the service'
    return 'X-DKBT-Nonce checked by the nonce guard before the service; one owner, no roles — no object-level rule beyond "the record exists" (DB ADR-0004)'


rows = []
for s in notes['services']:
    for o in s['operations']:
        fn, op_id = o['function'], o.get('operation')
        if op_id and op_id in ops:
            m, path, op = ops[op_id]
            errs = [SERVICE_RAISES[c] for c in SERVICE_RAISES if c in op['responses']]
            if op_id == 'moveBond':
                errs = [e.replace('409 conflict', '409 conflict / companyLimitExceeded') for e in errs]
            rows.append({
                'service': s['service'], 'method': fn, 'door': f'{m} {path} ({op_id})',
                'inputs': inputs_of(op), 'output': output_of(op),
                'errors_raised': errs or ['none (the service raises nothing; the edge answers ' + ', '.join(c for c in op['responses'] if c[0] in '45') + ')'],
                'transaction': o.get('transaction', ''), 'side_effects': side_effects(s['service'], m, op),
                'auth': auth_of(op)})
for j in plan.get('engine_jobs', []):
    fn = re.sub(r'[^a-z0-9]+', '_', j['job'].lower()).strip('_')
    rows.append({
        'service': 'MaintenanceService', 'method': fn, 'door': 'job door backend/src/features/maintenance/jobs.py',
        'inputs': ['run date (injected clock)'], 'output': 'job result recorded: ' + j.get('writes_own', ''),
        'errors_raised': ['none to a client: a failure is logged (errors-and-logs job_logs) and the job retries on its next run'],
        'transaction': 'one unit of work per called service step; outside calls before BEGIN or after COMMIT',
        'side_effects': ['calls ' + ', '.join(j.get('calls', [])), j.get('does', '')],
        'auth': 'internal job door — no HTTP caller; runs inside the engine process'})

doc = {
    'generated_by': 'docs/reviews/contract-design/gen_method_contracts.py',
    'sources': ['contracts/openapi.yaml', 'design/backend/data-access/service-notes.json', 'design/backend/service-layer-plan.json'],
    'middleware_errors': MIDDLEWARE,
    'count': len(rows),
    'methods': rows,
}
lc_path = ROOT / 'contracts/layer_contract.json'
text = lc_path.read_text()
lc = json.loads(text)
sec = lc['sections'] if 'sections' in lc else lc
sec['2_service_rules']['2_method_contracts'] = doc
lc_path.write_text(json.dumps(lc, indent=1, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''))
print(f'{len(rows)} method contracts written')
