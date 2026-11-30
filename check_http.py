import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
ROOT=Path(__file__).parent
checks=[]
def request(path='/',body=None,ctype='application/json'):
 req=urllib.request.Request('http://127.0.0.1:18767'+path,data=body,headers={'Content-Type':ctype})
 try:
  with urllib.request.urlopen(req) as r:return r.status,r.read(),dict(r.headers)
 except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
def run(readonly,db):
 env={**os.environ,'PORT':'18767','DB_PATH':db,'READ_ONLY':str(readonly)}
 p=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 for n in range(60):
  try:
   if request('/health')[0]==200:return p
  except OSError:time.sleep(.05)
 p.terminate();raise RuntimeError('Server did not start')
def stop(p):p.terminate();p.wait(timeout=5)
def check(name,condition):
 if not condition:raise AssertionError(name)
 checks.append(name)
with tempfile.TemporaryDirectory() as t:
 db=t+'/runs.sqlite3';p=run(0,db)
 try:
  code,raw,h=request('/api/runs');initial=json.loads(raw);check('seed count',code==200 and len(initial)==3)
  check('seed gates',sum(r['gate']=='PASS' for r in initial)==1)
  check('nosniff',h.get('X-Content-Type-Options')=='nosniff')
  check('no-store',h.get('Cache-Control')=='no-store')
  payload=json.dumps({'label':'HTTP regression','attempts':[{'case':'signup','attempt':1,'status':'pass'}]}).encode()
  code,raw,_=request('/api/runs',payload);check('valid create',code==201);ident=json.loads(raw)['id']
  check('new missing checks block',json.loads(raw)['gate']=='BLOCKED')
  check('lookup',request('/api/runs/'+ident)[0]==200)
  check('missing lookup',request('/api/runs/absent')[0]==404)
  check('wrong path',request('/not-found')[0]==404)
  check('wrong media type',request('/api/runs',payload,'text/plain')[0]==415)
  for label,body in [('malformed',b'{'),('utf8',b'\xff'),('array',b'[]'),('empty',b''),('oversized',b'x'*16001),('bad count',b'{"label":"x","attempts":[]}')]:
   check(label,request('/api/runs',body)[0]==400)
  snapshot=request('/api/runs')[1]
 finally:stop(p)
 p=run(1,db)
 try:
  check('exact restart persistence',request('/api/runs')[1]==snapshot)
  check('readonly blocks writes',request('/api/runs',payload)[0]==403)
  check('readonly preserved data',request('/api/runs')[1]==snapshot)
 finally:stop(p)
print(json.dumps({'passed':len(checks),'checks':checks},indent=2))
