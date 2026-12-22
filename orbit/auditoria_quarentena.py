#!/usr/bin/env python3
"""Auditoria somente leitura da quarentena, duplicatas, conflitos e cobertura SQLite."""
import argparse, csv, hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path

def sha256(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()

def has_table(con,name):
 return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?",(name,)).fetchone() is not None

def cols(con,name):
 return {r[1] for r in con.execute("PRAGMA table_info("+name+")")} if has_table(con,name) else set()

def rows(con,sql):
 return [dict(x) for x in con.execute(sql).fetchall()]

def audit(db_path,root="."):
 db=Path(db_path).resolve(); root=Path(root).resolve()
 if not db.is_file(): raise FileNotFoundError(db)
 before=sha256(db)
 con=sqlite3.connect("file:"+db.as_posix()+"?mode=ro",uri=True)
 con.row_factory=sqlite3.Row
 report={"database":str(db),"database_sha256_before":before,"generated_at":datetime.now(timezone.utc).isoformat(),"mode":"read_only","integrity_check":None,"foreign_key_errors":[],"tables":{},"quarantine":{"rows":[],"total":None,"divergences_total":None,"active_pairs":None,"fully_isolated_pairs":None,"one_side_only_pairs":None},"duplicates_same_source":[],"conflicts_by_event_position":[],"source_coverage":[],"observed_calendar":[],"milhar_0000_by_source":[],"rejected_rows_containing_0000":None,"raw_files_missing":[],"append_only_triggers":{},"source_label_time_persisted":False,"notes":[]}
 try:
  report["integrity_check"]=con.execute("PRAGMA integrity_check").fetchone()[0]
  report["foreign_key_errors"]=[tuple(x) for x in con.execute("PRAGMA foreign_key_check").fetchmany(100)]
  for t in ("raw_sources","parse_runs","observations","rejected_rows","divergences","quarantine","ingest_log"):
   report["tables"][t]=con.execute("SELECT COUNT(*) FROM "+t).fetchone()[0] if has_table(con,t) else None
  oc,rc,qc,dc=cols(con,"observations"),cols(con,"raw_sources"),cols(con,"quarantine"),cols(con,"divergences")
  report["source_label_time_persisted"]="source_label_time" in oc or "original_time_label" in oc
  if has_table(con,"quarantine") and {"observation_id","divergence_id"}.issubset(qc) and {"id","obs_a","obs_b"}.issubset(dc):
   report["quarantine"]["total"]=con.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0]
   report["quarantine"]["divergences_total"]=con.execute("SELECT COUNT(*) FROM divergences").fetchone()[0]
   report["quarantine"]["active_pairs"]=con.execute("SELECT COUNT(*) FROM divergences d WHERE NOT EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_a) OR NOT EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_b)").fetchone()[0]
   report["quarantine"]["fully_isolated_pairs"]=con.execute("SELECT COUNT(*) FROM divergences d WHERE EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_a) AND EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_b)").fetchone()[0]
   report["quarantine"]["one_side_only_pairs"]=con.execute("SELECT COUNT(*) FROM divergences d WHERE (EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_a)) <> (EXISTS(SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_b))").fetchone()[0]
   if {"id","raw_id","banca","draw_date","draw_time","position","milhar","grupo"}.issubset(oc) and {"id","source_name"}.issubset(rc):
    report["quarantine"]["rows"]=rows(con,"""SELECT q.observation_id,q.divergence_id,d.obs_a,d.obs_b,d.banca,d.draw_date,d.draw_time,d.position,
      o.raw_id,o.milhar,o.grupo,r.source_name,
      CASE WHEN d.obs_a=q.observation_id THEN d.obs_b ELSE d.obs_a END AS peer_observation_id,
      po.raw_id AS peer_raw_id,pr.source_name AS peer_source_name,po.milhar AS peer_milhar,po.grupo AS peer_grupo,
      CASE WHEN EXISTS(SELECT 1 FROM quarantine q2 WHERE q2.observation_id=CASE WHEN d.obs_a=q.observation_id THEN d.obs_b ELSE d.obs_a END) THEN 'AMBOS_ISOLADOS' ELSE 'SO_UM_LADO_ISOLADO' END AS isolation_state
      FROM quarantine q JOIN observations o ON o.id=q.observation_id
      JOIN divergences d ON d.id=q.divergence_id JOIN raw_sources r ON r.id=o.raw_id
      LEFT JOIN observations po ON po.id=CASE WHEN d.obs_a=q.observation_id THEN d.obs_b ELSE d.obs_a END
      LEFT JOIN raw_sources pr ON pr.id=po.raw_id ORDER BY d.draw_date,d.draw_time,d.position,q.observation_id""")
  if {"id","raw_id","banca","draw_date","draw_time","position","milhar","grupo"}.issubset(oc) and {"id","source_name"}.issubset(rc):
   report["duplicates_same_source"]=rows(con,"""SELECT r.source_name,o.banca,o.draw_date,o.draw_time,o.position,o.milhar,o.grupo,
      COUNT(*) AS observation_rows,COUNT(DISTINCT o.raw_id) AS distinct_raw_ids,
      GROUP_CONCAT(DISTINCT o.raw_id) AS raw_ids,GROUP_CONCAT(o.id) AS observation_ids
      FROM observations o JOIN raw_sources r ON r.id=o.raw_id
      GROUP BY r.source_name,o.banca,o.draw_date,o.draw_time,o.position,o.milhar,o.grupo
      HAVING COUNT(DISTINCT o.raw_id)>1 ORDER BY o.draw_date,o.draw_time,o.position,r.source_name""")
   report["conflicts_by_event_position"]=rows(con,"""SELECT o.banca,o.draw_date,o.draw_time,o.position,COUNT(DISTINCT o.milhar) AS distinct_milhar,
      GROUP_CONCAT(DISTINCT o.milhar) AS milhares,GROUP_CONCAT(DISTINCT r.source_name) AS sources,
      GROUP_CONCAT(o.id) AS observation_ids
      FROM observations o JOIN raw_sources r ON r.id=o.raw_id
      GROUP BY o.banca,o.draw_date,o.draw_time,o.position HAVING COUNT(DISTINCT o.milhar)>1
      ORDER BY o.draw_date,o.draw_time,o.position""")
   report["milhar_0000_by_source"]=rows(con,"SELECT r.source_name,COUNT(*) AS rows_0000 FROM observations o JOIN raw_sources r ON r.id=o.raw_id WHERE o.milhar='0000' GROUP BY r.source_name ORDER BY r.source_name")
   if has_table(con,"rejected_rows") and "row_json" in cols(con,"rejected_rows"):
    report["rejected_rows_containing_0000"]=con.execute("SELECT COUNT(*) FROM rejected_rows WHERE row_json LIKE '%0000%'").fetchone()[0]
   if has_table(con,"v_clean_results"):
    report["clean_results_rows"]=con.execute("SELECT COUNT(*) FROM v_clean_results").fetchone()[0]
   else: report["clean_results_rows"]=None
   report["source_coverage"]=rows(con,"""WITH per_source AS (
     SELECT o.banca,o.draw_date,o.draw_time,r.source_name,COUNT(DISTINCT o.position) AS positions
     FROM observations o JOIN raw_sources r ON r.id=o.raw_id
     GROUP BY o.banca,o.draw_date,o.draw_time,r.source_name),
    per_event AS (SELECT banca,draw_date,draw_time,
     SUM(CASE WHEN positions=5 THEN 1 ELSE 0 END) AS complete_sources,COUNT(*) AS sources_seen
     FROM per_source GROUP BY banca,draw_date,draw_time)
    SELECT complete_sources,sources_seen,COUNT(*) AS events
    FROM per_event GROUP BY complete_sources,sources_seen ORDER BY complete_sources,sources_seen""")
   report["observed_calendar"]=rows(con,"""SELECT strftime('%Y',draw_date) AS year,strftime('%w',draw_date) AS weekday,draw_time,
      COUNT(DISTINCT draw_date) AS days_with_observation,COUNT(*) AS observation_rows,
      MIN(draw_date) AS first_date,MAX(draw_date) AS last_date
      FROM observations WHERE banca='PT-RIO' GROUP BY year,weekday,draw_time ORDER BY year,weekday,draw_time""")
   if {"id","source_name","stored_rel"}.issubset(rc):
    for raw in con.execute("SELECT id,source_name,stored_rel FROM raw_sources ORDER BY id"):
     rel=Path(str(raw["stored_rel"] or ""))
     if rel.is_absolute() or ".." in rel.parts:
      report["raw_files_missing"].append({"raw_id":raw["id"],"source":raw["source_name"],"stored_rel":str(rel),"state":"CAMINHO_INVALIDO"})
     elif not (root/rel).is_file():
      report["raw_files_missing"].append({"raw_id":raw["id"],"source":raw["source_name"],"stored_rel":str(rel),"state":"ARQUIVO_AUSENTE"})
  triggers=rows(con,"SELECT name,tbl_name FROM sqlite_master WHERE type='trigger' AND name LIKE '%no_%' ORDER BY tbl_name,name")
  for t in ("raw_sources","parse_runs","observations","rejected_rows","divergences","quarantine","ingest_log"):
   names=[x["name"] for x in triggers if x["tbl_name"]==t]
   report["append_only_triggers"][t]={"update_blocked":any("no_update" in n for n in names),"delete_blocked":any("no_delete" in n for n in names)}
 finally: con.close()
 after=sha256(db); report["database_sha256_after"]=after
 report["database_unchanged_during_audit"]=(before==after)
 report["notes"]=[
  "Leitura SQLite mode=ro; nenhum UPDATE/DELETE/INSERT é executado.",
  "Quarentena preserva observações; divergência OPEN pode estar totalmente isolada se ambos os lados estiverem na quarentena.",
  "Duplicata_same_source exige mesmo evento/posição/valor e raw_id distinto na mesma source_name; confirmação por fontes diferentes não é classificada como duplicata.",
  "Conflito é divergência de milhar para mesma banca/data/hora/posição; cada caso precisa de decisão/evidência, não de escolha automática.",
  "0000 armazenado e texto 0000 em rejeitados são contagens para inspeção, não classificação automática de resultado.",
  "Calendário mostra somente dias observados; ausência de linha não prova ausência de sorteio."
 ]
 return report

