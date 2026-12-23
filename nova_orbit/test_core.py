import sqlite3, tempfile, unittest
from pathlib import Path
from nova_orbit.core import connect, add_comparison_run, fingerprint_sources, import_csv, calculate_lab_history
from nova_orbit.dashboard import render

class NewOrbitTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
  self.con=connect(self.root/"nova.db")
 def tearDown(self):
  self.con.close(); self.tmp.cleanup()
 def test_each_comparator_has_independent_append_only_history(self):
  fp=fingerprint_sources(self.con)
  r1=add_comparison_run(self.con,"pairwise_comparator",{"score":1},{"2026-01":{"sample_n":4,"rate":.25}},4,"TESTE",fp)
  add_comparison_run(self.con,"pairwise_comparator",{"score":2},{"2026-02":{"sample_n":8,"rate":.5}},8,"TESTE",fp)
  add_comparison_run(self.con,"cooccurrence",{"score":9},{},9,"TESTE",fp)
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key='pairwise_comparator'").fetchone()[0],2)
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key='cooccurrence'").fetchone()[0],1)
  with self.assertRaises(sqlite3.IntegrityError):
   self.con.execute("update comparison_runs set verdict='alterado' where id=?",(r1,))
 def test_csv_import_hash_and_idempotency(self):
  p=self.root/"history.csv"; p.write_text("data;grupo\n2026-01-01;4\n2026-01-02;7\n",encoding="utf-8")
  a=import_csv(self.con,p,"Planilha histórica","history")
  b=import_csv(self.con,p,"Planilha histórica","history")
  self.assertEqual(a["inserted"],2); self.assertEqual(b["inserted"],0)
  self.assertEqual(self.con.execute("select count(*) from records").fetchone()[0],2)
 def test_dashboard_exposes_all_comparators_and_missing_as_pending(self):
  page=render(self.con,self.root/"nova.db")
  self.assertIn("Comparador pareado",page); self.assertIn("AGUARDANDO TRANSFERÊNCIA",page)
  self.assertIn("Histórico deste quadro",page)
 def test_lab_backtest_live_and_targets_stay_separate(self):
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','fixture','fixture','x','now','OK',2,'{}')").lastrowid
  preds=[
   {"id":1,"mode":"BACKTEST","target":"G1","predictor":"gap","draw_date":"2026-01-01"},
   {"id":2,"mode":"BACKTEST","target":"TODOS","predictor":"gap","draw_date":"2026-02-01"},
   {"id":3,"mode":"LIVE","target":"G5","predictor":"gap","draw_date":"2026-03-01"}]
  outs=[{"pred_id":1,"hit":1,"actual":"[2]"},{"pred_id":2,"hit":0,"actual":"[1,2,3,4,5]"},{"pred_id":3,"hit":1,"actual":"[4]"}]
  for i,p in enumerate(preds): self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"preds",str(i),p["draw_date"],__import__("json").dumps(p)))
  for i,o in enumerate(outs): self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"outcomes",str(i),None,__import__("json").dumps(o)))
  self.con.commit()
  res=calculate_lab_history(self.con)
  self.assertEqual(res["groups"],3)
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key='predictions_backtest'").fetchone()[0],2)
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key='predictions_live'").fetchone()[0],1)

if __name__=="__main__": unittest.main()
