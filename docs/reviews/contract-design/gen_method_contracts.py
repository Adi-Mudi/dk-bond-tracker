#!/usr/bin/env python3
"""Build the per-method service contracts (layer_contract 2_service_rules.2_method_contracts).

One row per public service method: inputs, output, errors raised, transaction, side effects, auth rule
(contract checklist S5-L2-6.8). Generated from the existing design so nothing is retyped by hand:
  contracts/openapi.yaml                          inputs, output, error statuses
  design/backend/data-access/service-notes.json   function ↔ operation, transaction
  design/backend/service-layer-plan.json          owned tables, gateway, engine jobs
Usage: python3 -B docs/reviews/contract-design/gen_method_contracts.py [--check]   (writes into contracts/layer_contract.json; --check only compares, for CI)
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
BACKUP_CODES = {'list_backups': 'driveNotConnected', 'create_backup': 'driveNotConnected / conflict', 'set_extra_lock': 'driveNotConnected / conflict', 'remove_extra_lock': 'driveNotConnected / conflict', 'restore_backup': 'appNotEmpty / appUpdateRequired / backupDamaged / driveNotConnected; BackupPasswordWrong → 400 backupPasswordWrong'}
MIDDLEWARE = '400 / 413 / 415 schema and size checks, 401 nonce guard, 429 rate group, 500 central handler — raised before or around the service, never by it'


def ref_name(schema):
    if not isinstance(schema, dict):
        return None
    if '$ref' in schema:
        return schema['$ref'].split('/')[-1].replace('.json', '')
    if schema.get('type') == 'object':
        return 'inline object (' + ', '.join(schema.get('properties', {})) + ')'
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


FETCH = 'fetch merge through SyncService: fetch_run + source_snapshot + bond_instrument (U) + instrument_change, one short transaction after the network part (DB W4)'
# Per-operation writes (design/backend/api/api-detail.json S4-L5-7.1 "what commits together", DB CRUD matrix,
# operation descriptions). change_log records POSITION actions only (saved / moved / fieldFilled / limitOverride /
# paymentRecorded), so it appears only on those operations.
WRITES = {
    'createBond': 'issuer_company + bond_instrument (only when nobody fetched the bond) + bond_position + watchlist_entry + change_log (saved, fieldFilled) + alert (a lowered rating that already stands), one unit of work',
    'updateBond': 'bond_position (the fields of the owner of this entry; own_values of every watched entry of the bond) + change_log (fieldFilled)',
    'deleteWatchBond': 'deletes change_log + watchlist_entry + bond_position of the entry; with the last entry of the bond also its facts, ratings, history and alerts through SyncService (DBC-32), one unit of work',
    'moveBond': 'holding + monthly_payment, one row for each old payout that the owner named (paid, or not for me) and none for a payout to come: planned payouts are worked out and never stored (D-01) + bond_position.goal_id when a goal is chosen + watchlist_entry.moved_at + change_log (moved, and paymentRecorded for each saved payout), one commit; holding and monthly_payment written through PortfolioService.add_bought',
    'removeInvalidBond': 'deletes the invalid candidate row (bond_position / watchlist_entry); a held row is refused (409)',
    'setListingStatus': 'bond_instrument listing status through SyncService (not called by the version 1 app)',
    'linkGoal': 'bond_position.goal_id only, filled once (no change_log: goals are not position actions)',
    'createPayment': 'monthly_payment + change_log (paymentRecorded)',
    'updatePayment': 'monthly_payment (an early exit also deletes the later unrecorded schedule rows) + change_log (paymentRecorded)',
    'createGoal': 'goal only (no change_log: goals are not position actions)',
    'updateGoal': 'goal only', 'archiveGoal': 'goal only (archived flag)', 'restoreGoal': 'goal only (archived flag taken away)',
    'dismissAlert': 'alert (dismissed)', 'markAllAlertsRead': 'alert read watermark (rows kept)', 'clearAlerts': 'alert cleared-through watermark (rows kept)',
    'updatePrefs': 'app_settings (settings column group)',
    'setWatchSort': 'app_settings.watchlist_sort only (query R37 app_settings.keep_watchlist_sort; the trigger raises the row version of the settings)',
    'markChangesSeen': 'bond_instrument.changes_seen_at only, through the sync feature (query R40 bond_instrument.keep_seen)',
    'autoFetchConsent': 'app_settings consent answer (query R21 app_settings.update_versioned); auto-fetch itself stays off in version 1 (DBC-12, COMING SOON)',
    'dismissUpdate': 'update_check (Later / Remind me tomorrow) — the update query is missing in query-index-map (hand-off HO-CT-06)',
    'oauthCallback': 'app_settings Google connection columns (the stored grant) — a GET with a side effect on purpose (catalog EX-13)',
    'disconnectGmail': 'app_settings Google connection columns cleared (token deleted)',
    'disconnectDrive': 'app_settings Drive connection column cleared (token and backup key deleted; the backups stay in Drive)',
    'createBackup': 'app_settings backup columns (last_backup_at, snapshot_status, last_backup_schema_version, last_backup_hash_algorithm) after the upload is checked',
    'restoreBackup': 'the whole database file, replaced in one step, only while no bond and no goal exists (BK-4)',
    'setExtraLock': 'app_settings backup columns after the new backup is checked; the key in the SecretStore',
    'removeExtraLock': 'app_settings backup columns after the new backup is checked; the key in the SecretStore',
    'sendFeedback': 'feedback_outbox row (202); the relay job sends it later',
    'retryFeedback': 'feedback_outbox rows updated with the send result',
    'checkUpdates': 'update_check (latest result, at most once per 24 h) — the update query is missing in query-index-map (hand-off HO-CT-06)',
}
FETCHES = {'lookupIsin', 'refreshBondFacts', 'refreshWatchlist', 'triggerSync', 'autoFetchSync', 'applyLookup'}
# service-notes.json derives the transaction from the HTTP verb; these four follow what the method really writes
# (contract checklist batch 5 round 3, OpenCode): the back-end record is locked, so the correction lives here.
TX_OVERRIDE = {
    'lookupIsin': 'write: the websites are asked first with no transaction open, then one `uow.write` stores their answers (DB W4) and one of its own clears old answers; then one `uow.read`',
    'refreshWatchlist': 'read: the watched bonds; then the request ends and one worker asks for each bond outside a transaction, with one `uow.write` for each bond (DB W4)',
    'getSyncState': 'none while the engine runs (state in memory); after a start one `uow.read` over fetch_run',
    'oauthCallback': 'write: the token exchange runs first with no transaction open, then one `uow.write` stores the grant (R21; ROLLBACK on any error)',
    'checkUpdates': 'read (R22), then the outside call with no transaction open, then one `uow.write` storing the result (update query to be added, HO-CT-06)',
    'restoreBackup': 'no row transaction: download and checks first, then every connection is closed, the checked copy replaces the empty database file in one atomic rename, and the connections open again',
    'checkExtraLock': 'no write transaction: reads the key from the SecretStore',
    'testEmailAlert': 'no write transaction: reads prefs (R20) in autocommit, then the outside call through OauthService',
}
NO_SAVE = {'checkExtraLock': 'nothing saved (compares the typed password with the key in the SecretStore)', 'testEmailAlert': 'nothing in the database; one test e-mail sent by calling OauthService (Gmail API, send-only grant)', 'searchEntities': 'nothing saved (local search; an exact ISIN may offer a fetch preview)'}


# what a method does besides its own answer
MORE = {'moveBond': 'deletes the entries of the same ISIN at other brokers, with their kept answers, in the same commit (DBC-10); no website is asked (DBC-12)',
        'lookupIsin': 'no Watchlist Entry is made; one worker then reads the trading days of NSE that are missing (market_day, market_trade), one `uow.write` for each day'}
# service-notes.json is locked and names the method after its operation; these have another name in the code
IN_CODE = {'getBonds': 'all_watched', 'getWatchDetail': 'watch_detail', 'getWatchMonths': 'watch_months', 'getLiquidity': 'liquidity'}


def side_effects(service, method, op):
    oid = op['operationId']
    out = []
    if oid in WRITES:
        out.append('writes: ' + WRITES[oid])
    elif oid in FETCHES:
        out.append('writes: ' + FETCH)
    elif oid in NO_SAVE:
        out.append(NO_SAVE[oid])
    if oid in MORE:
        out.append(MORE[oid])
    m = re.search(r'Outside call: ([^.]+)\.', op.get('description', ''))
    if m:
        out.append('outside call: ' + m.group(1) + ' — before BEGIN or after COMMIT, never inside the transaction')
    if oid == 'oauthCallback':
        out.append('outside call: oauth: Google token endpoint (code + PKCE verifier exchange) — before BEGIN')
    if oid in ('startGmailConnect', 'startDriveConnect'):
        out.append('browser redirect to Google Sign-In (PKCE verifier kept in memory); nothing written')
    return out or (['none (read only)'] if method == 'GET' else ['none'])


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
            if o['function'] in BACKUP_CODES:
                errs = [e.replace('409 conflict', '409 ' + BACKUP_CODES[o['function']]) for e in errs]
            rows.append({
                'service': s['service'], 'method': fn, **({'in_code': IN_CODE[op_id]} if op_id in IN_CODE else {}), 'door': f'{m} {path} ({op_id})',
                'inputs': inputs_of(op), 'output': output_of(op),
                'errors_raised': errs or ['none (the service raises nothing; the edge answers ' + ', '.join(c for c in op['responses'] if c[0] in '45') + ')'],
                'transaction': TX_OVERRIDE.get(op_id, o.get('transaction', '')), 'side_effects': side_effects(s['service'], m, op),
                'auth': auth_of(op)})
for j in plan.get('engine_jobs', []):
    fn = re.sub(r'[^a-z0-9]+', '_', j['job'].lower()).strip('_')
    rows.append({
        # a job with its own door (First start runs at start-up, not from the scheduler) states it in the plan
        'service': 'MaintenanceService', 'method': fn, 'door': j.get('contract_door', 'job door apps/backend/src/features/maintenance/jobs.py'),
        'inputs': j.get('inputs', ['run date (injected clock)']), 'output': j.get('output', 'job result recorded: ' + j.get('writes_own', '')),
        'errors_raised': j.get('errors', ['none to a client: a failure is logged (errors-and-logs job_logs) and the job retries on its next run']),
        'transaction': j.get('transaction', 'one unit of work per called service step; outside calls before BEGIN or after COMMIT'),
        'side_effects': j.get('side_effects', ['calls ' + ', '.join(j.get('calls', [])), j.get('does', '')]),
        'auth': 'internal job door — no HTTP caller; runs inside the engine process'})

# consistency: a method that writes must have a write transaction, and one that writes nothing must not open one
bad = []
for r in rows:
    if r['service'] == 'MaintenanceService' or r['method'] == 'restore_backup':  # restore replaces the whole file, no row transaction (BK-4)
        continue
    writes = any(e.startswith('writes:') for e in r['side_effects'])
    tx_write = 'uow.write' in r['transaction']
    if writes != tx_write:
        bad.append(f"{r['method']}: writes={writes} but transaction={r['transaction'][:40]!r}")
if bad:
    raise SystemExit('transaction / side-effect mismatch:\n  ' + '\n  '.join(bad))

doc = {
    'generated_by': 'docs/reviews/contract-design/gen_method_contracts.py',
    'sources': ['contracts/openapi.yaml', 'design/backend/data-access/service-notes.json', 'design/backend/service-layer-plan.json'],
    'middleware_errors': MIDDLEWARE,
    'count': len(rows),
    'methods': rows,
}
import sys
lc_path = ROOT / 'contracts/layer_contract.json'
text = lc_path.read_text()
lc = json.loads(text)
sec = lc['sections'] if 'sections' in lc else lc
if '--check' in sys.argv:
    # CI drift check: the stored block must equal a fresh build from openapi.yaml and the back-end design
    if sec['2_service_rules'].get('2_method_contracts') != doc:
        sys.exit('2_method_contracts is stale: run python3 -B docs/reviews/contract-design/gen_method_contracts.py')
    print(f'2_method_contracts current ({len(rows)} methods)'); sys.exit(0)
sec['2_service_rules']['2_method_contracts'] = doc
lc_path.write_text(json.dumps(lc, indent=1, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''))
print(f'{len(rows)} method contracts written')