def write_report(report,out_dir):
 out=Path(out_dir); out.mkdir(parents=True,exist_ok=True)
 stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
 jp=out/("auditoria_quarentena_"+stamp+".json")
 jp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 for key in ("rows","duplicates_same_source","conflicts_by_event_position"):
  records=report.get("quarantine",{}).get(key,[]) if key=="rows" else report.get(key,[])
  if not records: continue
  cp=out/(key+"_"+stamp+".csv")
  with cp.open("w",encoding="utf-8-sig",newline="") as f:
   w=csv.DictWriter(f,fieldnames=list(records[0].keys())); w.writeheader(); w.writerows(records)
 return jp

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--root",default=".")
 p.add_argument("--db",default="data/store/data.db")
 p.add_argument("--out",default="reports/auditoria_quarentena")
 a=p.parse_args(); root=Path(a.root).resolve(); db=Path(a.db)
 if not db.is_absolute(): db=root/db
 result=audit(db,root); out=Path(a.out)
 if not out.is_absolute(): out=root/out
 path=write_report(result,out)
 print(json.dumps({"report":str(path),"database_sha256":result["database_sha256_before"],"integrity":result["integrity_check"],"foreign_key_errors":len(result["foreign_key_errors"]),"quarantine_rows":result["quarantine"]["total"],"active_pairs":result["quarantine"]["active_pairs"],"isolated_pairs":result["quarantine"]["fully_isolated_pairs"],"duplicates_same_source":len(result["duplicates_same_source"]),"conflicts":len(result["conflicts_by_event_position"]),"database_unchanged":result["database_unchanged_during_audit"]},ensure_ascii=False))
 if result["integrity_check"]!="ok" or result["foreign_key_errors"] or not result["database_unchanged_during_audit"]: raise SystemExit(2)
if __name__=="__main__": main()
