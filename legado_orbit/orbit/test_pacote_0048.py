import importlib.util,os,sqlite3,tempfile,unittest
P=os.path.join(os.path.dirname(__file__),"pacote_0048.py")
s=importlib.util.spec_from_file_location("p48",P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_uniform(self):
  r=m.chisquare_uniform([10]*25);self.assertEqual(r["chi2"],0);self.assertAlmostEqual(r["p"],1,12)
 def test_reference(self):
  r=m.chisquare_uniform([12,8,10,10]);self.assertAlmostEqual(r["chi2"],.8,12);self.assertAlmostEqual(r["p"],.8494670333918255,10)
 def test_bad(self):
  with self.assertRaises(ValueError):m.chisquare_uniform([1,-1])
  with self.assertRaises(ValueError):m.chisquare_uniform([1])
 def test_gamma(self):
  self.assertEqual(m.gamma_q(12,0),1);self.assertGreaterEqual(m.gamma_q(12,100),0);self.assertLessEqual(m.gamma_q(12,100),1)
 def test_jsonl(self):
  with tempfile.TemporaryDirectory() as d:
   p=os.path.join(d,"a.jsonl")
   with open(p,"w") as f:f.write('{"a":1}\nnope\n')
   rows,b=m.jsonl(p);self.assertEqual((len(rows),b),(1,1))
 def test_csv_readonly(self):
  with tempfile.TemporaryDirectory() as d:
   os.makedirs(d+"/lab");os.makedirs(d+"/store")
   lp=d+"/lab/l.db";sp=d+"/store/s.db"
   c=sqlite3.connect(lp);c.executescript("CREATE TABLE preds(id,draw_date,draw_slot,predictor,target,k,picks,created_at,mode);CREATE TABLE outcomes(pred_id,hit);INSERT INTO preds VALUES(1,'2026-01-01','10','gap','G1',3,'[1]','x','LIVE');");c.commit();c.close()
   c=sqlite3.connect(sp);c.executescript("CREATE TABLE raw_sources(id INTEGER,source_name TEXT);INSERT INTO raw_sources VALUES(1,'x');CREATE TABLE observations(draw_date,draw_time,position,milhar,grupo,raw_id);INSERT INTO observations VALUES('2026-01-01','10',1,'1234',1,1);CREATE VIEW v_clean_results AS SELECT * FROM observations;");c.commit();c.close()
   a,b=m.export_csv(d,sp,lp,d+"/out");self.assertTrue(os.path.isfile(d+"/"+a));self.assertTrue(os.path.isfile(d+"/"+b))
   for p in (lp,sp):
    c=sqlite3.connect(p);self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0],"ok");c.close()
if __name__=="__main__":unittest.main()
