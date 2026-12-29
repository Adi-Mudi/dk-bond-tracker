import json,sys,re
d=json.load(open(sys.argv[1])); byid={t['id']:t for t in d['tables']}
fname={(t['id'],f['id']):f['name'] for t in d['tables'] for f in t['fields']}
# parents first
deps={t['name']:set() for t in d['tables']}
fks={t['name']:[] for t in d['tables']}
for r in d['relationships']:
    c=byid[r['startTableId']]; p=byid[r['endTableId']]
    deps[c['name']].add(p['name'])
    fks[c['name']].append((r['name'],fname[(c['id'],r['startFieldId'])],p['name'],fname[(p['id'],r['endFieldId'])],r['deleteConstraint'].upper(),r['updateConstraint'].upper()))
order=[];
while len(order)<len(deps):
    for n in sorted(deps):
        if n not in order and deps[n]<=set(order): order.append(n)
out=["PRAGMA foreign_keys = ON;"]
for n in order:
    t=next(x for x in d['tables'] if x['name']==n)
    pk=[f['name'] for f in t['fields'] if f['primary']]
    cols=[]
    for f in t['fields']:
        s=f"  {f['name']} {f['type']}"
        if f['notNull'] and not (len(pk)==1 and f['primary']): s+=" NOT NULL"
        if f['notNull'] and len(pk)==1 and f['primary']: s+=" NOT NULL"
        g=re.search(r'GENERATED ALWAYS AS \((.*)\) (STORED|VIRTUAL)$', f['comment'])
        if g: s+=f" GENERATED ALWAYS AS ({g.group(1)}) {g.group(2)}"
        elif f['default']: s+=f" DEFAULT {f['default']}"
        if f.get('check'): s+=f"\n    CONSTRAINT ck_{n}_{f['name']} CHECK ({f['check']})"
        cols.append(s)
    cols.append(f"  CONSTRAINT pk_{n} PRIMARY KEY ({', '.join(pk)})")
    for name,col,pt,pc,od,ou in fks[n]:
        cols.append(f"  CONSTRAINT {name} FOREIGN KEY ({col}) REFERENCES {pt} ({pc}) ON DELETE {od} ON UPDATE {ou}")
    out.append(f"CREATE TABLE {n} (\n"+",\n".join(cols)+"\n) STRICT;")
    for f in t['fields']:
        if f['unique'] and not f['primary']: out.append(f"CREATE UNIQUE INDEX uq_{n}_{f['name']} ON {n} ({f['name']});")
    for i in t['indices']:
        out.append(f"CREATE {'UNIQUE ' if i['unique'] else ''}INDEX {i['name']} ON {n} ({', '.join(i['fields'])})" + (f" WHERE {i['where']}" if i.get('where') else "") + ";")
open(sys.argv[2],'w').write("\n".join(out)+"\n")
print('tables',len(order),'statements',len(out))
