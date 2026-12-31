#!/usr/bin/env python3
"""Checks every decision record of the project: docs/adr and each adr folder under design/, contracts/ and observability/.

1. The system records (design/architecture/adr) have the MADR 4.0 fields.
2. Every accepted record names what was chosen, why, and at least one option that was rejected; an old one that
   does not is named in a later record that does.
3. An accepted decision is never rewritten and never taken away: compared with --base (origin/feat), its choice, its reason and
   its options are the same, also when its status says which record replaced it.
4. A number stands once in a folder, and the README of docs/adr names every record.
5. A decision that is on hold until a day (revisit_when begins with it) is looked at again on that day.

Usage: python3 -B design/architecture/adr/check_adrs.py [--base origin/feat]   (exit 1 when a record is incomplete or rewritten)
"""
import datetime, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt
ROOT = Path(__file__).resolve().parents[3]
SYSTEM, PROJECT = 'design/architecture/adr', 'docs/adr'
STATUS = {'proposed', 'accepted', 'rejected', 'deprecated', 'superseded'}
FRONT = ['status', 'date', 'decision-makers', 'id', 'reversibility']
HEADS = ['## Context and Problem Statement', '## Decision Drivers', '## Considered Options', '## Decision Outcome',
         '### Consequences', '### Confirmation', '## Pros and Cons of the Options', '## More Information']
FROZEN = ('decision_outcome', 'outcome', 'reason', 'decision', 'decisions', 'tools', 'options', 'considered_options', 'alternatives')
WHY_NOT = ('option', 'name', 'for', 'against', 'verdict', 'why', 'reason')   # the scores follow the marks of the matrix
PATH = re.compile(r'[\w./{}*-]*[\w}-]+/[\w./{}*-]+|[\w-]+\.(?:md|json|csv|txt|yaml|yml|html)\b')   # a file may move; the decision stays the same
NUMBER = re.compile(r'\d+(?:\.\d+)+')   # a raised version has its record in docs/stack/library-changes.json


def records(root):
    out = sorted(p for top in ('docs', 'design', 'contracts', 'observability') for p in (root / top).glob('**/adr/*.json'))
    return [p.relative_to(root).as_posix() for p in out if re.match(r'^\d{3,4}-[a-z0-9-]+\.json$', p.name)]


def status_of(data):
    """The state of a decision; a text record says it in its own words, its header says only that the page is in use."""
    said = data.get('status', '')
    if rt.is_record(data):
        found = re.search(r'(?im)^(?:- |\| *)?(?:\*\*)?status:?(?:\*\*)?:?(?: *\|)? *(?:\*\*)?(\w+)', rt.text_of(data))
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
        text = rt.text_of(data)
        part = re.search(r'(?ims)^## (?:considered )?options\b.*?(?=^## |\Z)', text)
        named = max(0, len(re.findall(r'(?m)^(?:[-*] |\| (?!Option|-))', part.group(0))) - 1) if part else 0
        return named + len(re.findall(r'(?im)^- (?:\*\*)?(?:rejected|alternatives?|options?(?: considered)?|considered options)(?:\*\*)?\b[^\n:]*:(?:\*\*)? *\S', text))
    options = data.get('considered_options') or data.get('options') or data.get('alternatives') or []
    if isinstance(options, dict):
        options = list(options.values())
    if isinstance(options, str):
        return 1
    said = [str(o.get('result') or o.get('verdict') or o.get('status') or '').lower() if isinstance(o, dict) else '' for o in options]
    return sum(one.startswith(('reject', 'not ')) for one in said) if any(said) else len(options) - (0 if data.get('alternatives') else 1)


def option_gaps(all_data):
    """The accepted records that name no rejected option, and no later record does it for them."""
    later = {one['record'] for d in all_data.values() if isinstance(d, dict) for one in d.get('decisions') or []
             if isinstance(one, dict) and one.get('record') and one.get('chosen') and one.get('reason') and one.get('rejected')}
    return [f'{name}: names no option that was rejected' for name, d in all_data.items()
            if status_of(d) == 'accepted' and rejected(d) < 1 and name not in later and not d.get('tools')]


