"""P3 workload: build the physical schema, load heavy-but-realistic volume, print the query plan and time of each screen query.
Usage: python3 design/db/physical/tools/p3_workload.py design/db/erd/physical_erd.json [extra SQL]
"""
import sqlite3,subprocess,sys,random,time,json,os,tempfile
W=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..","..",".."))+"/"
phys=sys.argv[1]; extra=sys.argv[2] if len(sys.argv)>2 else ''
out=os.path.join(tempfile.mkdtemp(),'wl_tables.sql')
subprocess.run([sys.executable,W+'design/db/physical/tools/gen_ddl.py',phys,out],check=True,capture_output=True)
c=sqlite3.connect(':memory:'); c.executescript(open(out).read()+extra)
U=lambda t,n: (t+'-'+str(n)+'-').ljust(26,'0')[:26]
random.seed(1)
# volume: 400 companies, 400 bonds, 400 positions (250 held), 250 x 120 months payments, 6000 alerts, 20000 change_log, 5000 instrument_change
c.execute("insert into app_settings(id,install_key) values(?,?)",(U('S',0),U('I',0)))
c.execute("insert into data_source(id,source_code,source_name,website_url,priority_rank) values(?,?,?,?,?)",(U('D',0),'nsdl','NSDL','u',1))
for i in range(400):
    c.execute("insert into issuer_company(id,issuer_code,company_name) values(?,?,?)",(U('C',i),f'{i:04d}'[-4:].replace('0','A',1) if False else f'{i:04d}',f'Company {i} Ltd'))
    c.execute("insert into bond_instrument(id,isin,issuer_company_id,last_fetched_at) values(?,?,?,?)",(U('B',i),f'INE{i:04d}07001',U('C',i),1))
    c.execute("insert into bond_position(id,bond_instrument_id,broker_name,saved_at) values(?,?,?,?)",(U('P',i),U('B',i),'Zerodha',1+i))
    c.execute("insert into watchlist_entry(bond_position_id,moved_at) values(?,?)",(U('P',i),5 if i<250 else None))
    if i<250:
        c.execute("insert into holding(bond_position_id,purchase_on,quantity,invested_minor) values(?,?,?,?)",(U('P',i),'2020-01-01',50,5000000))
        for m in range(120):
            y,mm=2020+m//12,m%12+1
            rec=(y,mm)<(2026,12)
            c.execute("insert into monthly_payment(id,holding_id,payout_month,cycle_number,payment_type,received_minor,tds_minor,principal_minor,remarks_chip,recorded_at) values(?,?,?,?,?,?,?,?,?,?)",
              (U(f'M{i}x',m),U('P',i),f'{y}-{mm:02d}',m+1,'interestAfterTds',*( (41175,4575,0,'onTime',7) if rec else (None,None,None,None,None))))
for k in range(6000):
    h=random.randrange(250); m=random.randrange(120)
    c.execute("insert or ignore into alert(id,holding_id,alert_type,severity,message,payout_month,raised_at,is_read) values(?,?,?,?,?,?,?,?)",(U('A',k),U('P',h),'paymentDue','Reminder','due',f'{2020+m//12}-{m%12+1:02d}',1000+k,0))
for k in range(20000):
    c.execute("insert into change_log(id,bond_position_id,action_code,changed_field,actor,logged_at) values(?,?,?,?,?,?)",(U('L',k),U('P',random.randrange(400)),'fieldFilled',f'f{k}','user',k+1))
c.execute("ANALYZE")
Q={
 'Q1 B1 trigger: company by normalised name':"SELECT id FROM issuer_company WHERE normalised_name = 'COMPANY17'",
 'Q2 Cashflow matrix: one calendar year':"SELECT holding_id, payout_month, received_minor FROM monthly_payment WHERE payout_month BETWEEN '2026-01' AND '2026-12'",
 'Q3 Payout schedule / next payout: open rows by month':"SELECT holding_id, payout_month FROM monthly_payment WHERE recorded_at IS NULL AND payout_month >= '2026-12' ORDER BY payout_month LIMIT 20",
 'Q4 Returns ledger: received per month':"SELECT payout_month, sum(received_minor), sum(tds_minor) FROM monthly_payment WHERE recorded_at IS NOT NULL GROUP BY payout_month",
 'Q5 Payments of one holding':"SELECT * FROM monthly_payment WHERE holding_id = '"+U('P',7)+"' ORDER BY payout_month",
 'Q6 Alert feed (newest first, after clear-all)':"SELECT id FROM alert WHERE dismissed_at IS NULL AND raised_at > 3000 ORDER BY raised_at DESC LIMIT 50",
 'Q7 Alert retention purge':"SELECT count(*) FROM alert WHERE raised_at < 2000",
 'Q8 History of one position':"SELECT * FROM change_log WHERE bond_position_id = '"+U('P',7)+"' ORDER BY logged_at",
 'Q9 Bond by ISIN (lookup / duplicate)':"SELECT id FROM bond_instrument WHERE isin = 'INE0007070001'",
 'Q10 Last sync (top bar)':"SELECT * FROM fetch_run ORDER BY started_at DESC LIMIT 1",
 'Q11 Goal detail: linked positions':"SELECT id FROM bond_position WHERE goal_id = '"+U('G',1)+"'",
 'Q12 Watchlist list (watching only)':"SELECT p.id FROM bond_position p JOIN watchlist_entry w ON w.bond_position_id = p.id WHERE w.moved_at IS NULL",
}
res={}
for name,q in Q.items():
    plan=' | '.join(r[3] for r in c.execute('EXPLAIN QUERY PLAN '+q))
    t=time.perf_counter()
    for _ in range(50): c.execute(q).fetchall()
    ms=(time.perf_counter()-t)/50*1000
    res[name]=(plan,round(ms,3))
    print(f"{name}\n   plan: {plan}\n   {ms:.3f} ms")
print('rows: payments',c.execute('select count(*) from monthly_payment').fetchone()[0],'alerts',c.execute('select count(*) from alert').fetchone()[0],'change_log',c.execute('select count(*) from change_log').fetchone()[0])
