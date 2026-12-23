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
  add_comparison_run(self.con,"forensic_audit",{"summary":{"divergent_events":2,"same_source_conflicts":1,"quarantined_observations":4,"temporal_quarantined_observations":1,"raw_missing_files":0,"hash_mismatch_files":0,"parse_rows_rejected":0}},{},4,"FORENSE","fixture")
  page=render(self.con,self.root/"nova.db")
  self.assertIn("Comparador pareado",page); self.assertIn("AGUARDANDO TRANSFERÊNCIA",page)
  self.assertIn("Índices independentes",page); self.assertIn("Jogo do Bicho · origem Federal",page); self.assertIn("Desconhecida",page)
  self.assertIn("Os conflitos continuam em quarentena",page); self.assertIn("não representam sorteios únicos",page)
  self.assertIn("Palpites antigos pertencem ao PT-RIO regular",page)
  self.assertIn("Resultados do jogo do bicho · Federal e extrações regulares",page)
  self.assertIn("A Federal alimenta o próprio histórico do jogo do bicho",page)
  self.assertIn("Modalidade / origem",page)
  self.assertIn("Federal · calendário mensal",page)
  self.assertIn("Dia da semana",page)
  self.assertIn("Horário do jogo do bicho",page)
  self.assertIn("Conflitos excluídos do cálculo",page)
  self.assertIn("Quadros comparativos e seus históricos",page)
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
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key like 'backtest_%'").fetchone()[0],2)
  self.assertEqual(self.con.execute("select count(*) from comparison_runs where comparison_key like 'live_%'").fetchone()[0],1)

 def test_store_transfer_builds_independent_target_histories(self):
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','store','store','y','now','OK',5,'{}')").lastrowid
  for pos,g in enumerate([1,2,3,4,5],1):
   payload={"draw_date":"2026-01-01","draw_time":"09:00","position":pos,"milhar":f"{g:04d}","grupo":g}
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"v_clean_results",str(pos),"2026-01-01",__import__("json").dumps(payload)))
  self.con.commit()
  from nova_orbit.core import calculate_store_history
  result=calculate_store_history(self.con)
  self.assertEqual(result["status"],"CALCULADO")
  keys={r[0] for r in self.con.execute("select comparison_key from comparison_runs")}
  self.assertTrue({"positions_g1","positions_g2","positions_g3","positions_g4","positions_g5","positions_todos","calendar_slots","cooccurrence"}.issubset(keys))

 def test_auxiliary_history_keeps_h1_stability_overlap_and_calendar(self):
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','aux','aux','z','now','OK',3,'{}')").lastrowid
  lab={"event":"HIPOTESE","event_time":1000}
  self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"lab_log","1",None,__import__("json").dumps(lab)))
  preds=[
   {"id":10,"mode":"LIVE","predictor":"gap_v1","target":"G1","k":3,"draw_date":"2026-01-10","draw_slot":"09:00","picks":"[1,2,3]","created_at":2000},
   {"id":11,"mode":"LIVE","predictor":"freq_all_v1","target":"G1","k":3,"draw_date":"2026-01-10","draw_slot":"09:00","picks":"[2,3,4]","created_at":2001}]
  outs=[{"pred_id":10,"hit":1,"actual":"[2]"},{"pred_id":11,"hit":0,"actual":"[8]"}]
  for i,p in enumerate(preds):
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"preds",str(i),p["draw_date"],__import__("json").dumps(p)))
  for i,o in enumerate(outs):
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"outcomes",str(i),None,__import__("json").dumps(o)))
  self.con.commit()
  from nova_orbit.core import calculate_lab_auxiliary
  result=calculate_lab_auxiliary(self.con)
  self.assertEqual(result["h1_n"],1)
  keys={r[0] for r in self.con.execute("select comparison_key from comparison_runs")}
  self.assertTrue({"h1_cohort","prediction_stability","strategy_overlap","prediction_calendar"}.issubset(keys))

 def test_operational_and_uniformity_panels_are_historized(self):
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','ops','ops','ops','now','OK',6,'{}')").lastrowid
  for pos,g in enumerate([1,2,3,4,5],1):
   payload={"draw_date":"2026-02-01","draw_time":"09:00","position":pos,"milhar":f"{g:04d}","grupo":g}
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"v_clean_results",str(pos),"2026-02-01",__import__("json").dumps(payload)))
  run={"created_at":"2026-02-01T12:00:00+00:00","duration_minutes":2.5}
  self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"runs","run1",None,__import__("json").dumps(run)))
  self.con.commit()
  from nova_orbit.core import calculate_operational_panels
  result=calculate_operational_panels(self.con)
  self.assertEqual(result["uniformity_draws"],1)
  keys={r[0] for r in self.con.execute("select comparison_key from comparison_runs")}
  self.assertTrue({"uniformity_analysis","collection_health"}.issubset(keys))

 def test_legacy_g5_aggregate_maps_only_to_new_todos(self):
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','legacy','legacy','legacy','now','OK',3,'{}')").lastrowid
  old={"id":1,"mode":"BACKTEST","target":"G5","predictor":"gap_v1","k":3,"draw_date":"2026-01-02","draw_slot":"09:00","picks":"[1,2,3]"}
  new_todos={"id":2,"mode":"BACKTEST","target":"TODOS","predictor":"gap_v1","k":3,"draw_date":"2026-01-02","draw_slot":"09:00","picks":"[1,2,3]"}
  new_g5={"id":3,"mode":"BACKTEST","target":"G5","predictor":"gap_v1","k":3,"draw_date":"2026-01-02","draw_slot":"09:00","picks":"[4,5,6]"}
  for domain,key,payload in [("preds_legacy","old",old),("preds","todos",new_todos),("preds","g5",new_g5)]:
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,domain,key,"2026-01-02",__import__("json").dumps(payload)))
  for pred_id in (1,2,3):
   outcome={"pred_id":pred_id,"hit":1,"actual":"[1,2,3,4,5]"}
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,"outcomes",str(pred_id),None,__import__("json").dumps(outcome)))
  self.con.commit()
  from nova_orbit.core import calculate_legacy_engine_comparison
  result=calculate_legacy_engine_comparison(self.con)
  self.assertEqual(result["paired"],1)
  row=self.con.execute("select result_json from comparison_runs where comparison_key='legacy_engine_transfer'").fetchone()
  payload=__import__("json").loads(row[0])
  self.assertEqual(payload["mapping"]["legacy_G5_aggregate"],"new_TODOS")
  self.assertNotEqual(payload["comparisons"]["BACKTEST|G5|gap_v1"]["new_target"],"G5")

 def test_forensic_audit_uses_raw_html_hash_quarantine_and_time(self):
  import hashlib, json
  rawdir=self.root/"raw"; rawdir.mkdir()
  raw=rawdir/"capture_20260101T080000Z.html"; raw.write_text("<div>0001</div>",encoding="utf-8")
  digest=hashlib.sha256(raw.read_bytes()).hexdigest()
  sid=self.con.execute("insert into sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) values('fixture','forensic','forensic','forensic','now','OK',4,'{}')").lastrowid
  values=[
   ("raw_sources","1",{"id":1,"source_name":"SITE","original_name":raw.name,"sha256":digest,"stored_rel":"raw/"+raw.name,"ingested_at":1767268800}),
   ("observations","1",{"id":1,"raw_id":1,"draw_date":"2026-01-01","draw_time":"09:00","position":1,"milhar":"0001","grupo":1,"banca":"PT"}),
   ("parse_runs","1",{"id":1,"raw_id":1,"rows_ok":1,"rows_rejected":0}),
   ("quarantine","1",{"observation_id":1})]
  for domain,key,payload in values:
   self.con.execute("insert into records(source_id,domain,record_key,event_at,payload_json) values(?,?,?,?,?)",(sid,domain,key,None,json.dumps(payload)))
  self.con.commit()
  from nova_orbit.core import calculate_forensic_audit
  result=calculate_forensic_audit(self.con,self.root)
  self.assertEqual(result["summary"]["observations"],1)
  self.assertEqual(result["summary"]["quarantined_observations"],1)
  self.assertEqual(result["summary"]["temporal_quarantined_observations"],1)
  self.assertEqual(result["summary"]["hash_mismatch_files"],0)

if __name__=="__main__": unittest.main()
