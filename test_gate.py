import unittest,tempfile,os,sqlite3
import server
class GateTest(unittest.TestCase):
 def setUp(self):
  self.f=tempfile.NamedTemporaryFile(delete=False);self.f.close();server.DB=self.f.name;server.init()
 def tearDown(self):os.unlink(self.f.name)
 def data(self):return {'label':'Synthetic release','attempts':[{'case':c,'attempt':1,'status':'pass'} for c in server.REQUIRED]}
 def test_clean(self):self.assertEqual(server.report(server.create_run(self.data()))['gate'],'PASS')
 def test_flaky_blocks(self):
  d=self.data();d['attempts'][0]['status']='fail';d['attempts'].append({'case':'signup','attempt':2,'status':'pass'});r=server.report(server.create_run(d));self.assertEqual(r['gate'],'BLOCKED');self.assertEqual(r['cases'][0]['state'],'flaky')
 def test_missing_blocks(self):
  d=self.data();d['attempts'].pop();self.assertEqual(server.report(server.create_run(d))['gate'],'BLOCKED')
 def test_failed_blocks(self):
  d=self.data();d['attempts'][0]['status']='fail';self.assertEqual(server.report(server.create_run(d))['cases'][0]['state'],'failed')
 def test_unknown(self):
  d=self.data();d['attempts'][0]['case']='unknown'
  with self.assertRaises(ValueError):server.create_run(d)
 def test_duplicate(self):
  d=self.data();d['attempts'].append(d['attempts'][0])
  with self.assertRaises(ValueError):server.create_run(d)
 def test_gap(self):
  d=self.data();d['attempts'][0]['attempt']=2
  with self.assertRaises(ValueError):server.create_run(d)
 def test_boolean_attempt(self):
  d=self.data();d['attempts'][0]['attempt']=True
  with self.assertRaises(ValueError):server.create_run(d)
 def test_atomic_invalid(self):
  d=self.data();d['attempts'][2]['status']='unknown'
  with self.assertRaises(ValueError):server.create_run(d)
  with server.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM runs').fetchone()[0],0)
 def test_immutable(self):
  ident=server.create_run(self.data())
  with server.connect() as c:
   with self.assertRaises(sqlite3.IntegrityError):c.execute('UPDATE attempts SET status=? WHERE run_id=?',('fail',ident))
   with self.assertRaises(sqlite3.IntegrityError):c.execute('DELETE FROM runs WHERE id=?',(ident,))
 def test_persist(self):
  ident=server.create_run(self.data());a=server.report(ident);server.init();self.assertEqual(a,server.report(ident))
 def test_missing_id(self):self.assertIsNone(server.report('none'))
if __name__=='__main__':unittest.main()