def over(all_data, today):
    """The decisions on hold whose day has come: the Developer looks at them again, and a new record says what holds from then on."""
    days = {name: re.match(r'\d{4}-\d\d-\d\d', str(d.get('revisit_when') or '')) for name, d in all_data.items() if isinstance(d, dict) and status_of(d) == 'accepted'}
    return [f'{name}: on hold until {day.group(0)}; ask the Developer again and write a new record' for name, day in days.items() if day and day.group(0) <= today]


def core(data):
    """What nobody may rewrite, without paths and blanks: a page of text whole but for its status, a page of fields its choice and its options."""
    if rt.is_record(data):
        text = re.sub(r'(?im)^(?:# .*|status:.*|- (?:\*\*)?status:?(?:\*\*)?:?.*)$', '', rt.text_of(data))
    else:
        kept = {k: data[k] for k in FROZEN if data.get(k)}
        for k in ('considered_options', 'options'):
            if isinstance(kept.get(k), list):
                kept[k] = [{f: o[f] for f in WHY_NOT if f in o} | ({} if 'scores' in o else {'result': o.get('result')}) if isinstance(o, dict) else o for o in kept[k]]
        text = json.dumps(kept, ensure_ascii=False, sort_keys=True) if kept else ''
    return ' '.join(NUMBER.sub('N', PATH.sub('PATH', text)).replace('`', '').split())


def rewritten(name, old, new):
    """Also when the page is replaced: then only its status says so."""
    if status_of(old) != 'accepted' or core(old) == core(new):
        return []
    return [f'{name}: an accepted decision was rewritten; write a new record and let this one say "superseded by ..."']


def old_data(root, base, name):
    for one in (name, re.sub(r'\.json$', '.md', name)):
        done = subprocess.run(['git', 'show', f'{base}:{one}'], cwd=root, capture_output=True, text=True)
        if done.returncode == 0:
            return json.loads(done.stdout) if one.endswith('.json') else rt.new(name, done.stdout, 'an-older-record', '2026-01-01')
    return None


def list_gaps(names, readme):
    out = [f'{name}: is not in {PROJECT}/README.md' for name in names if name.startswith(PROJECT + '/') and name.rsplit('/', 1)[1] not in readme]
    there = {name.rsplit('/', 1)[1] for name in names if name.startswith(PROJECT + '/')}
    out += [f'{PROJECT}/README.md names {one}, which is gone' for one in sorted(set(re.findall(r'\b\d{3,4}-[a-z0-9-]+\.json\b', readme)) - there)]
    ids = [re.match(r'(.*/\d+)-', name).group(1) for name in names]
    return out + [f'{one}: two records have this number' for one in sorted(set(ids)) if ids.count(one) > 1]


def taken_away(root, base, names):
    """The records that the base has and we do not; a base that Git does not know is an error."""
    done = subprocess.run(['git', 'ls-tree', '-r', '--name-only', base], cwd=root, capture_output=True, text=True)
    if done.returncode:
        return [f'the base {base} is not known to Git, so nothing was compared']
    old = {re.sub(r'\.md$', '.json', one) for one in done.stdout.splitlines() if re.match(r'(docs|design|contracts|observability)/(.*/)?adr/\d{3,4}-[a-z0-9-]+\.(json|md)$', one)}
    return [f'{one}: an accepted decision is never taken away; {base} has it' for one in sorted(old - set(names))]


def main(argv):
    base = argv[1] if argv[:1] == ['--base'] else None
    names = records(ROOT)
    data = {name: rt.load(ROOT / name) for name in names}
    bad = [f'{name}: ' + '; '.join(gaps) for name in names if name.startswith(SYSTEM + '/') and (gaps := system_gaps(rt.text(ROOT / name)))]
    bad += over(data, datetime.date.today().isoformat())
    bad += option_gaps(data) + list_gaps(names, (ROOT / PROJECT / 'README.md').read_text(encoding='utf-8'))
    bad += [f'{name}: nothing of its decision can be compared' for name in names if status_of(data[name]) == 'accepted' and not core(data[name])]
    bad += taken_away(ROOT, base, names) if base else []
    for name in names if base else []:
        if old := old_data(ROOT, base, name):
            bad += rewritten(name, old, data[name])
    for one in bad: print('ERROR', one)
    print(f'{len(names)} ADR(s) checked, {len(bad)} problem(s)')
    return 1 if bad or not names else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
