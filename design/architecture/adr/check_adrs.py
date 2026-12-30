#!/usr/bin/env python3
"""Checks every decision record of the project: docs/adr and each adr folder under design/, contracts/ and observability/.

1. The system records (design/architecture/adr) have the MADR 4.0 fields.
2. Every accepted record in docs/adr names what was chosen, why, and at least one option that was rejected; an old one that
   does not is named in a later record that does.
3. An accepted decision is never rewritten: compared with --base (origin/feat), its choice, its reason and its options are the
   same, or its status says which record replaced it.
4. A number stands once in a folder, and the README of docs/adr names every record.

Usage: python3 -B design/architecture/adr/check_adrs.py [--base origin/feat]   (exit 1 when a record is incomplete or rewritten)
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt
ROOT = Path(__file__).resolve().parents[3]
SYSTEM, PROJECT = 'design/architecture/adr', 'docs/adr'
STATUS = {'proposed', 'accepted', 'rejected', 'deprecated', 'superseded'}
FRONT = ['status', 'date', 'decision-makers', 'id', 'reversibility']
HEADS = ['## Context and Problem Statement', '## Decision Drivers', '## Considered Options', '## Decision Outcome',
         '### Consequences', '### Confirmation', '## Pros and Cons of the Options', '## More Information']
FROZEN = ('decision_outcome', 'outcome', 'reason', 'decision', 'decisions', 'tools', 'options')
PATH = re.compile(r'[\w./{}*-]*[\w}-]+/[\w./{}*-]+|[\w-]+\.(?:md|json|csv|txt|yaml|yml|html)\b')   # a file may move; the decision stays the same
NUMBER = re.compile(r'\d+(?:\.\d+)+')   # a raised version has its record in docs/stack/library-changes.json


def records(root):
    out = sorted(p for top in ('docs', 'design', 'contracts', 'observability') for p in (root / top).glob('**/adr/*.json'))
    return [p.relative_to(root).as_posix() for p in out if re.match(r'^\d{3,4}-[a-z0-9-]+\.json$', p.name)]


def status_of(data):
    """The state of a decision; a text record says it in its own words, its header says only that the page is in use."""
    said = data.get('status', '')
    if rt.is_record(data):
        found = re.search(r'(?im)^(?:status: *|- \*\*status:\*\* *|\*\*status:?\*\*:? *|\| *status *\| *)(\w+)', rt.text_of(data))
        said = found.group(1) if found else 'accepted'
    return (said.lower().split() or [''])[0]


def system_gaps(text):
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    fm = dict(l.split(':', 1) for l in m.group(1).splitlines()) if m else {}
    errs = [f'front matter {k}' for k in FRONT if k not in fm]
    st = fm.get('status', '').strip().split()[0] if fm.get('status') else ''
    if st not in STATUS: errs.append(f'status {st!r} not in {sorted(STATUS)}')
    errs += [f'heading {h}' for h in HEADS if h not in text]
    if text.count('Good, because') < 1 or text.count('Bad, because') < 1: errs.append('consequences need gains and costs')
    if len(text.split()) > 1200: errs.append('longer than about two pages')
    return errs


def rejected(data):
    """How many options a record names that were not taken."""
    if rt.is_record(data):
        part = re.search(r'(?ims)^## (?:considered )?options\b.*?(?=^## |\Z)', rt.text_of(data))
        return max(0, len(re.findall(r'(?m)^(?:[-*] |\| (?!Option|-))', part.group(0))) - 1) if part else 0
    options = data.get('considered_options') or data.get('options') or []
    said = [str(o.get('result') or o.get('verdict') or o.get('status') or '').lower() for o in options]
    return sum(one.startswith('reject') for one in said) if any(said) else max(0, len(options) - 1)


def option_gaps(all_data):
    """The accepted records of docs/adr that name no rejected option, and no later record does it for them."""
    later = {one['record'] for d in all_data.values() if isinstance(d, dict) for one in d.get('decisions') or []
             if isinstance(one, dict) and one.get('record') and one.get('chosen') and one.get('reason') and one.get('rejected')}
    return [f'{name}: names no option that was rejected' for name, d in all_data.items()
            if name.startswith(PROJECT + '/') and status_of(d) == 'accepted' and not rejected(d) and name not in later and not d.get('tools')]


def core(data):
    """What nobody may rewrite, without paths and blanks."""
    if rt.is_record(data):
        text = rt.text_of(data)
        found = re.search(r'(?ims)^##+ (?:\d+\. )?decision(?: outcome)?\b.*?(?=^##? |\Z)', text)
        text = found.group(0) if found else ''
    else:
        kept = {k: data[k] for k in FROZEN if k in data}
        kept['considered'] = [o.get('option') if isinstance(o, dict) else o for o in data.get('considered_options') or []]
        text = json.dumps(kept, ensure_ascii=False, sort_keys=True)
    return ' '.join(NUMBER.sub('N', PATH.sub('PATH', text)).replace('`', '').split())


def rewritten(name, old, new):
    if status_of(old) == 'accepted' and status_of(new) not in ('superseded', 'deprecated') and core(old) != core(new):
        return [f'{name}: an accepted decision was rewritten; write a new record and let this one say "superseded by ..."']
    return []


def old_data(root, base, name):
    for one in (name, re.sub(r'\.json$', '.md', name)):
        done = subprocess.run(['git', 'show', f'{base}:{one}'], cwd=root, capture_output=True, text=True)
        if done.returncode == 0:
            return json.loads(done.stdout) if one.endswith('.json') else rt.new(name, done.stdout, 'an-older-record', '2026-01-01')
    return None


def list_gaps(names, readme):
    out = [f'{name}: is not in {PROJECT}/README.md' for name in names if name.startswith(PROJECT + '/') and name.rsplit('/', 1)[1] not in readme]
    ids = [re.match(r'(.*/\d+)-', name).group(1) for name in names]
    return out + [f'{one}: two records have this number' for one in sorted(set(ids)) if ids.count(one) > 1]


def main(argv):
    base = argv[1] if argv[:1] == ['--base'] else None
    names = records(ROOT)
    data = {name: rt.load(ROOT / name) for name in names}
    bad = [f'{name}: ' + '; '.join(gaps) for name in names if name.startswith(SYSTEM + '/') and (gaps := system_gaps(rt.text(ROOT / name)))]
    bad += option_gaps(data) + list_gaps(names, (ROOT / PROJECT / 'README.md').read_text(encoding='utf-8'))
    for name in names if base else []:
        if old := old_data(ROOT, base, name):
            bad += rewritten(name, old, data[name])
    for one in bad: print('ERROR', one)
    print(f'{len(names)} ADR(s) checked, {len(bad)} problem(s)')
    return 1 if bad or not names else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
