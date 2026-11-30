import os, json, sqlite3, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REQUIRED = ('signup','session-isolation','application-idempotency','keyboard-access')
DB = os.environ.get('DB_PATH','regress-gate.sqlite3')

def connect():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, label TEXT NOT NULL, created TEXT NOT NULL, manifest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(run_id TEXT NOT NULL REFERENCES runs(id), case_id TEXT NOT NULL, attempt INTEGER NOT NULL CHECK(attempt>0), status TEXT NOT NULL CHECK(status IN ('pass','fail')), PRIMARY KEY(run_id,case_id,attempt));
CREATE TRIGGER IF NOT EXISTS freeze_run BEFORE UPDATE ON runs BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS freeze_attempt BEFORE UPDATE ON attempts BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS no_delete_run BEFORE DELETE ON runs BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER IF NOT EXISTS no_delete_attempt BEFORE DELETE ON attempts BEGIN SELECT RAISE(ABORT,'immutable'); END;''')

def create_run(data):
    label=data.get('label')
    attempts=data.get('attempts')
    if not isinstance(label,str) or not 1<=len(label.strip())<=80:
        raise ValueError('Label must contain 1 to 80 characters.')
    if not isinstance(attempts,list) or not 1<=len(attempts)<=32:
        raise ValueError('Provide 1 to 32 attempts.')
    seen=set()
    for a in attempts:
        if not isinstance(a,dict) or a.get('case') not in REQUIRED or a.get('status') not in ('pass','fail'):
            raise ValueError('Unknown case or status.')
        n=a.get('attempt')
        if type(n) is not int or not 1<=n<=8 or (a['case'],n) in seen:
            raise ValueError('Invalid or duplicate attempt.')
        seen.add((a['case'],n))
    for case in REQUIRED:
        nums=sorted(n for x,n in seen if x==case)
        if nums and nums!=list(range(1,len(nums)+1)):
            raise ValueError('Attempt numbers must start at one without gaps.')
    ident=str(uuid.uuid4())
    with connect() as c:
        c.execute('INSERT INTO runs VALUES(?,?,?,?)',(ident,label.strip(),datetime.now(timezone.utc).isoformat(),json.dumps(REQUIRED)))
        c.executemany('INSERT INTO attempts VALUES(?,?,?,?)',[(ident,a['case'],a['attempt'],a['status']) for a in attempts])
    return ident

def report(ident):
    with connect() as c:
        run=c.execute('SELECT * FROM runs WHERE id=?',(ident,)).fetchone()
        if run is None: return None
        rows=c.execute('SELECT * FROM attempts WHERE run_id=? ORDER BY case_id,attempt',(ident,)).fetchall()
    cases=[]
    for case in json.loads(run['manifest']):
        attempts=[dict(r) for r in rows if r['case_id']==case]
        statuses={a['status'] for a in attempts}
        state='missing' if not statuses else 'flaky' if len(statuses)>1 else 'failed' if 'fail' in statuses else 'passed'
        cases.append({'id':case,'state':state,'attempts':[{'attempt':a['attempt'],'status':a['status']} for a in attempts]})
    return {'id':run['id'],'label':run['label'],'created':run['created'],'gate':'PASS' if all(c['state']=='passed' for c in cases) else 'BLOCKED','cases':cases}

class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,kind='application/json'):
        raw=(json.dumps(body) if kind=='application/json' else body).encode()
        self.send_response(status); self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if self.path=='/health': return self.send(200,{'status':'ok','synthetic':True})
        if self.path=='/api/runs':
            with connect() as c: ids=[r[0] for r in c.execute('SELECT id FROM runs ORDER BY created DESC LIMIT 50')]
            return self.send(200,[report(i) for i in ids])
        if self.path.startswith('/api/runs/'):
            item=report(self.path.split('/')[-1]);return self.send(200,item) if item else self.send(404,{'error':'Not found'})
        if self.path=='/': return self.send(200,Path(__file__).with_name('index.html').read_text(),'text/html')
        self.send(404,{'error':'Not found'})
    def do_POST(self):
        if self.path!='/api/runs':return self.send(404,{'error':'Not found'})
        if os.environ.get('READ_ONLY')=='1':return self.send(403,{'error':'Read-only synthetic demo'})
        if self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':return self.send(415,{'error':'Use application/json'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=16000:raise ValueError('Invalid body size')
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):raise ValueError('Object required')
            ident=create_run(data)
        except (ValueError,TypeError,UnicodeDecodeError,json.JSONDecodeError) as e:return self.send(400,{'error':str(e)})
        self.send(201,report(ident))

def seed():
    with connect() as c:
        if c.execute('SELECT COUNT(*) FROM runs').fetchone()[0]:return
    for label,mode in [('Clean release','clean'),('Retry does not erase failure','flaky'),('Missing keyboard check','missing')]:
        rows=[{'case':c,'attempt':1,'status':'pass'} for c in REQUIRED if mode!='missing' or c!='keyboard-access']
        if mode=='flaky':
            rows[0]['status']='fail';rows.append({'case':'signup','attempt':2,'status':'pass'})
        create_run({'label':label,'attempts':rows})

if __name__=='__main__':
    init();seed();ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8766'))),Handler).serve_forever()
