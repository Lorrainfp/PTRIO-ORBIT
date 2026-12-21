import importlib.util, os, sqlite3, tempfile, unittest
from datetime import date, datetime
P=os.path.join(os.path.dirname(__file__),"painel_estudo.py")
S=importlib.util.spec_from_file_location("painel_estudo_0049",P)
M=importlib.util.module_from_spec(S); S.loader.exec_module(M)

def fixture(root):
 os.makedirs(root+"/data/store"); os.makedirs(root+"/data/lab")
 c=sqlite3.connect(root+"/data/store/data.db")
 c.executescript("CREATE TABLE observations(draw_date,draw_time,position,milhar,grupo); CREATE VIEW v_clean_results AS SELECT * FROM observations;")
 for p in range(1,6): c.execute("INSERT INTO observations VALUES(?,?,?,?,?)",("2026-12-12","09:00",p,f"{p:04d}",p))
 c.commit(); c.close()
 c=sqlite3.connect(root+"/data/lab/lab.db")
 c.executescript("CREATE TABLE lab_log(id INTEGER PRIMARY KEY,event,event_time); INSERT INTO lab_log(event,event_time) VALUES('HIPOTESE','2026-12-11T00:00:00'); CREATE TABLE preds(id INTEGER PRIMARY KEY,mode,draw_date,draw_slot,predictor,target,k,picks,created_at); CREATE TABLE outcomes(pred_id,actual,hit);")
 rows=[("2026-12-12","09:00","alpha","G1","[1,2,3]"),("2026-12-12","11:00","alpha","G1","[1,2,3]"),("2026-12-12","14:00","alpha","G1","[4,5,6]"),("2026-12-12","09:00","beta","G1","[1,2,3]"),("2026-12-12","11:00","beta","G1","[1,2,9]"),("2026-12-12","14:00","beta","G1","[1,2,3]")]
 for i,(d,s,p,t,pk) in enumerate(rows,1): c.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?,?,?)",(i,"LIVE",d,s,p,t,3,pk,"2026-12-12T08:00:00"))
 c.execute("INSERT INTO outcomes VALUES(1,'[1]',1)"); c.commit(); c.close()

class T(unittest.TestCase):
 def test_projection_reference_dates(self):
  p=M.projection(25,250,"2026-12-12",date(2026,12,21),116,23)
  self.assertEqual(p["observed_eta"],date(2027,3,12)); self.assertEqual(p["max_eta"],date(2027,2,4))
  self.assertEqual(M.projection(250,250,"2026-12-12",date(2026,12,21),116,23)["missing"],0)
 def test_mde(self):
  self.assertAlmostEqual(M.minimum_detectable_effect(25),16.1636,places=3)
  self.assertAlmostEqual(M.minimum_detectable_effect(250),5.1114,places=3)
 def test_stability_canonicalizes_order(self):
  with tempfile.TemporaryDirectory() as d:
   fixture(d); a=next(x for x in M.stability(d) if x[0]=="alpha")
   self.assertEqual(a,("alpha","G1",3,2,1))
 def test_overlap_jaccard_pairwise(self):
  with tempfile.TemporaryDirectory() as d:
   fixture(d); rows=M.overlaps(d,1); a=next(x for x in rows if x[1]==("G1","alpha","beta"))
   self.assertAlmostEqual(a[0],.5); self.assertEqual(a[2],3)
 def test_seals_change_and_db_readonly(self):
  with tempfile.TemporaryDirectory() as d:
   fixture(d); before=M.seals(d)
   c=sqlite3.connect(d+"/data/store/data.db"); c.execute("INSERT INTO observations VALUES('2026-12-12','11:00',1,'0009',9)"); c.commit(); c.close()
   after=M.seals(d); self.assertNotEqual(before[0],after[0]); self.assertEqual(len(before[0]),12)
 def test_render_five_sections(self):
  with tempfile.TemporaryDirectory() as d:
   fixture(d); D={"generated":datetime(2026,12,21),"h1":{"n":25,"goal":250},"audit":{"unica":{"A":1},"div":0,"quar":0}}
   page=M.render(d,D); self.assertEqual(page.count("<section>"),5)
   self.assertIn("Sobreposição entre estratégias",page)

if __name__=="__main__": unittest.main()
